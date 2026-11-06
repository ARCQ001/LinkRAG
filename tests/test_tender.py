"""Tender-mode regressions through the real HTTP endpoints, default offline (deterministic) mode."""
import pytest
from fastapi.testclient import TestClient

from backend.api import create_app
from tests.helpers import DEMO_Q, ROOT, ask, demo_paths, load_pack, new_pack, upload


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "t.sqlite3")) as c:
        yield c


def pages(answer) -> set:
    return {(s["filename"], s["page"]) for s in answer["source_chain"]}


def test_demo_answer_and_variants(client):
    pack = load_pack(client, demo_paths())
    main = ask(client, pack, DEMO_Q)
    assert main["status"] == "supported" and main["mode"] == "deterministic"
    assert main["conclusion"]["outcome"] == "meets"
    assert main["conclusion"]["applicable_rule"]["value_display"] == "₹2 crore"
    assert main["tender_id"] == "T-17"
    assert {("T17_base_tender.pdf", 3), ("T17_amendment_1.pdf", 2), ("T17_annexure_C.pdf", 1)} <= pages(main)
    assert "T71_other_tender.pdf" not in {s["filename"] for s in main["source_chain"]}
    assert "not a full bid-eligibility" in main["scope_note"]
    for s in main["source_chain"]:  # verbatim quotes that resolve inside this pack
        src = client.get(s["source_url"]).json()
        assert s["quote"] in src["text"] and src["page"] == s["page"]
    assert client.get(main["source_chain"][0]["file_url"]).headers["content-type"] == "application/pdf"
    assert main["source_chain"][0]["page_url"].endswith("#page=3")

    lot_a = ask(client, pack, DEMO_Q.replace("Lot B", "Lot A"))
    assert lot_a["status"] == "supported" and lot_a["conclusion"]["outcome"] == "does_not_meet"
    assert lot_a["conclusion"]["applicable_rule"]["value_display"] == "₹5 crore"

    early = ask(client, pack, DEMO_Q.replace("2 July 2026", "30 June 2026"))
    assert early["status"] == "supported" and early["conclusion"]["applicable_rule"]["value_display"] == "₹5 crore"

    missing = ask(client, pack, DEMO_Q.replace("Our registered micro-enterprise", "Our firm"))
    assert missing["status"] == "needs_input"
    assert [r["field"] for r in missing["required_input"]] == ["bidder_category"]
    follow = ask(client, pack, DEMO_Q.replace("Our registered micro-enterprise", "Our firm"),
                 bidder_category=missing["required_input"][0]["options"][0])
    assert follow["status"] == "supported" and follow["conclusion"]["outcome"] == "meets"
    no = ask(client, pack, DEMO_Q.replace("Our registered micro-enterprise", "Our firm"),
             bidder_category="none of these")
    assert no["status"] == "supported" and no["conclusion"]["outcome"] == "does_not_meet"

    rich = ask(client, pack, DEMO_Q.replace("Our registered micro-enterprise has ₹3 crore", "Our firm has ₹6 crore"))
    assert rich["status"] == "supported" and rich["conclusion"]["outcome"] == "meets"  # category irrelevant here

    no_value = ask(client, pack, "Do we meet the turnover requirement for Lot B on 2 July 2026 as a registered "
                                 "micro-enterprise?")
    assert no_value["status"] == "needs_input" and no_value["required_input"][0]["field"] == "bidder_value"

    form = ask(client, pack, "Do we meet the turnover requirement?", lot="B", as_of="2026-07-02",
               bidder_category="Registered micro-enterprise", bidder_value="₹3 crore")
    assert form["status"] == "supported" and form["conclusion"]["outcome"] == "meets"


