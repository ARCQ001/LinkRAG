"""Real-document diagnostic: upload a corpus through the normal endpoints, ask with BM25 and LinkRAG, save raw answers,
and locate the first failing pipeline step for every miss.

    python -m scripts.real_diagnostic --url http://127.0.0.1:8010 --db <server sqlite path> \
        --spec eval/real/negd_885957/diagnostic.json --gold eval/real/negd_885957/diagnostic_gold.json \
        --out eval/real/negd_885957/runs/before

The prober opens the server's SQLite database READ-ONLY to inspect extracted passages, rules and links. Gold data is
used only here, never sent to the application. Stages, in pipeline order:
  pdf_table_extraction -> retrieval -> authority_attribution -> amendment_applicability -> answer_generation
"""
import argparse
import json
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
SYSTEMS = ("bm25", "bm25_suppressed", "linkrag")


def norm(text: str) -> str:
    return " ".join(str(text).split()).casefold()


def upload_all(client, spec, pack_name):
    pack = client.post("/v1/packs", json={"name": pack_name}).raise_for_status().json()["id"]
    jobs = []
    for item in spec["corpus"]:
        path = ROOT / item["path"]
        resp = client.post(f"/v1/packs/{pack}/documents", files={"file": (path.name, path.read_bytes(), "application/pdf")})
        body = resp.json()
        job = body.get("job")
        while job and job["state"] in ("queued", "processing"):
            time.sleep(0.2)
            job = client.get(f"/v1/packs/{pack}/jobs/{job['id']}").json()
        jobs.append({"id": item["id"], "file": path.name, "http": resp.status_code, "job": job,
                     "membership": body.get("membership")})
    return pack, jobs


class Probe:
    def __init__(self, db_path: Path, pack_id: str):
        self.cx = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        self.cx.row_factory = sqlite3.Row
        self.pack = pack_id
        self.docs = {r["display_name"]: dict(r) for r in self.cx.execute(
            "SELECT * FROM pack_documents WHERE pack_id=?", (pack_id,))}

    def passages_on(self, file, page):
        doc = self.docs.get(file)
        if not doc:
            return []
        return [dict(r) for r in self.cx.execute("SELECT id, content FROM chunks WHERE document_id=? AND page_num=?",
                                                  (doc["document_id"], page))]

    def page_text(self, file, page):
        doc = self.docs.get(file)
        row = doc and self.cx.execute("SELECT text, status FROM pages WHERE document_id=? AND page_num=?",
                                      (doc["document_id"], page)).fetchone()
        return dict(row) if row else None

    def locate(self, ev):
        hits = [p for p in self.passages_on(ev["file"], ev["page"]) if norm(ev["quote"]) in norm(p["content"])]
        page = self.page_text(ev["file"], ev["page"])
        return {"file": ev["file"], "page": ev["page"], "quote": ev["quote"], "chunk_ids": [h["id"] for h in hits],
                "in_page_text": bool(page and norm(ev["quote"]) in norm(page["text"])),
                "page_status": page["status"] if page else "missing",
                "passage_excerpt": hits[0]["content"][:400] if hits else None}

    def rules_on(self, chunk_ids):
        if not chunk_ids:
            return []
        marks = ",".join("?" for _ in chunk_ids)
        return [dict(r) for r in self.cx.execute(
            f"SELECT id, chunk_id, kind, tender_id, clause, target_clause, criterion, value_display, value_inr, lots, "
            f"categories, effective_date, quote FROM tender_rules WHERE pack_id=? AND chunk_id IN ({marks})",
            (self.pack, *chunk_ids))]

    def links_between(self, src_chunks, dst_chunks):
        if not src_chunks or not dst_chunks:
            return []
        a = ",".join("?" for _ in src_chunks)
        b = ",".join("?" for _ in dst_chunks)
        return [dict(r) for r in self.cx.execute(
            f"SELECT relation, validation_state, reason, source_chunk_id, target_chunk_id FROM tender_links "
            f"WHERE pack_id=? AND source_chunk_id IN ({a}) AND target_chunk_id IN ({b})",
            (self.pack, *src_chunks, *dst_chunks))]

    def accepted_from(self, chunk_ids):
        if not chunk_ids:
            return []
        marks = ",".join("?" for _ in chunk_ids)
        return [dict(r) for r in self.cx.execute(
            f"SELECT relation, validation_state, source_chunk_id, target_chunk_id FROM tender_links WHERE pack_id=? "
            f"AND validation_state='accepted' AND relation IN ('amends','exception_to','deletes','exempts') "
            f"AND source_chunk_id IN ({marks})", (self.pack, *chunk_ids))]


