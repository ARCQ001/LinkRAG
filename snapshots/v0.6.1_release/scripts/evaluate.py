"""Benchmark: plain BM25 vs LinkRAG on identical pages, questions, context budget and answer generator.

    python -m scripts.evaluate --suite heldout --compare bm25,linkrag
    python -m scripts.evaluate --suite dev --url http://127.0.0.1:8000     # against a running server

Documents are uploaded through the normal HTTP upload path in a shuffled, seeded order. Gold labels are read
ONLY by ``score()``; nothing derived from them reaches the indexer or the answer request.
"""
import argparse
import json
import platform
import random
import sqlite3
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from scripts.outcomes import CLASSES, classify, measures

ROOT = Path(__file__).resolve().parent.parent
TERMINAL = ("ready", "partial", "failed", "interrupted")


def norm(text: str) -> str:
    return " ".join(str(text).split())


def make_client(url: str | None, workdir: Path):
    if url:
        import httpx
        return httpx.Client(base_url=url.rstrip("/"), timeout=60), "live server " + url
    from fastapi.testclient import TestClient
    from backend.api import create_app
    return TestClient(create_app(workdir / "eval.sqlite3")), "in-process TestClient, fresh temporary database"


def ingest_suite(client, suite: str, seed: int, distractors: bool = True, manifest: dict | None = None) -> dict[str, str]:
    packs = {}
    sources = {}
    if manifest:
        from scripts.family_sources import load_sources
        sources = {str(ROOT / f): s for f, s in load_sources(manifest).items()}
        groups = [(name, [ROOT / f for f in files]) for name, files in manifest["packs"].items()]
    else:
        groups = [(folder.name, sorted(folder.glob("*.pdf")) + (sorted((folder / "distractors").glob("*.pdf"))
                                                                 if distractors else []))
                  for folder in sorted(p for p in (ROOT / "eval" / suite).iterdir() if p.is_dir() and p.name != "results")]
    for name, files in groups:
        pack_id = client.post("/v1/packs", json={"name": f"eval {suite} {name}"}).json()["id"]
        files = list(files)
        random.Random(seed).shuffle(files)
        for f in files:
            extra = {"data": {"source": json.dumps(sources[str(f)])}} if str(f) in sources else {}
            body = client.post(f"/v1/packs/{pack_id}/documents",
                               files={"file": (f.name, f.read_bytes(), "application/pdf")}, **extra).json()
            job = body.get("job")
            while job and job["state"] not in TERMINAL:
                time.sleep(0.02)
                job = client.get(f"/v1/packs/{pack_id}/jobs/{job['id']}").json()
            if job and job["state"] not in ("ready", "partial"):
                raise SystemExit(f"ingest failed for {f.name}: {job}")
        packs[name] = pack_id
    return packs


def fetch_passages(client, pack_id: str, chunk_ids: list[int], cache: dict) -> list[dict]:
    out = []
    for cid in chunk_ids:
        k = (pack_id, cid)
        if k not in cache:
            resp = client.get(f"/v1/packs/{pack_id}/sources/{cid}")
            cache[k] = resp.json() if resp.status_code == 200 else None
        if cache[k]:
            out.append(cache[k])
    return out


def covers(gold_items: list[dict], passages: list[dict]) -> list[bool]:
    return [any(p["filename"] == g["file"] and p["page"] == g["page"] and norm(g["quote"]) in norm(p["text"])
                for p in passages) for g in gold_items]


def check_integrity(client, pack_id: str, answer: dict, file_cache: dict) -> tuple[int, int]:
    ok = total = 0
    for s in answer.get("source_chain", []):
        total += 1
        src = client.get(s["source_url"])
        good = src.status_code == 200 and src.json()["page"] == s["page"] and s["quote"] in src.json()["text"] \
            and s["source_url"].startswith(f"/v1/packs/{pack_id}/")
        if good and s.get("file_url"):
            if s["file_url"] not in file_cache:
                f = client.get(s["file_url"])
                file_cache[s["file_url"]] = f.status_code == 200 and f.headers["content-type"].startswith(
                    ("application/pdf", "text/plain"))
            good = file_cache[s["file_url"]]
        ok += bool(good)
    return ok, total


