"""Seed the fictional demo packs through the same HTTP upload path the browser uses. Safe to repeat.

    python -m scripts.seed_demo --url http://127.0.0.1:8000

Creates (or reuses, by name) three packs:
  Demo T-17 (fictional)              base tender, Amendment 1, Annexure C and the T-71 distractor, shuffled
  Demo T-17 conflict (fictional)     the same plus two irreconcilable Amendment No. 2 revisions
  Demo competitor pack (fictional)   a different pack holding a competing T-17 threshold (isolation check)
"""
import argparse
import random
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "fixtures" / "demo"
VARIANTS = ROOT / "fixtures" / "demo_variants"
BASE_FILES = [DEMO / n for n in ("T17_base_tender.pdf", "T17_amendment_1.pdf", "T17_annexure_C.pdf",
                                 "T71_other_tender.pdf")]
PACKS = {
    "Demo T-17 (fictional)": BASE_FILES,
    "Demo T-17 conflict (fictional)": BASE_FILES + [VARIANTS / "T17_amendment_2_revision_A.pdf",
                                                    VARIANTS / "T17_amendment_2_revision_B.pdf"],
    "Demo competitor pack (fictional)": [VARIANTS / "competitor_pack_T17_internal_draft.pdf"],
}


def ensure_pack(client: httpx.Client, name: str) -> str:
    for pack in client.get("/v1/packs").raise_for_status().json()["packs"]:
        if pack["name"] == name:
            return pack["id"]
    return client.post("/v1/packs", json={"name": name}).raise_for_status().json()["id"]


def upload(client: httpx.Client, pack_id: str, path: Path) -> str:
    resp = client.post(f"/v1/packs/{pack_id}/documents",
                       files={"file": (path.name, path.read_bytes(), "application/pdf")})
    resp.raise_for_status()
    body = resp.json()
    if body["membership"]:
        return "already present"
    job = body["job"]
    while job["state"] in ("queued", "processing"):
        time.sleep(0.2)
        job = client.get(f"/v1/packs/{pack_id}/jobs/{job['id']}").raise_for_status().json()
    return job["state"] + (f" ({job['error']})" if job.get("error") else "")


def main():
    parser = argparse.ArgumentParser(description="Seed fictional demo packs over HTTP")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    missing = [p for files in PACKS.values() for p in files if not p.exists()]
    if missing:
        raise SystemExit(f"missing fixtures {missing}; run: python -m scripts.fixtures")
    with httpx.Client(base_url=args.url.rstrip("/"), timeout=60) as client:
        client.get("/v1/health").raise_for_status()
        for name, files in PACKS.items():
            pack_id = ensure_pack(client, name)
            order = list(files)
            random.Random(args.seed).shuffle(order)
            print(f"{name} [{pack_id}]")
            for path in order:
                print(f"  {path.name}: {upload(client, pack_id, path)}")
    print(f"Open {args.url.rstrip('/')}/ and select 'Demo T-17 (fictional)'.")


if __name__ == "__main__":
    main()