def chain_covers(answer, ev):
    return any(s.get("filename") == ev["file"] and s.get("page") == ev["page"]
               and norm(ev["quote"]) in norm(s.get("passage") or s.get("quote") or "") for s in answer.get("source_chain", []))


STAGES = ("pdf_table_extraction", "authority_attribution", "retrieval", "amendment_applicability", "answer_generation")
CELL_RE = __import__("re").compile(r"(?:^|; )([^:;\n]{1,90}?): ")


def cell_header_at(passage: str, offset: int) -> str | None:
    """Header of the 'Header: value' table cell that contains offset (None for prose passages)."""
    header = None
    for m in CELL_RE.finditer(passage):
        if m.start() > offset:
            break
        header = m.group(1)
    return header


def authority_of(header: str | None) -> str:
    import re
    h = (header or "").casefold()
    if re.search(r"\b(response|reply|revised|clarification by|amended|modified|decision|ruling)\b", h):
        return "issuer"
    if re.search(r"\b(existing|statement as per|as per (?:rfe|rfp|tender|nit)|original)\b", h):
        return "restated_existing"
    if re.search(r"\b(query|queries|bidder|suggest|request)\b", h):
        return "bidder"
    return "neutral"


def full_checks(gold, answer, probe: Probe, located):
    """Evaluate every stage independently (v2). Returns (first_failure, failures, facts)."""
    facts, failures = {}, []
    required = gold["base"] + gold["revision"]
    loc = [located[(e["file"], e["page"], e["quote"])] for e in required]
    facts["extraction"] = [{k: l[k] for k in ("file", "page", "quote", "chunk_ids", "in_page_text", "page_status")}
                           for l in loc]
    if any(not l["chunk_ids"] for l in loc):
        failures.append("pdf_table_extraction")
    # authority: tender/issuer attribution and bidder or restated text treated as operative
    facts["tender_attribution"] = {e["file"]: probe.docs.get(e["file"], {}).get("tender_id") for e in required}
    facts["doc_roles"] = {e["file"]: probe.docs.get(e["file"], {}).get("doc_role") for e in required}
    tenders = set(facts["tender_attribution"].values())
    nonoperative = []
    for row in probe.cx.execute("""SELECT r.kind, r.criterion, r.value_display, r.value_inr, r.quote_start, c.content, c.page_num,
                                   m.display_name FROM tender_rules r JOIN chunks c ON c.id=r.chunk_id
                                   JOIN pack_documents m ON m.document_id=c.document_id AND m.pack_id=r.pack_id
                                   WHERE r.pack_id=? AND r.kind IN ('requirement','modification','exemption','deletion')""",
                                (probe.pack,)):
        auth = authority_of(cell_header_at(row["content"], row["quote_start"]))
        if auth in ("bidder", "restated_existing") and row["display_name"] in {e["file"] for e in gold["revision"]}:
            nonoperative.append({"page": row["page_num"], "authority": auth, "kind": row["kind"],
                                 "criterion": row["criterion"], "value": row["value_display"]})
    facts["rules_from_bidder_or_restated_cells"] = nonoperative
    rule = (answer.get("conclusion") or {}).get("applicable_rule") or {}
    facts["answer_uses_bidder_value"] = any(rule.get("value_inr") == f.get("value_inr") for f in gold.get("forbidden", []))
    if None in tenders or len(tenders) > 1 or nonoperative or facts["answer_uses_bidder_value"]:
        failures.append("authority_attribution")
    context = set(answer.get("retrieval", {}).get("context_chunk_ids", []))
    facts["retrieval"] = [{"file": l["file"], "page": l["page"], "in_context": bool(set(l["chunk_ids"]) & context)}
                          for l in loc]
    if not all(f["in_context"] for f in facts["retrieval"]):
        failures.append("retrieval")
    base_chunks = [c for l in loc[:len(gold["base"])] for c in l["chunk_ids"]]
    rev_chunks = [c for l in loc[len(gold["base"]):] for c in l["chunk_ids"]]
    facts["base_rules"] = probe.rules_on(base_chunks)
    facts["revision_rules"] = probe.rules_on(rev_chunks)
    facts["revision_to_base_links"] = probe.links_between(rev_chunks, base_chunks)
    if not any(l["validation_state"] == "accepted" for l in facts["revision_to_base_links"]):
        failures.append("amendment_applicability")
    concl = answer.get("conclusion") or {}
    ok = answer.get("status") == gold["status"] and all(chain_covers(answer, e) for e in required)
    if gold["outcome"] == "requirement":
        ok = ok and concl.get("outcome") == "requirement" and abs((rule.get("value_inr") or -1) - gold["value_inr"]) < 1
    else:
        ok = ok and concl.get("outcome") == gold["outcome"]
    facts["answer"] = {"status": answer.get("status"), "outcome": concl.get("outcome"), "value": rule.get("value_display"),
                       "chain": [f"{s['filename']} p{s['page']} [{s['role']}]" for s in answer.get("source_chain", [])]}
    if not ok:
        failures.append("answer_generation")
    first = next((s for s in STAGES if s in failures), "pass")
    return first, failures, facts