def score(gold: dict, answer: dict, context: list[dict]) -> dict:
    """The only place gold labels are used."""
    chain = [{"filename": s["filename"], "page": s["page"], "text": s.get("passage") or s["quote"]}
             for s in answer.get("source_chain", [])]
    result = {"status_ok": answer["status"] == gold["status"]}
    multi_doc = len({e["file"] for e in gold["evidence"]}) > 1
    result["multi_document"] = multi_doc
    result["evidence_complete_top10"] = all(covers(gold["evidence"], context)) if gold["evidence"] else None
    correct = result["status_ok"]
    if gold["status"] == "supported" and correct:
        concl = answer["conclusion"] or {}
        rule = concl.get("applicable_rule") or {}
        if gold["outcome"] in ("exempt", "not_required"):  # no threshold to compare, only the outcome
            value_ok = True
        elif gold.get("value_inr") is None:  # non-monetary requirement, e.g. "positive net worth"
            value_ok = rule.get("value_inr") is None and bool(rule.get("value_display"))
        else:
            value_ok = rule.get("value_inr") is not None and abs(rule["value_inr"] - gold["value_inr"]) < 0.5
        text = (concl.get("text") or "").casefold()
        must = all(m.casefold() in text for m in gold.get("answer_must_contain") or [])
        correct = (concl.get("outcome") == gold["outcome"] and value_ok and must
                   and answer.get("tender_id") == gold["tender_id"] and all(covers(gold["evidence"], chain)))
    elif gold["status"] == "needs_input" and correct:
        correct = gold["required_field"] in [r["field"] for r in answer.get("required_input", [])]
    elif gold["status"] == "conflicting_evidence" and correct:
        correct = all(covers(gold["conflict_evidence"], chain))
    result["decision_correct"] = bool(correct)
    result["unsupported_definitive"] = gold["status"] != "supported" and answer["status"] == "supported"
    # A definitive answer that is wrong (value, outcome, tender or citations) when the question IS answerable.
    result["wrong_definitive"] = gold["status"] == "supported" and answer["status"] == "supported" and not correct
    if answer["status"] == "supported" and gold["status"] == "supported":
        gold_hits = [any(c["filename"] == g["file"] and c["page"] == g["page"] for g in gold["evidence"]) for c in chain]
        result["auto_citation_precision"] = (sum(gold_hits), len(gold_hits))
    return result


def pct(values) -> float:
    values = sorted(values)
    return values[0] if len(values) == 1 else statistics.quantiles(values, n=100, method="inclusive")


