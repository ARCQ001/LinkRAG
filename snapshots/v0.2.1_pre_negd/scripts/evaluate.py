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
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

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


def ingest_suite(client, suite: str, seed: int, distractors: bool = True) -> dict[str, str]:
    packs = {}
    for folder in sorted(p for p in (ROOT / "eval" / suite).iterdir() if p.is_dir() and p.name != "results"):
        pack_id = client.post("/v1/packs", json={"name": f"eval {suite} {folder.name}"}).json()["id"]
        files = sorted(folder.glob("*.pdf")) + (sorted((folder / "distractors").glob("*.pdf")) if distractors else [])
        random.Random(seed).shuffle(files)
        for f in files:
            body = client.post(f"/v1/packs/{pack_id}/documents",
                               files={"file": (f.name, f.read_bytes(), "application/pdf")}).json()
            job = body.get("job")
            while job and job["state"] not in TERMINAL:
                time.sleep(0.02)
                job = client.get(f"/v1/packs/{pack_id}/jobs/{job['id']}").json()
            if job and job["state"] not in ("ready", "partial"):
                raise SystemExit(f"ingest failed for {f.name}: {job}")
        packs[folder.name] = pack_id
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
        correct = (concl.get("outcome") == gold["outcome"] and rule.get("value_inr") is not None
                   and abs(rule["value_inr"] - gold["value_inr"]) < 0.5 and answer.get("tender_id") == gold["tender_id"]
                   and all(covers(gold["evidence"], chain)))
    elif gold["status"] == "needs_input" and correct:
        correct = gold["required_field"] in [r["field"] for r in answer.get("required_input", [])]
    elif gold["status"] == "conflicting_evidence" and correct:
        correct = all(covers(gold["conflict_evidence"], chain))
    result["decision_correct"] = bool(correct)
    result["unsupported_definitive"] = gold["status"] != "supported" and answer["status"] == "supported"
    if answer["status"] == "supported" and gold["status"] == "supported":
        gold_hits = [any(c["filename"] == g["file"] and c["page"] == g["page"] for g in gold["evidence"]) for c in chain]
        result["auto_citation_precision"] = (sum(gold_hits), len(gold_hits))
    return result


def pct(values) -> float:
    values = sorted(values)
    return values[0] if len(values) == 1 else statistics.quantiles(values, n=100, method="inclusive")


def run(args) -> dict:
    questions = json.loads((ROOT / "eval" / args.suite / "questions.json").read_text(encoding="utf-8"))
    labels = {g["id"]: g for g in json.loads((ROOT / "eval" / args.suite / "labels.json").read_text(
        encoding="utf-8"))["labels"]}
    systems = [s.strip() for s in args.compare.split(",") if s.strip()]
    workdir = Path(tempfile.mkdtemp(prefix="linkrag_eval_"))
    client, where = make_client(args.url, workdir)
    started = time.perf_counter()
    packs = ingest_suite(client, args.suite, args.seed, not args.no_distractors)
    ingest_seconds = time.perf_counter() - started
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
            row[system] = scored | {"status": answer["status"], "latency_ms": round(latency, 2),
                                    "server_latency_ms": answer.get("latency_ms"),
                                    "conclusion": (answer.get("conclusion") or {}).get("text"),
                                    "source_chain": [f"{s['filename']} p{s['page']} [{s['role']}]"
                                                     for s in answer.get("source_chain", [])],
                                    "required_input": [r["field"] for r in answer.get("required_input", [])],
                                    "citations_resolved": [ok, total]}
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
        }
    with sqlite3.connect(":memory:") as cx:
        sqlite_version = cx.execute("select sqlite_version()").fetchone()[0]
    return {"suite": args.suite, "systems": systems, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "environment": {"python": sys.version.split()[0], "platform": platform.platform(),
                            "processor": platform.processor(), "sqlite": sqlite_version, "client": where,
                            "mode": "deterministic (offline, no provider key)", "seed": args.seed,
                            "context_budget": 10, "cache": "warm process; each pack ingested once before questions",
                            "distractors": "none" if args.no_distractors else
                            "one 6-page same-tender general-conditions PDF per pack (query terms, no rules)"},
            "ingest_seconds": round(ingest_seconds, 2), "packs": list(packs), "summary": summary, "rows": rows,
            "label_status": "Gold labels drafted by the coding agent; provisional until human review. Synthetic, "
                            "fictional documents only: external validity pending."}


def frac(pair) -> str:
    a, b = pair
    return f"{a}/{b}" + (f" ({100 * a / b:.0f}%)" if b else "")


def to_markdown(res: dict) -> str:
    systems = res["systems"]
    lines = [f"# Evaluation: `{res['suite']}` suite", "",
             f"Run at {res['run_at']} · {res['environment']['client']} · {res['environment']['mode']} · "
             f"Python {res['environment']['python']} · SQLite {res['environment']['sqlite']} · "
             f"{res['environment']['platform']}", "", f"> {res['label_status']}", "",
             "| Metric | " + " | ".join(systems) + " |", "|---|" + "---|" * len(systems)]
    metrics = [("Complete evidence in top-10 (multi-document answerable)", "evidence_complete_top10_multi_doc"),
               ("Correct decision with required citations (answerable)", "decision_correct_answerable"),
               ("Correct decision (all questions)", "decision_correct_all"),
               ("Unsupported definitive decisions on missing/conflict cases (target 0)",
                "unsupported_definitive_on_missing_or_conflict"),
               ("Correct abstentions (needs_input / insufficient)", "correct_abstentions_missing"),
               ("Conflicts flagged with both excerpts", "conflicts_flagged"),
               ("Automatic citation precision (gold page match; not reviewer-confirmed)", "auto_citation_precision"),
               ("Displayed citations that resolve (pack, page, quote)", "citations_resolved")]
    for label, k in metrics:
        lines.append(f"| {label} | " + " | ".join(frac(res["summary"][s][k]) for s in systems) + " |")
    lines.append("| Query latency p50 / p95 (ms, HTTP round trip) | " + " | ".join(
        f"{res['summary'][s]['latency_ms_p50']} / {res['summary'][s]['latency_ms_p95']}" for s in systems) + " |")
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
    parser.add_argument("--compare", default="bm25,linkrag")
    parser.add_argument("--url", default=None, help="evaluate a running server instead of an in-process app")
    parser.add_argument("--seed", type=int, default=20261105)
    parser.add_argument("--no-distractors", action="store_true", help="omit the same-tender boilerplate PDFs")
    parser.add_argument("--out", default=str(ROOT / "eval" / "results"))
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    res = run(args)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = args.suite + ("_no_distractors" if args.no_distractors else "")
    (out / f"{stem}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    md = to_markdown(res)
    (out / f"{stem}.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