def classify(gold, answer, probe: Probe, located, system):
    """v1 classifier used for the first run: return (stage, facts) for the first failing step in its fixed order."""
    facts = {}
    required = gold["base"] + gold["revision"]
    loc = [located[(e["file"], e["page"], e["quote"])] for e in required]
    facts["extraction"] = [{k: l[k] for k in ("file", "page", "quote", "chunk_ids", "in_page_text", "page_status")}
                           for l in loc]
    merged = []
    superseded = gold.get("superseded_value_inr") or []
    for e, l in zip(gold["revision"], loc[len(gold["base"]):]):
        for cid in l["chunk_ids"]:
            vals = [r["value_inr"] for r in probe.rules_on([cid]) if r["value_inr"]]
            if any(v in superseded for v in vals):
                merged.append({"chunk_id": cid, "values": vals})
    facts["revision_passage_mixes_existing_column"] = merged
    if any(not l["chunk_ids"] for l in loc) or merged:
        return "pdf_table_extraction", facts
    context = set(answer.get("retrieval", {}).get("context_chunk_ids", []))
    facts["retrieval"] = [{"file": l["file"], "page": l["page"], "in_context": bool(set(l["chunk_ids"]) & context)}
                          for l in loc]
    if not all(f["in_context"] for f in facts["retrieval"]):
        return "retrieval", facts
    base_chunks = [c for l in loc[:len(gold["base"])] for c in l["chunk_ids"]]
    rev_chunks = [c for l in loc[len(gold["base"]):] for c in l["chunk_ids"]]
    base_rules, rev_rules = probe.rules_on(base_chunks), probe.rules_on(rev_chunks)
    facts["base_rules"] = base_rules
    facts["revision_rules"] = rev_rules
    tenders = {probe.docs[e["file"]]["tender_id"] for e in required if e["file"] in probe.docs}
    facts["tender_attribution"] = {e["file"]: probe.docs.get(e["file"], {}).get("tender_id") for e in required}
    facts["doc_roles"] = {e["file"]: probe.docs.get(e["file"], {}).get("doc_role") for e in required}
    forbidden_hits = []
    for f in gold.get("forbidden", []):
        fl = probe.locate(f)
        bad = [r for r in probe.rules_on(fl["chunk_ids"]) if r["kind"] in ("requirement", "modification")]
        accepted = probe.accepted_from(fl["chunk_ids"])
        if bad:
            forbidden_hits.append({"source": f"{f['file']} p{f['page']}", "rules": bad, "accepted_links": accepted})
    facts["bidder_text_rules"] = forbidden_hits
    rule = (answer.get("conclusion") or {}).get("applicable_rule") or {}
    cited_forbidden = [f for f in gold.get("forbidden", []) if rule.get("value_inr") == f.get("value_inr")]
    facts["answer_uses_bidder_value"] = bool(cited_forbidden)
    if None in tenders or len(tenders) > 1 or any(h["accepted_links"] for h in forbidden_hits) or cited_forbidden:
        return "authority_attribution", facts
    links = probe.links_between(rev_chunks, base_chunks)
    facts["revision_to_base_links"] = links
    if not any(l["validation_state"] == "accepted" for l in links):
        return "amendment_applicability", facts
    ok = answer["status"] == gold["status"] and all(chain_covers(answer, e) for e in required)
    concl = answer.get("conclusion") or {}
    if gold["outcome"] == "requirement":
        ok = ok and concl.get("outcome") == "requirement" and abs((rule.get("value_inr") or -1) - gold["value_inr"]) < 1
    else:
        ok = ok and concl.get("outcome") == gold["outcome"]
    facts["answer"] = {"status": answer["status"], "outcome": concl.get("outcome"),
                       "value": rule.get("value_display"), "chain": [f"{s['filename']} p{s['page']} [{s['role']}]"
                                                                     for s in answer.get("source_chain", [])]}
    return ("pass" if ok else "answer_generation"), facts