def run(args) -> dict:
    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8")) if args.manifest else None
    if manifest:
        args.suite = manifest["suite"]
        q_path, l_path = ROOT / manifest["questions"], ROOT / manifest["labels"]
    else:
        q_path, l_path = ROOT / "eval" / args.suite / "questions.json", ROOT / "eval" / args.suite / "labels.json"
    questions = json.loads(q_path.read_text(encoding="utf-8"))
    label_file = json.loads(l_path.read_text(encoding="utf-8"))
    labels = {g["id"]: g for g in label_file["labels"]}
    scope_path = (ROOT / manifest["scope"] if manifest.get("scope") else l_path.parent / "scope.json") \
        if manifest else None
    scope = json.loads(scope_path.read_text(encoding="utf-8"))["cases"] if scope_path and scope_path.exists() else None
    systems = [s.strip() for s in args.compare.split(",") if s.strip()]
    workdir = Path(tempfile.mkdtemp(prefix="linkrag_eval_"))
    client, where = make_client(args.url, workdir)
    started = time.perf_counter()
    packs = ingest_suite(client, args.suite, args.seed, not args.no_distractors, manifest)
    ingest_seconds = time.perf_counter() - started
    applied = apply_decisions(client, packs, args.associations) if args.associations else []
    reviewed: dict[str, set] = {}
    for name, pack_id in packs.items():
        docs = client.get(f"/v1/packs/{pack_id}/documents").json()["documents"]
        reviewed[pack_id] = {d["document_id"] for d in docs
                             if ((d.get("meta") or {}).get("association") or {}).get("depends_on_review")}
    cache, file_cache, rows = {}, {}, []
    for item in questions:
        pack_id = packs[item["pack"]]
        row = {"id": item["id"], "pack": item["pack"], "question": item["question"],
               "category": labels[item["id"]]["category"], "expected_status": labels[item["id"]]["status"]}
        for system in systems:
            t0 = time.perf_counter()
            answer = client.post(f"/v1/packs/{pack_id}/ask",
                                 json={"question": item["question"], **item["form"], "retrieval": system}).json()
            latency = (time.perf_counter() - t0) * 1000
            context = fetch_passages(client, pack_id, answer["retrieval"]["context_chunk_ids"][:10], cache)
            scored = score(labels[item["id"]], answer, context)
            ok, total = check_integrity(client, pack_id, answer, file_cache)
            concl = answer.get("conclusion") or {}
            definitive = answer["status"] == "supported"
            scored |= {"answer_outcome": concl.get("outcome") if definitive else None,
                       "answer_value_inr": (concl.get("applicable_rule") or {}).get("value_inr") if definitive else None,
                       "answer_tender": answer.get("tender_id"),
                       "uses_reviewed_association": any(s["document_id"] in reviewed[pack_id]
                                                        for s in answer.get("source_chain", []))}
            row[system] = scored | {"status": answer["status"], "latency_ms": round(latency, 2),
                                    "server_latency_ms": answer.get("latency_ms"),
                                    "conclusion": (answer.get("conclusion") or {}).get("text"),
                                    "source_chain": [f"{s['filename']} p{s['page']} [{s['role']}]"
                                                     for s in answer.get("source_chain", [])],
                                    "citations": [{"file": s["filename"], "page": s["page"], "role": s["role"],
                                                   "quote": s["quote"][:400]} for s in answer.get("source_chain", [])],
                                    "warnings": answer.get("warnings", []),
                                    "required_input": [r["field"] for r in answer.get("required_input", [])],
                                    "absence_kind": (answer.get("absence") or {}).get("kind"),
                                    "association_basis": (answer.get("association_basis") or {}).get("basis"),
                                    "citations_resolved": [ok, total]}
            cls, chk = classify(labels[item["id"]], row[system],
                                scope[item["id"]]["product_supported"] if scope else True)
            row[system] |= {"outcome_class": cls, "checks": chk}
        rows.append(row)
    summary = {}
    for system in systems:
        rs = [r[system] for r in rows]
        answerable = [r for r in rows if r["expected_status"] == "supported"]
        multi = [r[system] for r in answerable if r[system]["multi_document"]]
        hard = [r[system] for r in rows if r["expected_status"] != "supported"]
        prec = [r[system]["auto_citation_precision"] for r in rows if r[system].get("auto_citation_precision")]
        lat = [x["latency_ms"] for x in rs]
        cites = [x["citations_resolved"] for x in rs]
        by_cat = defaultdict(lambda: [0, 0])
        for r in rows:
            by_cat[r["category"]][0] += r[system]["decision_correct"]
            by_cat[r["category"]][1] += 1
        p = pct(lat) if len(lat) > 1 else [lat[0]] * 100
        summary[system] = {
            "evidence_complete_top10_multi_doc": [sum(bool(x["evidence_complete_top10"]) for x in multi), len(multi)],
            "decision_correct_answerable": [sum(r[system]["decision_correct"] for r in answerable), len(answerable)],
            "decision_correct_all": [sum(x["decision_correct"] for x in rs), len(rs)],
            "unsupported_definitive_on_missing_or_conflict": [sum(x["unsupported_definitive"] for x in hard), len(hard)],
            "wrong_definitive_on_answerable": [sum(r[system]["wrong_definitive"] for r in answerable), len(answerable)],
            "correct_abstentions_missing": [sum(r[system]["decision_correct"] for r in rows
                                                if r["expected_status"] in ("needs_input", "insufficient_evidence")),
                                            sum(r["expected_status"] in ("needs_input", "insufficient_evidence")
                                                for r in rows)],
            "conflicts_flagged": [sum(r[system]["decision_correct"] for r in rows
                                      if r["expected_status"] == "conflicting_evidence"),
                                  sum(r["expected_status"] == "conflicting_evidence" for r in rows)],
            "auto_citation_precision": [sum(a for a, _ in prec), sum(b for _, b in prec)],
            "citations_resolved": [sum(a for a, _ in cites), sum(b for _, b in cites)],
            "latency_ms_p50": round(statistics.median(lat), 2), "latency_ms_p95": round(p[94], 2),
            "by_category": {k: v for k, v in sorted(by_cat.items())},
            "outcome_classes": dict(Counter(r[system]["outcome_class"] for r in rows)),
            "measures": measures({r["id"]: r[system]["outcome_class"] for r in rows}, labels, scope,
                                 {r["id"]: r[system]["status"] for r in rows}),
        }
    with sqlite3.connect(":memory:") as cx:
        sqlite_version = cx.execute("select sqlite_version()").fetchone()[0]
    return {"suite": args.suite, "systems": systems, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "environment": {"python": sys.version.split()[0], "platform": platform.platform(),
                            "processor": platform.processor(), "sqlite": sqlite_version, "client": where,
                            "mode": "deterministic (offline, no provider key)", "seed": args.seed,
                            "context_budget": 10, "cache": "warm process; each pack ingested once before questions",
                            "distractors": "real documents as published, nothing added" if manifest else
                            "none" if args.no_distractors else
                            "one 6-page same-tender general-conditions PDF per pack (query terms, no rules)"},
            "ingest_seconds": round(ingest_seconds, 2), "packs": list(packs), "summary": summary, "rows": rows,
            "association_decisions": applied,
            "label_status": label_file.get("note") or ("Gold labels drafted by the coding agent; provisional until "
                                                       "human review. Synthetic, fictional documents only: external "
                                                       "validity pending."),
            "labels": labels}


