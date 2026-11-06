"""First failing pipeline stage for each case of a real family, through the normal upload and ask endpoints.

    python -m scripts.stage_probe --family eval/real/fresh_negd_786826 --out eval/real/fresh_negd_786826/stages/auto
    python -m scripts.stage_probe --family eval/real/fresh_negd_786826 --assume <decisions.json> --out …/stages/assumed

Stages, in pipeline order, checked for every case in the family's repro_spec.json (diagnostic expectations, kept with
the labels and pending the same review):
  pdf_table_extraction     every controlling text sits inside one stored passage
  document_identity        each controlling document has the expected role and is associated with the expected tender
  retrieval                LinkRAG's context holds every controlling passage
  rule_interpretation      the controlling passage yields the expected rule (kind, value, and the case's criterion
                           from scope.json when the product supports it)
  amendment_applicability  the answer applies the expected rule (outcome and value)
  answer_generation        status, intent, bidder value, requested input and citations
Later stages are still checked after an earlier one fails, so a passing identity check never hides a wrong rule.

--assume applies association decisions before asking. Such a run is a DIAGNOSTIC of what follows identity; it is not
a manually confirmed result unless the decisions file comes from a human reviewer.
"""
import argparse
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = ("pdf_table_extraction", "document_identity", "retrieval", "rule_interpretation", "amendment_applicability",
          "answer_generation")


def norm(text: str) -> str:
    return " ".join(str(text).split()).casefold()


