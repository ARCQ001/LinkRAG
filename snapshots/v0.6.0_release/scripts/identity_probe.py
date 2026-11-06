"""Document identity and rule probe for a real family, on any code version (diagnostic; changes nothing).

    python -m scripts.identity_probe --manifest eval/real/fresh_negd_786826/manifest.json \
        --code-dir snapshots/v0.4.0_pre_fresh --out eval/real/fresh_negd_786826/repro/identity_before_v0.4.0

Uploads the family's PDFs through the normal endpoint into a fresh temporary database and records, per document,
the detected role, tender, amendment number and issue date (plus the association evidence where the code version
has it), and every derived rule for the supported criteria with its page, value and quote.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CRITERIA = ("turnover", "net_worth", "similar_work", "emd")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--code-dir", default=None)
    parser.add_argument("--out", required=True)
    parser.add_argument("--no-sources", action="store_true", help="do not send the family's archive sources")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.code_dir:
        sys.path.insert(0, str((ROOT / args.code_dir).resolve()))
    from fastapi.testclient import TestClient
    import backend.api as api_module
    from backend.api import create_app
    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    work = Path(tempfile.mkdtemp(prefix="identity_probe_"))
    app = create_app(work / "probe.sqlite3")
    client = TestClient(app)
    pack = client.post("/v1/packs", json={"name": "identity probe"}).json()["id"]
    from scripts.family_sources import load_sources
    sources = {} if args.no_sources or args.code_dir else load_sources(manifest)
    for f in next(iter(manifest["packs"].values())):
        path = ROOT / f
        extra = {"data": {"source": json.dumps(sources[f])}} if f in sources else {}
        job = client.post(f"/v1/packs/{pack}/documents", files={"file": (path.name, path.read_bytes(),
                                                                          "application/pdf")}, **extra).json()["job"]
        while job["state"] in ("queued", "processing"):
            time.sleep(0.05)
            job = client.get(f"/v1/packs/{pack}/jobs/{job['id']}").json()
    store = app.state.store
    docs = []
    for m in store.pack_documents(pack):
        meta = m.get("meta") or {}
        docs.append({"file": m["display_name"], "state": m["extraction_state"], "role": m["doc_role"],
                     "tender_id": m["tender_id"], "amendment_no": m["amendment_no"], "issue_date": m["issue_date"],
                     "tender_id_source": meta.get("tender_id_source"), "association": meta.get("association")})
    associations = client.get(f"/v1/packs/{pack}/associations").json() if not args.code_dir else None
    rules = [{"id": r["id"], "kind": r["kind"], "criterion": r["criterion"], "file": r["display_name"],
              "page": r["page_num"], "tender_id": r["tender_id"], "value": r["value_display"],
              "value_inr": r["value_inr"], "quote": r["quote"][:300]}
             for r in store.pack_rules(pack) if r["criterion"] in CRITERIA]
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    record = {"manifest": args.manifest, "code": args.code_dir or "current working tree",
              "backend": api_module.__file__, "documents": docs, "criterion_rules": rules,
              "associations": associations}
    (out / "identity.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = [f"# Identity probe · {args.manifest} · code: {args.code_dir or 'current working tree'}", "",
             "| File | State | Role | Tender | Amendment no. | Issue date | How the tender was found |",
             "|---|---|---|---|---|---|---|"]
    for d in docs:
        assoc = d["association"] or {}
        how = assoc.get("status") or ((d["tender_id_source"] or {}).get("method") if d["tender_id_source"] else
                                      ("stated in the document" if d["tender_id"] else "-"))
        lines.append(f"| {d['file']} | {d['state']} | {d['role']} | {d['tender_id'] or '-'} | {d['amendment_no'] or '-'} "
                     f"| {d['issue_date'] or '-'} | {how} |")
    lines += ["", "| Rule | Kind | Criterion | File | Page | Tender | Value | Quote (start) |", "|---|---|---|---|---|---|---|---|"]
    for r in rules:
        lines.append(f"| R{r['id']} | {r['kind']} | {r['criterion']} | {r['file']} | {r['page']} | {r['tender_id'] or '-'} "
                     f"| {r['value'] or '-'} | {r['quote'][:90].replace('|', '/')} |")
    (out / "identity.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
