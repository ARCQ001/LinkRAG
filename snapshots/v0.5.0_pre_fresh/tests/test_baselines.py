"""The boilerplate-suppressed BM25 baseline: same corpus, budget and answer logic, minus repeated page furniture."""
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.tender import boilerplate_ids
from tests.helpers import ROOT, ask, load_pack


def test_boilerplate_ids_flags_templates_and_page_furniture_only():
    template = "The bidder shall submit audited statements in support of the turnover claimed for {lot} of the tender."
    corpus = [{"chunk_id": i, "content": template.format(lot=f"Lot {i}")} for i in range(1, 5)]
    corpus += [{"chunk_id": 10, "content": "32"},
               {"chunk_id": 11, "content": "4.2 Financial capacity. The bidder shall have a minimum average annual "
                                           "turnover of ₹5 crore during the last three financial years."},
               {"chunk_id": 12, "content": "Effective 1 July 2026, registered micro-enterprises bidding for Lot B "
                                           "may meet clause 4.2 with ₹2 crore."}]
    flagged = boilerplate_ids(corpus)
    assert {1, 2, 3, 4, 10} <= flagged and not {11, 12} & flagged


def test_suppressed_retrieval_uses_same_budget_and_skips_boilerplate(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    folder = ROOT / "eval" / "dev" / "dev_w204"
    with TestClient(create_app(tmp_path / "t.sqlite3")) as client:
        pack = load_pack(client, sorted(folder.glob("*.pdf")) + sorted((folder / "distractors").glob("*.pdf")))
        question = ("We are an MSE bidding for Lot 2 with turnover of Rs 80 lakh. Do we meet the turnover criterion "
                    "on 20 April 2026?")
        plain = ask(client, pack, question, retrieval="bm25")
        suppressed = ask(client, pack, question, retrieval="bm25_suppressed")
        assert suppressed["retrieval"]["system"] == "bm25_suppressed"
        assert len(suppressed["retrieval"]["context_chunk_ids"]) <= 10
        assert suppressed["retrieval"]["suppressed_in_pool"] > 0
        chunks = {c["id"]: c for c in [client.get(f"/v1/packs/{pack}/sources/{cid}").json() | {"id": cid}
                                       for cid in suppressed["retrieval"]["context_chunk_ids"]]}
        assert not any(c["filename"] == "general_conditions.pdf" for c in chunks.values())
        assert plain["retrieval"]["system"] == "bm25"
