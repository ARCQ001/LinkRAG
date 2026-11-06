"""Reproduce the five wrong definitive LinkRAG answers on 890571 and name the first failing stage of each.

    python -m scripts.repro_890571 --code-dir snapshots/v0.3.0_pre_blind --out eval/real/blind_negd_890571/repro/before
    python -m scripts.repro_890571 --out eval/real/blind_negd_890571/repro/after

Identical inputs every time: the three published PDFs, uploaded through the normal endpoint into a fresh temporary
database, and the original question text. Stages, in pipeline order:
  pdf_table_extraction  the controlling text sits inside one stored passage (wrapped table cells rebuilt)
  authority_attribution every controlling document carries the tender; issuer rulings are attributed (B06)
  retrieval             LinkRAG's context holds every controlling passage
  amendment_applicability  the answer's rule comes from the controlling passage / an accepted exemption link
  answer_generation     question parsing (intent, bidder value) and the final decision and citations
"""
import argparse
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = ("pdf_table_extraction", "authority_attribution", "retrieval", "amendment_applicability", "answer_generation")


def norm(text: str) -> str:
    return " ".join(str(text).split()).casefold()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code-dir", default=None, help="run a frozen snapshot's backend instead of the current one")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.code_dir:
        sys.path.insert(0, str((ROOT / args.code_dir).resolve()))
    from fastapi.testclient import TestClient
    import backend.api as api_module
    from backend.api import create_app
    from backend.tender import parse_inputs, load_context

    family = ROOT / "eval" / "real" / "blind_negd_890571"
    spec = json.loads((family / "repro_spec.json").read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in json.loads((family / "questions.json").read_text(encoding="utf-8"))}
    manifest = json.loads((family / "manifest.json").read_text(encoding="utf-8"))
    work = Path(tempfile.mkdtemp(prefix="repro890571_"))
    db_path = work / "repro.sqlite3"
    app = create_app(db_path)
    client = TestClient(app)
    pack = client.post("/v1/packs", json={"name": "repro 890571"}).json()["id"]
    for f in manifest["packs"]["negd_890571"]:
        path = ROOT / f
        job = client.post(f"/v1/packs/{pack}/documents", files={"file": (path.name, path.read_bytes(),
                                                                          "application/pdf")}).json()["job"]
        while job["state"] in ("queued", "processing"):
            time.sleep(0.05)
            job = client.get(f"/v1/packs/{pack}/jobs/{job['id']}").json()
    cx = sqlite3.connect(db_path)
    cx.row_factory = sqlite3.Row
    docs = {r["display_name"]: dict(r) for r in cx.execute("SELECT * FROM pack_documents WHERE pack_id=?", (pack,))}
    store = app.state.store
    ctx = load_context(store, pack)
    results = {}
    for cid, case in spec["cases"].items():
        q = questions[cid]
        answers = {s: client.post(f"/v1/packs/{pack}/ask", json={"question": q["question"], **q.get("form", {}),
                                                                 "retrieval": s}).json()
                   for s in ("bm25", "bm25_suppressed", "linkrag")}
        ans = answers["linkrag"]
        facts, failures = {}, []
        holders = []
        for c in case["controlling"]:
            doc = docs.get(c["file"], {})
            rows = cx.execute("SELECT id, content FROM chunks WHERE document_id=? AND page_num=?",
                              (doc.get("document_id"), c["page"])).fetchall()
            hit = [r["id"] for r in rows if norm(c["text"]) in norm(r["content"])]
            holders.append(hit)
            facts.setdefault("extraction", []).append({"file": c["file"], "page": c["page"], "text": c["text"],
                                                       "passages_holding_it": hit})
        if any(not h for h in holders):
            failures.append("pdf_table_extraction")
        tenders = {c["file"]: docs.get(c["file"], {}).get("tender_id") for c in case["controlling"]}
        facts["tender_attribution"] = tenders
        authority_ok = all(t == spec["tender_id"] for t in tenders.values())
        if case.get("authority_rule"):
            ar = case["authority_rule"]
            doc = docs.get(ar["file"], {})
            kinds = [r["kind"] for r in cx.execute(
                "SELECT r.kind FROM tender_rules r JOIN chunks c ON c.id=r.chunk_id WHERE r.pack_id=? AND "
                "c.document_id=? AND c.page_num=?", (pack, doc.get("document_id"), ar["page"]))]
            facts["rules_on_ruling_page"] = kinds
            authority_ok = authority_ok and ar["kind"] in kinds
        if not authority_ok:
            failures.append("authority_attribution")
        context = set(ans.get("retrieval", {}).get("context_chunk_ids", []))
        facts["in_linkrag_context"] = [bool(set(h) & context) for h in holders]
        if not all(facts["in_linkrag_context"]):
            failures.append("retrieval")
        chain_chunks = {s["chunk_id"] for s in ans.get("source_chain", [])}
        rule = (ans.get("conclusion") or {}).get("applicable_rule") or {}
        exp = case["expect"]
        if exp["outcome"] == "exempt":
            applicable_ok = (ans.get("conclusion") or {}).get("outcome") == "exempt"
        else:
            applicable_ok = bool(holders[0]) and bool(set(holders[0]) & chain_chunks) and \
                rule.get("value_inr") is not None and abs(rule["value_inr"] - exp["value_inr"]) < 1
        facts["applicable_rule"] = {"value": rule.get("value_display"), "chain": [
            f"{s['filename']} p{s['page']} [{s['role']}]" for s in ans.get("source_chain", [])]}
        if not applicable_ok:
            failures.append("amendment_applicability")
        inp = parse_inputs(q["question"], q.get("form", {}), ctx)
        parsed = {"intent": inp.intent, "bidder_value_inr": inp.bidder_value.inr if inp.bidder_value else None}
        facts["question_parse"] = parsed
        concl = ans.get("conclusion") or {}
        decision_ok = ans.get("status") == exp["status"] and concl.get("outcome") == exp["outcome"] and \
            parsed["intent"] == exp["intent"] and parsed["bidder_value_inr"] == exp["bidder_value_inr"] and \
            all(bool(set(h) & chain_chunks) for h in holders)
        if exp["value_inr"] is not None:
            decision_ok = decision_ok and rule.get("value_inr") is not None and abs(rule["value_inr"] - exp["value_inr"]) < 1
        if not decision_ok:
            failures.append("answer_generation")
        results[cid] = {"first_failing_stage": next((s for s in STAGES if s in failures), "pass"),
                        "all_failing": failures, "linkrag": {"status": ans.get("status"), "conclusion": concl.get("text")},
                        "other_systems": {s: {"status": a.get("status"), "conclusion": (a.get("conclusion") or {}).get("text")}
                                          for s, a in answers.items() if s != "linkrag"},
                        "facts": facts}
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    code = args.code_dir or "current working tree"
    (out / "repro.json").write_text(json.dumps({"code": code, "backend": api_module.__file__, "results": results},
                                               indent=1, ensure_ascii=False), encoding="utf-8")
    lines = [f"# 890571 reproduction · code: {code}", "", "| Case | LinkRAG answer | First failing stage | All failing |",
             "|---|---|---|---|"]
    for cid, r in results.items():
        lines.append(f"| {cid} | {r['linkrag']['status']}: {(r['linkrag']['conclusion'] or '')[:150]} | "
                     f"**{r['first_failing_stage']}** | {', '.join(r['all_failing']) or '—'} |")
    (out / "repro.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
