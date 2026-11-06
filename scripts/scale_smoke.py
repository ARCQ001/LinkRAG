"""Scale smoke test: ingest N distinct small selectable-text PDFs into one pack and time queries.

    python -m scripts.scale_smoke --pdfs 100

Runs in-process against a fresh temporary database through the normal HTTP upload path. Offline
deterministic mode only (no provider). Results: eval/results/scale_<N>.json and .md.
"""
import argparse
import ctypes
import json
import os
import platform
import random
import statistics
import sys
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.api import create_app
from scripts.fixtures import scale_corpus

ROOT = Path(__file__).resolve().parent.parent


def total_ram_gb() -> float | None:
    try:
        if os.name == "nt":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.ullTotalPhys / 2 ** 30, 1)
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, 1)
    except Exception:
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdfs", type=int, default=100)
    parser.add_argument("--queries", type=int, default=60)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    work = Path(tempfile.mkdtemp(prefix="linkrag_scale_"))
    corpus = scale_corpus(args.pdfs)
    client = TestClient(create_app(work / "scale.sqlite3"))
    pack = client.post("/v1/packs", json={"name": f"scale {args.pdfs}"}).json()["id"]
    started = time.perf_counter()
    jobs = []
    for name, data in corpus.items():
        jobs.append(client.post(f"/v1/packs/{pack}/documents",
                                files={"file": (name, data, "application/pdf")}).json()["job"]["id"])
    states = {}
    for job_id in jobs:
        while True:
            job = client.get(f"/v1/packs/{pack}/jobs/{job_id}").json()
            if job["state"] not in ("queued", "processing"):
                states[job_id] = job
                break
            time.sleep(0.02)
    ingest_seconds = time.perf_counter() - started
    docs = client.get(f"/v1/packs/{pack}/documents").json()["documents"]
    tenders = sorted({d["tender_id"] for d in docs if d.get("tender_id")})
    rng = random.Random(5)
    latencies, statuses = [], {}
    for _ in range(args.queries):
        tender = rng.choice(tenders)
        lot = rng.choice(["A", "B"])
        question = (f"Our registered micro-enterprise has ₹3 crore turnover and is bidding for Lot {lot} of {tender}. "
                    f"Do we meet the turnover requirement on 2 July 2026?")
        t0 = time.perf_counter()
        answer = client.post(f"/v1/packs/{pack}/ask", json={"question": question}).json()
        latencies.append((time.perf_counter() - t0) * 1000)
        statuses[answer["status"]] = statuses.get(answer["status"], 0) + 1
    lat = sorted(latencies)
    p95 = statistics.quantiles(lat, n=100, method="inclusive")[94]
    db = work / "scale.sqlite3"
    files_bytes = sum(f.stat().st_size for f in (work / "files").glob("*"))
    result = {
        "pdfs": args.pdfs, "ingest_ok": sum(j["state"] in ("ready", "partial") for j in states.values()),
        "ingest_failed": sum(j["state"] == "failed" for j in states.values()),
        "pages": sum(d["page_count"] for d in docs), "passages": sum(d["passage_count"] for d in docs),
        "tenders": len(tenders), "ingest_wall_seconds": round(ingest_seconds, 2),
        "index_db_mb": round(db.stat().st_size / 2 ** 20, 2), "originals_mb": round(files_bytes / 2 ** 20, 2),
        "queries": args.queries, "query_latency_ms_p50": round(statistics.median(lat), 2),
        "query_latency_ms_p95": round(p95, 2), "status_counts": statuses,
        "environment": {"python": sys.version.split()[0], "platform": platform.platform(),
                        "processor": platform.processor(), "logical_cpus": os.cpu_count(), "ram_gb": total_ram_gb(),
                        "mode": "deterministic offline; in-process TestClient; 2 ingest workers; warm process; "
                                "first query rebuilds the pack context cache"},
    }
    out = ROOT / "eval" / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"scale_{args.pdfs}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    md = [f"# Scale smoke test: {args.pdfs} PDFs", "", "| Measure | Value |", "|---|---|"]
    md += [f"| {k.replace('_', ' ')} | {v} |" for k, v in result.items() if k != "environment"]
    md += ["", "Environment: " + json.dumps(result["environment"], ensure_ascii=False)]
    (out / f"scale_{args.pdfs}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