def reclassify(run_dir: Path, db: Path, gold_path: Path, spec_path: Path):
    """Re-score saved raw answers with the v2 checks; never re-asks the server."""
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    gold = json.loads(gold_path.read_text(encoding="utf-8"))["gold"]
    meta = json.loads((run_dir / "ingest.json").read_text(encoding="utf-8"))["meta"]
    raw = json.loads((run_dir / "raw_answers.json").read_text(encoding="utf-8"))
    probe = Probe(db, meta["pack_id"])
    located = {(e["file"], e["page"], e["quote"]): probe.locate(e)
               for g in gold.values() for e in g["base"] + g["revision"] + g.get("forbidden", [])}
    rows = []
    for key, item in raw.items():
        qid, system = key.split("/")
        if qid not in gold:
            continue
        q = next(x for x in spec["questions"] if x["id"] == qid)
        first, failures, facts = full_checks(gold[qid], item["body"], probe, located)
        rows.append({"id": qid, "case": q["case"], "system": system, "first_failure": first, "failures": failures,
                     "status": item["body"].get("status"), "conclusion": (item["body"].get("conclusion") or {}).get("text"),
                     "facts": facts})
    (run_dir / "diagnosis_v2.json").write_text(json.dumps({"meta": meta, "classifier": "v2 (all stages)", "results": rows},
                                                          indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    lines = [f"# Diagnosis v2 (every stage checked): {meta['label']}", "",
             "Stage order follows this architecture: extraction, then ingest-time authority attribution (tender, issuer, "
             "bidder vs issuer text), then retrieval (LinkRAG's chain depends on attribution), then amendment "
             "applicability (accepted revision-to-base link), then the final answer.", "",
             "| Case | System | Status | First failing step | All failing checks |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} {r['case']} | {r['system']} | {r['status']} | **{r['first_failure']}** | "
                     f"{', '.join(r['failures']) or '—'} |")
    (run_dir / "diagnosis_v2.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "reclassify":
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        reclassify(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]))
        return
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--db", required=True, help="the server's SQLite file (opened read-only)")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--gold", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--systems", default="bm25,linkrag")
    parser.add_argument("--label", default="run")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    gold = json.loads(Path(args.gold).read_text(encoding="utf-8"))["gold"]
    systems = [s for s in args.systems.split(",") if s]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=args.url.rstrip("/"), timeout=300) as client:
        health = client.get("/v1/health").json()
        started = time.perf_counter()
        pack, jobs = upload_all(client, spec, f"NeGD 2025_DIT_885957_1 diagnostic ({args.label})")
        ingest_s = time.perf_counter() - started
        documents = client.get(f"/v1/packs/{pack}/documents").json()["documents"]
        raw = {}
        for q in spec["questions"]:
            for system in systems:
                resp = client.post(f"/v1/packs/{pack}/ask",
                                   json={"question": q["question"], **q.get("form", {}), "retrieval": system})
                raw[f"{q['id']}/{system}"] = {"http": resp.status_code, "body": resp.json()}
    probe = Probe(Path(args.db), pack)
    located = {}
    for g in gold.values():
        for e in g["base"] + g["revision"] + g.get("forbidden", []):
            located[(e["file"], e["page"], e["quote"])] = probe.locate(e)
    results = []
    for q in spec["questions"]:
        for system in systems:
            answer = raw[f"{q['id']}/{system}"]["body"]
            if raw[f"{q['id']}/{system}"]["http"] != 200:
                results.append({"id": q["id"], "case": q["case"], "system": system, "stage": "http_error",
                                "facts": answer})
                continue
            stage, facts = classify(gold[q["id"]], answer, probe, located, system)
            results.append({"id": q["id"], "case": q["case"], "system": system, "stage": stage,
                            "status": answer["status"], "conclusion": (answer.get("conclusion") or {}).get("text"),
                            "facts": facts})
    meta = {"label": args.label, "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "server": args.url, "health": health, "pack_id": pack, "ingest_seconds": round(ingest_s, 1),
            "nature": spec["nature"], "as_of": spec["as_of"]}
    (out / "ingest.json").write_text(json.dumps({"meta": meta, "jobs": jobs, "documents": documents}, indent=1,
                                                ensure_ascii=False), encoding="utf-8")
    (out / "raw_answers.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "located_evidence.json").write_text(json.dumps([v for v in located.values()], indent=1,
                                                          ensure_ascii=False), encoding="utf-8")
    (out / "diagnosis.json").write_text(json.dumps({"meta": meta, "results": results}, indent=1, ensure_ascii=False,
                                                   default=str), encoding="utf-8")
    lines = [f"# Diagnostic run: {args.label}", "", f"{meta['run_at_utc']} · {args.url} · ingest {meta['ingest_seconds']} s",
             "", f"> {spec['nature']}", "", "## Ingestion", "", "| File | Job state | Pages | Passages | Tender | Role | Warnings |",
             "|---|---|---|---|---|---|---|"]
    by_name = {d["display_name"]: d for d in documents}
    for j in jobs:
        d = by_name.get(j["file"], {})
        job = j["job"] or {}
        lines.append(f"| {j['file']} | {job.get('state') or 'duplicate'} | {d.get('page_count')} | {d.get('passage_count')} "
                     f"| {d.get('tender_id')} | {d.get('doc_role')} | {'; '.join(d.get('warnings') or [])[:160]} |")
    lines += ["", "## Results", "", "| Case | System | Status | First failing step | Answer |", "|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} {r['case']} | {r['system']} | {r.get('status')} | **{r['stage']}** | "
                     f"{(r.get('conclusion') or '')[:220]} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