def test_same_clause_in_other_tender_gets_zero_links_and_no_influence(client):
    pack = load_pack(client, demo_paths())
    graph = client.get(f"/v1/packs/{pack}/graph").json()
    tender_of = {r["id"]: r["tender_id"] for r in graph["rules"]}
    accepted = [l for l in graph["links"] if l["validation_state"] == "accepted"]
    assert accepted
    assert all(tender_of[l["source_rule_id"]] == tender_of[l["target_rule_id"]] for l in accepted)
    explicit = ask(client, pack, DEMO_Q.replace("Lot B.", "Lot B of T-71."))
    assert explicit["tender_id"] == "T-71"
    assert explicit["conclusion"]["applicable_rule"]["value_display"] == "₹1 crore"
    assert {s["filename"] for s in explicit["source_chain"]} == {"T71_other_tender.pdf"}


def test_amendment_uploaded_before_base(client):
    pack = new_pack(client)
    for name in ("T17_amendment_1.pdf", "T17_annexure_C.pdf"):
        upload(client, pack, name, (ROOT / "fixtures" / "demo" / name).read_bytes())
    assert ask(client, pack, DEMO_Q)["status"] == "insufficient_evidence"
    upload(client, pack, "T17_base_tender.pdf", (ROOT / "fixtures" / "demo" / "T17_base_tender.pdf").read_bytes())
    answer = ask(client, pack, DEMO_Q)
    assert answer["status"] == "supported" and answer["conclusion"]["applicable_rule"]["value_display"] == "₹2 crore"


def test_conflicting_revisions_are_unresolved(client):
    pack = load_pack(client, demo_paths("T17_amendment_2_revision_A.pdf", "T17_amendment_2_revision_B.pdf"))
    later = ask(client, pack, DEMO_Q.replace("2 July 2026", "2 August 2026"))
    assert later["status"] == "conflicting_evidence"
    conflict = {s["filename"] for s in later["source_chain"] if s["role"] == "conflict"}
    assert conflict == {"T17_amendment_2_revision_A.pdf", "T17_amendment_2_revision_B.pdf"}
    assert ask(client, pack, DEMO_Q)["conclusion"]["applicable_rule"]["value_display"] == "₹2 crore"


def test_unrelated_later_amendment_leaves_rule(client):
    pack = load_pack(client, demo_paths("T17_unrelated_amendment_3.pdf"))
    answer = ask(client, pack, DEMO_Q.replace("2 July 2026", "5 August 2026"))
    assert answer["status"] == "supported" and answer["conclusion"]["applicable_rule"]["value_display"] == "₹2 crore"
    emd = ask(client, pack, "What earnest money deposit is payable for Lot A on 1 August 2026?")
    assert emd["status"] == "supported" and emd["conclusion"]["applicable_rule"]["value_display"] == "₹3 lakh"


def test_renamed_files_give_same_answer(client):
    pack = load_pack(client, demo_paths(), seed=99, rename=lambda n: f"upload_{abs(hash(n)) % 997}.pdf")
    answer = ask(client, pack, DEMO_Q)
    assert answer["status"] == "supported" and answer["conclusion"]["applicable_rule"]["value_display"] == "₹2 crore"


def test_pack_isolation(client):
    first = load_pack(client, demo_paths(), name="one")
    second = load_pack(client, [ROOT / "fixtures" / "demo_variants" / "competitor_pack_T17_internal_draft.pdf"],
                       name="two")
    a2 = ask(client, second, DEMO_Q)
    assert a2["conclusion"]["applicable_rule"]["value_display"] == "₹7 crore"
    a1 = ask(client, first, DEMO_Q)
    assert a1["conclusion"]["applicable_rule"]["value_display"] == "₹2 crore"
    assert all(s["filename"] != "competitor_pack_T17_internal_draft.pdf" for s in a1["source_chain"])
    foreign = a2["source_chain"][0]
    assert client.get(f"/v1/packs/{first}/sources/{foreign['chunk_id']}").status_code == 404
    assert client.get(f"/v1/packs/{first}/documents/{foreign['document_id']}/file").status_code == 404
    jobs = client.get(f"/v1/packs/{second}/jobs").json()["jobs"]
    assert client.get(f"/v1/packs/{first}/jobs/{jobs[0]['id']}").status_code == 404
    assert client.get("/v1/documents").json()["documents"] == []  # legacy default pack sees nothing
    legacy = client.post("/v1/ask", json={"question": "turnover requirement Lot B"}).json()
    assert legacy["sources"] == []