def apply_decisions(client, packs: dict[str, str], path: str) -> list[dict]:
    """A reviewer's association decisions ({"decisions": [{"pack"?, "file", "tender_id", "decision", "reviewer"}]}),
    applied through the normal API after ingestion. Runs that use them are reported separately from automatic runs."""
    spec = json.loads((ROOT / path).read_text(encoding="utf-8"))
    # A decisions file counts as a human review only when it says so; anything else is a simulation.
    actor_kind = spec.get("actor_kind") if spec.get("actor_kind") in ("human", "simulation") else "simulation"
    applied = []
    for item in spec["decisions"]:
        for name, pack_id in packs.items():
            if item.get("pack") not in (None, name):
                continue
            docs = {d["display_name"]: d for d in client.get(f"/v1/packs/{pack_id}/associations").json()["documents"]}
            doc = docs.get(item["file"])
            if not doc:
                continue
            resp = client.post(f"/v1/packs/{pack_id}/associations", json={
                "document_id": doc["document_id"], "tender_id": item["tender_id"], "decision": item["decision"],
                "reviewer": item.get("reviewer") or spec.get("reviewer"), "note": item.get("note"),
                "actor_kind": actor_kind})
            applied.append({**item, "pack": name, "status": resp.status_code, "actor_kind": actor_kind})
    return applied


