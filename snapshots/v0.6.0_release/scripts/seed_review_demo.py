"""Load the fictional association-review demo into a running server.

    python -m scripts.seed_review_demo --url http://127.0.0.1:8000

Creates the pack "Review demo (fictional)" with two generated PDFs: an RFE that states its reference number but no
tender ID, and a date-change corrigendum that states a tender ID under a different reference number. The documents do
not establish which tender the RFE belongs to, so the turnover question asks for a review in the browser.
"""
import argparse
import sys
import time

import httpx

PACK = "Review demo (fictional)"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from tests.test_release_round import OTHER_REF, base_doc, date_corrigendum
    with httpx.Client(base_url=args.url, timeout=60) as client:
        pack = client.post("/v1/packs", json={"name": PACK}).raise_for_status().json()["id"]
        for name, data in (("rfe_test_compute.pdf", base_doc()),
                           ("date_change_corrigendum.pdf", date_corrigendum(OTHER_REF))):
            job = client.post(f"/v1/packs/{pack}/documents",
                              files={"file": (name, data, "application/pdf")}).raise_for_status().json()["job"]
            while job and job["state"] in ("queued", "processing"):
                time.sleep(0.2)
                job = client.get(f"/v1/packs/{pack}/jobs/{job['id']}").json()
            print(f"  {name}: {job['state'] if job else 'already present'}")
    print(f"Open {args.url}/ and select '{PACK}'. Ask: What minimum average annual turnover must a bidder have?")


if __name__ == "__main__":
    main()