def test_same_bytes_in_two_packs_share_document(client):
    data = (ROOT / "fixtures" / "demo" / "T17_base_tender.pdf").read_bytes()
    a, b = new_pack(client, "a"), new_pack(client, "b")
    first = upload(client, a, "base.pdf", data)
    second = upload(client, b, "same_bytes_other_name.pdf", data)
    assert first["job"]["document_id"] == second["job"]["document_id"]
    names = [d["display_name"] for d in client.get(f"/v1/packs/{b}/documents").json()["documents"]]
    assert names == ["same_bytes_other_name.pdf"]
    again = upload(client, b, "third_name.pdf", data)
    assert again["duplicate"] is True and again["membership"]["display_name"] == "same_bytes_other_name.pdf"


def test_issuer_mismatch_is_review_candidate_not_rule(client, tmp_path):
    from scripts.fixtures import build_pdf
    pack = load_pack(client, demo_paths())
    rogue = build_pdf([["Amendment No. 4 to Tender Document T-17", "Issued by: Some Other Office (fictional)",
                        "Date of issue: 21 June 2026",
                        "Effective 1 July 2026, registered micro-enterprises bidding for Lot B may meet clause 4.2 "
                        "with ₹50 lakh."]])
    upload(client, pack, "rogue.pdf", rogue)
    answer = ask(client, pack, DEMO_Q)
    assert answer["conclusion"]["applicable_rule"]["value_display"] == "₹2 crore"
    assert any("issuing authority differs" in w for w in answer["warnings"])


def test_paraphrase_without_clause_id_links_by_subject_and_scope(client):
    folder = ROOT / "eval" / "dev" / "dev_rfp88"
    pack = load_pack(client, sorted(folder.glob("*.pdf")))
    answer = ask(client, pack, "Is INR 60 lakh turnover enough for a startup bidding for Lot C on 2 September 2026?")
    assert answer["status"] == "supported" and answer["conclusion"]["outcome"] == "meets"
    assert answer["conclusion"]["applicable_rule"]["value_display"] == "INR 50 lakh"
    assert "RFP88_addendum_2.pdf" in {s["filename"] for s in answer["source_chain"]}


def test_alias_introduced_inside_a_rule_is_understood(client):
    from scripts.fixtures import build_pdf
    pack = new_pack(client)
    upload(client, pack, "q9.pdf", build_pdf([["Tender Document No. Q-9", "Issued by: Test Office (fictional)",
                                               "Date of issue: 1 March 2026",
                                               "2.1 Turnover. The minimum annual turnover is ₹2 crore for Lot A."]]))
    upload(client, pack, "q9_amendment.pdf", build_pdf([["Amendment No. 1 to Tender Document Q-9",
                                                         "Issued by: Test Office (fictional)",
                                                         "Date of issue: 10 March 2026",
                                                         "Rural Artisan Enterprises (RAE) bidding for Lot A may meet "
                                                         "clause 2.1 with ₹40 lakh."]]))
    answer = ask(client, pack, "We are an RAE with ₹50 lakh turnover bidding for Lot A. Do we meet the turnover "
                               "requirement on 1 April 2026?")
    assert answer["status"] == "supported" and answer["conclusion"]["outcome"] == "meets"


def test_bm25_baseline_mode_uses_same_generator(client):
    pack = load_pack(client, demo_paths())
    answer = ask(client, pack, DEMO_Q, retrieval="bm25")
    assert answer["retrieval"]["system"] == "bm25" and len(answer["retrieval"]["context_chunk_ids"]) <= 10
    assert answer["status"] in ("supported", "insufficient_evidence", "needs_input")
    if answer["status"] == "supported":  # whatever it cites must come from its own context
        assert {s["chunk_id"] for s in answer["source_chain"]} <= set(answer["retrieval"]["context_chunk_ids"])


def test_unsupported_question_is_insufficient(client):
    pack = load_pack(client, demo_paths())
    answer = ask(client, pack, "What is the performance security percentage?")
    assert answer["status"] == "insufficient_evidence" and answer["source_chain"] == []
