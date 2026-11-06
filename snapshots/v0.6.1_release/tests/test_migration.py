"""Day-1 exit checks: a starter (v0) database migrates in place, twice, without losing IDs or behavior."""
import hashlib
import shutil
import sqlite3

from fastapi.testclient import TestClient

from backend.extraction import chunk_page, extract_pages, offline_facts
from backend.store import SCHEMA_VERSION, Store
from backend.api import create_app
from tests.helpers import ROOT, ask, new_pack, upload
from tests.legacy_v0_store import Store as StarterStore


def build_v0_db(path):
    old = StarterStore(path)
    ids = {}
    for name in ("01_gateway_architecture.pdf", "02_compliance_policy.pdf", "03_incident_notes.pdf"):
        data = (ROOT / "sample_docs" / name).read_bytes()
        pages = [[(c, offline_facts(c)) for c in chunk_page(p)] for p in extract_pages(data, name)]
        ids[name] = old.insert_document(name, hashlib.sha256(data).hexdigest(), pages)[0]
    return ids


def snapshot(path):
    with sqlite3.connect(path) as cx:
        return {t: cx.execute(f"SELECT * FROM {t} ORDER BY 1").fetchall() for t in ("documents", "facts")}, \
            cx.execute("SELECT id, document_id, page_num, content FROM chunks ORDER BY id").fetchall()


def test_v0_database_migrates_twice_and_keeps_ids(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    original = tmp_path / "starter.sqlite3"
    ids = build_v0_db(original)
    copy = tmp_path / "copy.sqlite3"
    shutil.copy(original, copy)  # migrate a copy, as the brief requires
    before_tables, before_chunks = snapshot(copy)
    Store(copy)
    Store(copy)  # second run is a no-op
    assert Store(copy).schema_version() == SCHEMA_VERSION
    after_tables, after_chunks = snapshot(copy)
    assert [r[:4] for r in after_tables["documents"]] == [r[:4] for r in before_tables["documents"]]
    assert after_tables["facts"] == before_tables["facts"]
    assert after_chunks == before_chunks
    with TestClient(create_app(copy)) as client:
        docs = client.get("/v1/documents").json()["documents"]
        assert {d["id"] for d in docs} == set(ids.values())
        payload = client.post("/v1/ask", json={"question": "How does Orion Gateway relate to Blue Audit Policy?"}).json()
        rels = {(x["subject"], x["predicate"], x["object"]) for x in payload["relationships"]}
        assert ("Atlas Ledger", "governed_by", "Blue Audit Policy") in rels
        # Legacy documents have no stored original: text is served, page file asks for re-upload.
        chunk = payload["sources"][0]
        src = client.get(f"/v1/packs/default/sources/{chunk['chunk_id']}").json()
        assert src["original_available"] is False and src["text"]
        file_resp = client.get(f"/v1/packs/default/documents/{chunk['document_id']}/file")
        assert file_resp.status_code == 404 and "re-upload" in file_resp.json()["detail"]
        # A new pack cannot read default-pack sources.
        pack = new_pack(client, "isolated")
        assert client.get(f"/v1/packs/{pack}/sources/{chunk['chunk_id']}").status_code == 404
        assert ask(client, pack, "How does Orion Gateway relate to Blue Audit Policy?")["source_chain"] == []
        # Re-uploading the original restores page viewing without duplicating the document.
        name = next(n for n, i in ids.items() if i == chunk["document_id"])
        data = (ROOT / "sample_docs" / name).read_bytes()
        again = client.post("/v1/documents", files={"file": (name, data, "application/pdf")}).json()
        assert again["duplicate"] is True and again["id"] == chunk["document_id"]
        assert client.get(f"/v1/packs/default/documents/{chunk['document_id']}/file").status_code == 200
    assert snapshot(original) == (before_tables, before_chunks)  # the untouched original is still v0


def test_tender_upload_then_legacy_upload_of_same_bytes(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "t.sqlite3")) as client:
        pack = new_pack(client)
        data = (ROOT / "sample_docs" / "02_compliance_policy.pdf").read_bytes()
        upload(client, pack, "policy.pdf", data)
        legacy = client.post("/v1/documents", files={"file": ("policy.pdf", data, "application/pdf")}).json()
        assert legacy["duplicate"] is False
        assert len(client.get("/v1/documents").json()["documents"]) == 1