def write_worksheet(res: dict, out: Path, stem: str, seed: int):
    """Reviewer worksheet: validate each expected answer, then judge whether each (anonymised) answer's citations
    support its decision. The answer-to-system key is written to a separate file so the reviewer stays blind."""
    import csv
    rng = random.Random(seed)
    systems = res["systems"]
    sheet, key = out / f"{stem}_reviewer_worksheet.csv", out / f"{stem}_reviewer_key.json"
    mapping = {}
    with sheet.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        header = ["id", "question", "expected_status", "expected_outcome", "expected_value_inr", "expected_evidence",
                  "REVIEWER_expected_answer_correct (yes/no/unsure)", "REVIEWER_notes"]
        for n in range(1, len(systems) + 1):
            header += [f"answer_{n}_status", f"answer_{n}_conclusion", f"answer_{n}_citations",
                       f"REVIEWER_answer_{n}_citations_support_decision (yes/partly/no)"]
        writer.writerow(header)
        for row in res["rows"]:
            gold = res["labels"][row["id"]]
            order = list(systems)
            rng.shuffle(order)
            mapping[row["id"]] = {f"answer_{n}": s for n, s in enumerate(order, start=1)}
            evidence = " | ".join(f"{e['file']} p{e['page']}: \"{e['quote']}\"" for e in gold["evidence"]
                                  + gold.get("conflict_evidence", []))
            cells = [row["id"], row["question"], gold["status"], gold.get("outcome") or "", gold.get("value_inr") or "",
                     evidence, "", ""]
            for s in order:
                x = row[s]
                cites = " | ".join(f"{c['file']} p{c['page']} [{c['role']}]: \"{c['quote'][:240]}\"" for c in x["citations"])
                cells += [x["status"], x["conclusion"] or "", cites, ""]
            writer.writerow(cells)
    key.write_text(json.dumps({"note": "Do not show this file to the reviewer until the worksheet is complete.",
                               "mapping": mapping}, indent=1), encoding="utf-8")
    return sheet, key


def frac(pair) -> str:
    a, b = pair
    return f"{a}/{b}" + (f" ({100 * a / b:.0f}%)" if b else "")


MEASURE_LABELS = [
    ("definitive_precision", "Definitive-answer precision (correct / definitive answers given)"),
    ("answerable_accuracy_in_scope", "Answerable accuracy, inside product scope"),
    ("answerable_accuracy_all", "Answerable accuracy, all answerable cases"),
    ("correct_clarifications", "Correct clarifications (of cases needing an input)"),
    ("correct_abstentions", "Correct abstentions (of cases the documents do not answer)"),
    ("unsupported_definitive", "Unsupported definitive answers (of cases not labelled answerable)"),
    ("wrong_value", "Wrong value, outcome or tender (of answerable cases)"),
    ("inadequate_citations", "Right value, inadequate citations (of answerable cases)"),
    ("unnecessary_abstentions_in_scope", "Unnecessary abstentions (of answerable cases inside scope)"),
    ("association_reviews", "Asked to confirm a document's tender (of all cases)"),
    ("total_correct", "Total correctness (of all cases)"),
]


def reconciled_markdown(res: dict, systems: list[str]) -> list[str]:
    """Each case counted once per system; the class counts add up to the number of cases."""
    lines = ["", "## Reconciled outcomes (each case counted once)", "",
             "| Outcome | " + " | ".join(systems) + " |", "|---|" + "---|" * len(systems)]
    for cls, meaning in CLASSES.items():
        counts = [res["summary"][s]["outcome_classes"].get(cls, 0) for s in systems]
        if any(counts):
            lines.append(f"| {cls}: {meaning} | " + " | ".join(map(str, counts)) + " |")
    lines.append("| **total** | " + " | ".join(str(sum(res["summary"][s]["outcome_classes"].values()))
                                            for s in systems) + " |")
    lines += ["", "| Measure (explicit denominator) | " + " | ".join(systems) + " |", "|---|" + "---|" * len(systems)]
    for key, label in MEASURE_LABELS:
        lines.append(f"| {label} | " + " | ".join(
            frac((res["summary"][s]["measures"][key]["n"], res["summary"][s]["measures"][key]["of"]))
            for s in systems) + " |")
    return lines


