import random
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "fixtures" / "demo"
VARIANTS = ROOT / "fixtures" / "demo_variants"
DEMO_FILES = ["T17_base_tender.pdf", "T17_amendment_1.pdf", "T17_annexure_C.pdf", "T71_other_tender.pdf"]
DEMO_Q = ("Our registered micro-enterprise has ₹3 crore turnover and is bidding for Lot B. "
          "Do we meet the turnover requirement on 2 July 2026?")


def media(name: str) -> str:
    return "application/pdf" if name.endswith(".pdf") else "text/plain"


def wait_job(client, pack_id: str, job_id: str, timeout: float = 30) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        job = client.get(f"/v1/packs/{pack_id}/jobs/{job_id}").json()
        if job["state"] not in ("queued", "processing"):
            return job
        time.sleep(0.02)
    raise AssertionError(f"job {job_id} did not finish")


def upload(client, pack_id: str, name: str, data: bytes) -> dict:
    resp = client.post(f"/v1/packs/{pack_id}/documents", files={"file": (name, data, media(name))})
    assert resp.status_code in (200, 202), resp.text
    body = resp.json()
    if body["job"] and body["job"]["state"] in ("queued", "processing"):
        body["job"] = wait_job(client, pack_id, body["job"]["id"])
    return body


def new_pack(client, name: str = "pack", **extra) -> str:
    resp = client.post("/v1/packs", json={"name": name, **extra})
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def load_pack(client, files: list[Path], name: str = "pack", seed: int = 7, rename=None) -> str:
    pack_id = new_pack(client, name)
    files = list(files)
    random.Random(seed).shuffle(files)
    for path in files:
        body = upload(client, pack_id, rename(path.name) if rename else path.name, path.read_bytes())
        assert body["duplicate"] or body["job"]["state"] in ("ready", "partial"), body
    return pack_id


def ask(client, pack_id: str, question: str, **form) -> dict:
    resp = client.post(f"/v1/packs/{pack_id}/ask", json={"question": question, **form})
    assert resp.status_code == 200, resp.text
    return resp.json()


def demo_paths(*extra: str) -> list[Path]:
    return [DEMO / n for n in DEMO_FILES] + [VARIANTS / n for n in extra]
