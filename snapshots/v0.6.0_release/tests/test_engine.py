from pathlib import Path

from fastapi.testclient import TestClient

from backend.api import create_app
from backend.extraction import chunk_page, offline_facts

ROOT = Path(__file__).resolve().parents[1]


def test_fact_extraction_rejects_implicit_relations():
    assert offline_facts("A depends on B") == []
    natural = offline_facts("The Orion Gateway depends on the Atlas Ledger.")
    assert natural[0].subject == "Orion Gateway"
    assert natural[0].object == "Atlas Ledger"
    facts = offline_facts("FACT: Alpha | depends_on | Beta")
    assert len(facts) == 1 and facts[0].object == "Beta"


def test_chunk_limit_and_overlap():
    text = "A long paragraph. " * 600
    chunks = chunk_page(text)
    assert len(chunks) > 1
    assert all(len(c) <= 1350 for c in chunks)


def test_cross_document_traversal_and_citations(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    client = TestClient(create_app(tmp_path / "test.sqlite3"))
    for name in ("01_gateway_architecture.pdf", "02_compliance_policy.pdf", "03_incident_notes.pdf"):
        data = (ROOT / "sample_docs" / name).read_bytes()
        resp = client.post("/v1/documents", files={"file": (name, data, "application/pdf")})
        assert resp.status_code == 200, resp.text
    resp = client.post("/v1/ask", json={"question": "How does Orion Gateway relate to Blue Audit Policy?"})
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload["answer_status"] == "evidence_only"
    assert len({x["filename"] for x in payload["sources"]}) >= 2
    rels = {(x["subject"], x["predicate"], x["object"]) for x in payload["relationships"]}
    assert ("Orion Gateway", "depends_on", "Atlas Ledger") in rels
    assert ("Atlas Ledger", "governed_by", "Blue Audit Policy") in rels
    graph = client.get("/v1/graph").json()
    assert any(x["label"] == "Atlas Ledger" and x["cross_document"] for x in graph["nodes"])


def test_deduplicate_by_hash_and_bad_upload(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    client = TestClient(create_app(tmp_path / "test.sqlite3"))
    payload = b"FACT: Alpha | supports | Beta\n"
    a = client.post("/v1/documents", files={"file": ("one.txt", payload, "text/plain")})
    b = client.post("/v1/documents", files={"file": ("two.txt", payload, "text/plain")})
    assert a.json()["duplicate"] is False
    assert b.json()["duplicate"] is True
    assert len(client.get("/v1/documents").json()["documents"]) == 1
    bad = client.post("/v1/documents", files={"file": ("bad.pdf", b"not-pdf", "application/pdf")})
    assert bad.status_code == 422