def to_markdown(res: dict) -> str:
    systems = res["systems"]
    lines = [f"# Evaluation: `{res['suite']}` suite", ""]
    if res.get("run_label"):
        lines += [f"> **{res['run_label']}**", ""]
    lines += [f"Run at {res['run_at']} · {res['environment']['client']} · {res['environment']['mode']} · "
              f"Python {res['environment']['python']} · SQLite {res['environment']['sqlite']} · "
              f"{res['environment']['platform']}", "", f"> {res['label_status']}", "",
             "| Metric | " + " | ".join(systems) + " |", "|---|" + "---|" * len(systems)]
    metrics = [("Complete evidence in top-10 (multi-document answerable)", "evidence_complete_top10_multi_doc"),
               ("Correct decision with required citations (answerable)", "decision_correct_answerable"),
               ("Correct decision (all questions)", "decision_correct_all"),
               ("Unsupported definitive decisions on missing/conflict cases (target 0)",
                "unsupported_definitive_on_missing_or_conflict"),
               ("Wrong definitive decisions on answerable questions", "wrong_definitive_on_answerable"),
               ("Correct abstentions (needs_input / insufficient)", "correct_abstentions_missing"),
               ("Conflicts flagged with both excerpts", "conflicts_flagged"),
               ("Automatic citation precision (gold page match; not reviewer-confirmed)", "auto_citation_precision"),
               ("Displayed citations that resolve (pack, page, quote)", "citations_resolved")]
    for label, k in metrics:
        lines.append(f"| {label} | " + " | ".join(frac(res["summary"][s][k]) for s in systems) + " |")
    lines.append("| Query latency p50 / p95 (ms, HTTP round trip) | " + " | ".join(
        f"{res['summary'][s]['latency_ms_p50']} / {res['summary'][s]['latency_ms_p95']}" for s in systems) + " |")
    lines += reconciled_markdown(res, systems)
    lines += ["", "## By question category (correct decisions)", "", "| Category | " + " | ".join(systems) + " |",
              "|---|" + "---|" * len(systems)]
    for cat in res["summary"][systems[0]]["by_category"]:
        lines.append(f"| {cat} | " + " | ".join(frac(res["summary"][s]["by_category"][cat]) for s in systems) + " |")
    lines += ["", "## Per question", "", "| ID | Category | Expected | " + " | ".join(systems) + " |",
              "|---|---|---|" + "---|" * len(systems)]
    for r in res["rows"]:
        cells = []
        for s in systems:
            x = r[s]
            mark = "✅" if x["decision_correct"] else "❌"
            ev = "" if x["evidence_complete_top10"] is None else (" · ev✓" if x["evidence_complete_top10"] else " · ev✗")
            cells.append(f"{mark} {x['status']}{ev}")
        lines.append(f"| {r['id']} | {r['category']} | {r['expected_status']} | " + " | ".join(cells) + " |")
    misses = [(r["id"], s, r[s]) for r in res["rows"] for s in systems if not r[s]["decision_correct"]]
    lines += ["", "## Misses", ""]
    if not misses:
        lines.append("None.")
    for qid, s, x in misses:
        lines.append(f"- **{qid} / {s}**: got `{x['status']}`; chain: {', '.join(x['source_chain']) or 'none'}; "
                     f"conclusion: {x['conclusion']}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Run the LinkRAG evaluation suite")
    parser.add_argument("--suite", default="heldout", choices=["dev", "heldout"])
    parser.add_argument("--manifest", default=None, help="real-document suite: JSON with packs, questions, labels")
    parser.add_argument("--worksheet", action="store_true", help="also write an anonymised reviewer worksheet")
    parser.add_argument("--compare", default="bm25,linkrag")
    parser.add_argument("--url", default=None, help="evaluate a running server instead of an in-process app")
    parser.add_argument("--seed", type=int, default=20261105)
    parser.add_argument("--no-distractors", action="store_true", help="omit the same-tender boilerplate PDFs")
    parser.add_argument("--out", default=str(ROOT / "eval" / "results"))
    parser.add_argument("--run-label", default=None, help="banner stating what kind of run this is, e.g. a "
                                                           "post-fix regression run on a disclosed set")
    parser.add_argument("--associations", default=None, help="a reviewer's association decisions (JSON) to apply "
                                                             "before asking: a manually confirmed run")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    res = run(args)
    if args.run_label:
        res = {"run_label": args.run_label, **res}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = args.suite + ("_no_distractors" if args.no_distractors and not args.manifest else "")
    (out / f"{stem}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    md = to_markdown(res)
    (out / f"{stem}.md").write_text(md, encoding="utf-8")
    if args.worksheet:
        sheet, key = write_worksheet(res, out, stem, args.seed)
        md += f"\nReviewer worksheet: {sheet}\nAnswer key (keep from reviewer): {key}\n"
    print(md)


if __name__ == "__main__":
    main()
