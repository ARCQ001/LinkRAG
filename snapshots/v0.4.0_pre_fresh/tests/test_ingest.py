"""Day-2 exit checks: dedupe, concurrency, interruption/restart, bad files and atomic publishing."""
import hashlib
import sqlite3
import threading

import pytest
from fastapi.testclient import TestClient

from backend import ingest
from backend.api import create_app
from scripts.fixtures import encrypted_pdf, partial_scan_pdf
from tests.helpers import DEMO_Q, ROOT, ask, demo_paths, load_pack, new_pack, upload, wait_job

BASE = ROOT / "fixtures" / "demo" / "T17_base_tender.pdf"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "t.sqlite3")) as c:
        yield c


def test_duplicate_concurrent_uploads_create_one_membership(client):
    pack = new_pack(client)
    data = BASE.read_bytes()
    results = []

    def send(i):
        results.append(client.post(f"/v1/packs/{pack}/documents",
                                   files={"file": (f"copy{i}.pdf", data, "application/pdf")}).json())

    threads = [threading.Thread(target=send, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    job_ids = {r["job"]["id"] for r in results if r["job"]}
    assert len(job_ids) == 1, results
    wait_job(client, pack, job_ids.pop())
    docs = client.get(f"/v1/packs/{pack}/documents").json()["documents"]
    assert len(docs) == 1 and docs[0]["extraction_state"] == "ready"


def test_bad_files_fail_cleanly_and_good_files_stay(client):
    pack = new_pack(client)
    assert client.post(f"/v1/packs/{pack}/documents", files={"file": ("e.txt", b"", "text/plain")}).status_code == 400
    assert client.post(f"/v1/packs/{pack}/documents",
                       files={"file": ("x.docx", b"abc", "application/octet-stream")}).status_code == 415
    blank = upload(client, pack, "blank.txt", b"   \n\n  ")["job"]
    assert blank["state"] == "failed" and "no readable text" in blank["error"]
    locked = upload(client, pack, "locked.pdf", encrypted_pdf())["job"]
    assert locked["state"] == "failed" and locked["error"] == "Encrypted PDF is not supported"
    fake = upload(client, pack, "fake.pdf", b"not a pdf at all")["job"]
    assert fake["state"] == "failed" and "signature" in fake["error"]
    good = upload(client, pack, "base.pdf", BASE.read_bytes())["job"]
    assert good["state"] == "ready" and good["passages"] > 0
    docs = client.get(f"/v1/packs/{pack}/documents").json()["documents"]
    assert [d["display_name"] for d in docs] == ["base.pdf"]


def test_partial_scan_lists_unreadable_pages_and_routes_to_review(client):
    pack = load_pack(client, demo_paths())
    job = upload(client, pack, "corrigendum_3_scan.pdf", partial_scan_pdf())["job"]
    assert job["state"] == "partial" and any("2" in w for w in job["warnings"])
    doc = [d for d in client.get(f"/v1/packs/{pack}/documents").json()["documents"]
           if d["display_name"] == "corrigendum_3_scan.pdf"][0]
    assert doc["unreadable_pages"] == [2]
    answer = ask(client, pack, DEMO_Q)
    assert answer["review_required"] is True
    assert any("corrigendum_3_scan.pdf" in w and "no text layer" in w for w in answer["warnings"])


def test_interrupted_job_is_retryable_after_restart(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    db = tmp_path / "t.sqlite3"
    app = create_app(db)
    store = app.state.store
    pack = store.create_pack("restart")
    data = BASE.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    app.state.ingestor.save_original(digest, ".pdf", data)
    job = store.begin_upload(pack["id"], digest, "base.pdf", len(data))["job"]
    store.claim_job(job["id"])  # simulate a crash while processing: state stays 'processing'
    restarted = create_app(db)
    with TestClient(restarted) as client:
        state = client.get(f"/v1/packs/{pack['id']}/jobs/{job['id']}").json()
        assert state["state"] == "interrupted" and "retry" in state["error"]
        assert client.get(f"/v1/packs/{pack['id']}/documents").json()["documents"] == []
        assert client.post(f"/v1/packs/{pack['id']}/jobs/{job['id']}/retry").status_code == 202
        assert wait_job(client, pack["id"], job["id"])["state"] == "ready"
        assert client.post(f"/v1/packs/{pack['id']}/jobs/{job['id']}/retry").status_code == 409


def test_failed_publish_leaves_no_partial_index(client, monkeypatch, tmp_path):
    def boom(*args, **kwargs):
        raise RuntimeError("simulated crash during rule derivation")

    monkeypatch.setattr(ingest, "relink_pack", boom)
    pack = new_pack(client)
    job = upload(client, pack, "base.pdf", BASE.read_bytes())["job"]
    assert job["state"] == "failed" and "inspect server logs" in job["error"]
    store = client.app.state.store
    with sqlite3.connect(store.path) as cx:
        assert cx.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0
        assert cx.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 0
        assert cx.execute("SELECT COUNT(*) FROM pack_documents").fetchone()[0] == 0
    monkeypatch.undo()
    assert client.post(f"/v1/packs/{pack}/jobs/{job['id']}/retry").status_code == 202
    assert wait_job(client, pack, job["id"])["state"] == "ready"