def case_criterion(scope_case: dict) -> str | None:
    """The engine criterion a case is about, from the family's scope.json ("similar_work (…)" → similar_work)."""
    from backend.tender import CRITERIA
    words = str(scope_case.get("criterion") or "").split()
    return words[0] if scope_case.get("product_supported") and words and words[0] in CRITERIA else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--assume", default=None, help="association decisions to apply first (diagnostic)")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from fastapi.testclient import TestClient
    from backend.api import create_app
    from backend.tender import load_context, parse_inputs
    from scripts.evaluate import apply_decisions
    from scripts.family_sources import load_sources

    family = ROOT / args.family
    spec = json.loads((family / "repro_spec.json").read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in json.loads((family / "questions.json").read_text(encoding="utf-8"))}
    manifest = json.loads((family / "manifest.json").read_text(encoding="utf-8"))
    scope_path = family / "scope.json"
    scope = json.loads(scope_path.read_text(encoding="utf-8"))["cases"] if scope_path.exists() else {}
    work = Path(tempfile.mkdtemp(prefix="stage_probe_"))
    db_path = work / "probe.sqlite3"
    app = create_app(db_path)
    client = TestClient(app)
    pack = client.post("/v1/packs", json={"name": "stage probe"}).json()["id"]
    sources = load_sources(manifest)
    for f in next(iter(manifest["packs"].values())):
        path = ROOT / f
        extra = {"data": {"source": json.dumps(sources[f])}} if f in sources else {}
        job = client.post(f"/v1/packs/{pack}/documents", files={"file": (path.name, path.read_bytes(),
                                                                          "application/pdf")}, **extra).json()["job"]
        while job["state"] in ("queued", "processing"):
            time.sleep(0.05)
            job = client.get(f"/v1/packs/{pack}/jobs/{job['id']}").json()
    applied = apply_decisions(client, {"pack": pack}, str(Path(args.assume).resolve().relative_to(ROOT))) \
        if args.assume else []
    cx = sqlite3.connect(db_path)
    cx.row_factory = sqlite3.Row
    docs = {d["display_name"]: d for d in client.get(f"/v1/packs/{pack}/documents").json()["documents"]}
    ctx = load_context(app.state.store, pack)
    results = {}
    for cid, case in spec["cases"].items():
        q = questions[cid]
        ans = client.post(f"/v1/packs/{pack}/ask", json={"question": q["question"], **q.get("form", {}),
                                                         "retrieval": "linkrag"}).json()
        failures, facts = [], {}
        holders = []
        for c in case["controlling"]:
            doc = docs.get(c["file"], {})
            rows = cx.execute("SELECT id, content FROM chunks WHERE document_id=? AND page_num=?",
                              (doc.get("document_id"), c["page"])).fetchall()
            holders.append([r["id"] for r in rows if norm(c["text"]) in norm(r["content"])])
        facts["passages_holding_controlling_text"] = holders
        if any(not h for h in holders):
            failures.append("pdf_table_extraction")
        identity = []
        for c in case["controlling"]:
            doc = docs.get(c["file"], {})
            assoc = (doc.get("meta") or {}).get("association") or {}
            ok = doc.get("tender_id") == spec["tender_id"] and (not c.get("role") or doc.get("doc_role") == c["role"])
            identity.append({"file": c["file"], "role": doc.get("doc_role"), "tender_id": doc.get("tender_id"),
                             "status": assoc.get("status"), "ok": ok})
        facts["identity"] = identity
        if not all(i["ok"] for i in identity):
            failures.append("document_identity")
        context = set(ans.get("retrieval", {}).get("context_chunk_ids", []))
        facts["in_linkrag_context"] = [bool(set(h) & context) for h in holders]
        if not all(facts["in_linkrag_context"]):
            failures.append("retrieval")
        interpreted = []
        criterion = case_criterion(scope.get(cid, {}))
        for c, h in zip(case["controlling"], holders):
            want = dict(c.get("rule") or {})
            if criterion and "criterion" not in want:
                want["criterion"] = criterion
            if not want:
                continue
            extracted = [r for r in ctx.rules.values() if r["chunk_id"] in h]
            found = [r for r in extracted if (not want.get("kind") or r["kind"] == want["kind"])
                     and (not want.get("criterion") or r.get("criterion") == want["criterion"])
                     and (want.get("value_inr") is None or (r.get("value_inr") is not None
                                                            and abs(r["value_inr"] - want["value_inr"]) < 1))]
            interpreted.append({"file": c["file"], "page": c["page"], "want": want, "found": bool(found),
                                "extracted": [{"id": r["id"], "kind": r["kind"], "criterion": r.get("criterion"),
                                               "value": r.get("value_display")} for r in extracted]})
        facts["rules"] = interpreted
        if not all(i["found"] for i in interpreted):
            failures.append("rule_interpretation")
        concl = ans.get("conclusion") or {}
        rule = concl.get("applicable_rule") or {}
        exp = case["expect"]
        if exp["status"] == "supported":
            applies = concl.get("outcome") == exp["outcome"] and (
                exp.get("value_inr") is None or (rule.get("value_inr") is not None and
                                                 abs(rule["value_inr"] - exp["value_inr"]) < 1))
            if not applies:
                failures.append("amendment_applicability")
        inp = parse_inputs(q["question"], q.get("form", {}), ctx)
        chain = {s["chunk_id"] for s in ans.get("source_chain", [])}
        fields = [r["field"] for r in ans.get("required_input", [])]
        ok = ans.get("status") == exp["status"] and \
            (exp.get("intent") is None or inp.intent == exp["intent"]) and \
            (exp.get("bidder_value_inr", "skip") == "skip" or
             (inp.bidder_value.inr if inp.bidder_value else None) == exp["bidder_value_inr"]) and \
            (exp.get("required_field") is None or exp["required_field"] in fields) and \
            (exp["status"] != "supported" or all(set(h) & chain for h in holders))
        if not ok:
            failures.append("answer_generation")
        facts["answer"] = {"status": ans.get("status"), "fields": fields, "intent": inp.intent,
                           "value": rule.get("value_display"), "outcome": concl.get("outcome"),
                           "chain": [f"{s['filename']} p{s['page']} [{s['role']}]" for s in ans.get("source_chain", [])]}
        results[cid] = {"first_failing_stage": next((s for s in STAGES if s in failures), "pass"),
                        "all_failing": failures, "conclusion": concl.get("text"), "facts": facts}
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    label = ("DIAGNOSTIC with assumed associations (" + args.assume + "); not a measured or manually confirmed result"
             if args.assume else "automatic associations only")
    (out / "stages.json").write_text(json.dumps({"family": args.family, "mode": label, "applied": applied,
                                                 "results": results}, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = [f"# First failing stage · {args.family}", "", f"Mode: **{label}**.", "",
             "| Case | First failing stage | All failing | Status | Answer |", "|---|---|---|---|---|"]
    for cid, r in results.items():
        lines.append(f"| {cid} | **{r['first_failing_stage']}** | {', '.join(r['all_failing']) or '—'} | "
                     f"{r['facts']['answer']['status']} {','.join(r['facts']['answer']['fields'])} | "
                     f"{(r['conclusion'] or '')[:140]} |")
    (out / "stages.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
