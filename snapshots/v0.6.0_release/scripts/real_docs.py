"""Acquire and inspect real (official) tender documents with full provenance.

    python -m scripts.real_docs acquire eval/real/negd_885957/sources.json external/negd_885957
    python -m scripts.real_docs inspect eval/real/negd_885957/sources.json external/negd_885957

Each download goes into its own new, empty directory under the target folder (which is git-ignored because the
redistribution terms of the documents are unclear); only the manifest, hashes and findings are kept in the repo.
Downloaded PDFs are treated as untrusted data: they are only parsed, never executed.
"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import httpx

try:
    import pymupdf as fitz
except ImportError:  # PyMuPDF < 1.24.3
    import fitz

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) LinkRAG-provenance/0.3 (manual research download)"


def acquire(sources: Path, target: Path):
    spec = json.loads(sources.read_text(encoding="utf-8"))
    target.mkdir(parents=True, exist_ok=True)
    log_path = target / "acquisition_log.json"
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {}
    with httpx.Client(follow_redirects=True, timeout=120, headers={"User-Agent": UA}) as client:
        for doc in spec["documents"]:
            if doc["id"] in log and log[doc["id"]].get("sha256"):
                print(f"{doc['id']}: already downloaded")
                continue
            folder = target / doc["id"]
            if folder.exists() and any(folder.iterdir()):
                raise SystemExit(f"{folder} is not empty; refusing to mix downloads")
            folder.mkdir(parents=True, exist_ok=True)
            started = datetime.now(timezone.utc).isoformat(timespec="seconds")
            try:
                resp = client.get(doc["url"])
            except httpx.HTTPError as exc:
                log[doc["id"]] = {"url": doc["url"], "error": f"{type(exc).__name__}: {exc}", "attempted_at": started}
                print(f"{doc['id']}: ERROR {exc}")
                continue
            entry = {"url": doc["url"], "final_url": str(resp.url), "status": resp.status_code,
                     "downloaded_at_utc": started, "content_type": resp.headers.get("content-type"),
                     "last_modified": resp.headers.get("last-modified"), "etag": resp.headers.get("etag"),
                     "size_bytes": len(resp.content)}
            if resp.status_code == 200 and resp.content.startswith(b"%PDF"):
                name = re.sub(r"[^\w.\-]", "_", Path(str(resp.url)).name)[:120] or "document.pdf"
                if not name.lower().endswith(".pdf"):  # e.g. index.aspx?id=… links that serve a PDF
                    name += ".pdf"
                (folder / name).write_bytes(resp.content)
                entry.update(file=f"{doc['id']}/{name}", sha256=hashlib.sha256(resp.content).hexdigest())
            else:
                entry["error"] = "not a PDF or HTTP error"
            log[doc["id"]] = entry
            print(f"{doc['id']}: {resp.status_code} {entry['size_bytes']} bytes {entry.get('sha256', '')[:16]}")
            log_path.write_text(json.dumps(log, indent=1), encoding="utf-8")
    log_path.write_text(json.dumps(log, indent=1), encoding="utf-8")


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", re.sub(r"[^\w₹%./-]+", " ", text)).strip()


def shingles(text: str, k: int = 6) -> set:
    words = norm(text).split()
    return {" ".join(words[i:i + k]) for i in range(max(1, len(words) - k + 1))} if words else set()


DATE_LINE = re.compile(r"(?i)(dated?|date of issue|date)\s*[:\-]?\s*([0-3]?\d[./-][01]?\d[./-]20\d\d|[0-3]?\d(?:st|nd|rd|th)?\s+\w+,?\s+20\d\d|\w+\s+[0-3]?\d,?\s+20\d\d)")


def inspect(sources: Path, target: Path, out: Path):
    spec = json.loads(sources.read_text(encoding="utf-8"))
    log = json.loads((target / "acquisition_log.json").read_text(encoding="utf-8"))
    docs, page_shingles = [], {}
    for doc in spec["documents"]:
        entry = log.get(doc["id"], {})
        item = {**doc, **{k: entry.get(k) for k in ("final_url", "status", "downloaded_at_utc", "sha256",
                                                    "size_bytes", "last_modified", "file", "error")}}
        if not entry.get("file"):
            docs.append(item)
            continue
        pdf = fitz.open(target / entry["file"])
        pages = []
        for page in pdf:
            text = page.get_text()
            pages.append({"page": page.number + 1, "chars": len(text.strip()),
                          "images": len(page.get_images()), "first_line": next((l.strip() for l in text.splitlines()
                                                                                 if l.strip()), "")[:120]})
            page_shingles[(doc["id"], page.number + 1)] = shingles(text)
        full = "\n".join(p.get_text() for p in pdf)
        meta = pdf.metadata or {}
        item.update(page_count=pdf.page_count, text_pages=sum(p["chars"] > 40 for p in pages),
                    image_only_pages=[p["page"] for p in pages if p["chars"] <= 40],
                    pdf_creation=meta.get("creationDate"), pdf_mod=meta.get("modDate"), producer=meta.get("producer"),
                    mentions_tender_id=(lambda m: m.group(0) in full if m else None)(
                        re.search(r"\d{5,}", spec["tender_id"]) or re.search(r"[\w-]+/[\w/-]+", spec["tender_id"])),
                    mentions_corrigendum=bool(re.search(r"(?i)corrigend|corringend", full)),
                    date_lines=sorted({m.group(0).strip() for m in DATE_LINE.finditer(full)})[:12], pages=pages)
        pdf.close()
        docs.append(item)
    # exact duplicates and page-level near duplicates across documents
    by_hash = {}
    for d in docs:
        if d.get("sha256"):
            by_hash.setdefault(d["sha256"], []).append(d["id"])
    exact = [ids for ids in by_hash.values() if len(ids) > 1]
    near = []
    keys = list(page_shingles)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if a[0] == b[0] or not page_shingles[a] or not page_shingles[b]:
                continue
            inter = len(page_shingles[a] & page_shingles[b])
            if not inter:
                continue
            jac = inter / len(page_shingles[a] | page_shingles[b])
            if jac >= 0.8:
                near.append({"a": f"{a[0]} p{a[1]}", "b": f"{b[0]} p{b[1]}", "jaccard": round(jac, 3)})
    containment = {}
    for d in docs:
        if not d.get("page_count"):
            continue
        for o in docs:
            if o is d or not o.get("page_count"):
                continue
            covered = [p for p in range(1, d["page_count"] + 1)
                       if any(n["a"] == f"{d['id']} p{p}" and n["b"].startswith(o["id"] + " ") or
                              n["b"] == f"{d['id']} p{p}" and n["a"].startswith(o["id"] + " ") for n in near)]
            if covered:
                containment.setdefault(d["id"], {})[o["id"]] = covered
    report = {"tender_id": spec["tender_id"], "issuer": spec["issuer"], "title": spec["title"],
              "inspected_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "documents": docs, "exact_duplicates": exact, "near_duplicate_pages": near,
              "pages_found_in_other_documents": containment}
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    for d in docs:
        print(f"{d['id']}: {d.get('status')} pages={d.get('page_count')} text_pages={d.get('text_pages')} "
              f"image_only={d.get('image_only_pages')} sha={str(d.get('sha256'))[:16]} lm={d.get('last_modified')}")
    print("exact duplicates:", exact)
    for k, v in containment.items():
        print("pages of", k, "also found in:", {o: (len(p), p[:12]) for o, p in v.items()})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["acquire", "inspect"])
    parser.add_argument("sources")
    parser.add_argument("target")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.command == "acquire":
        acquire(Path(args.sources), Path(args.target))
    else:
        inspect(Path(args.sources), Path(args.target),
                Path(args.out or Path(args.sources).with_name("provenance.json")))


if __name__ == "__main__":
    main()
