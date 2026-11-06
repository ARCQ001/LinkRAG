"""Release round: honest absence answers, identity from document structure, rule interpretation, review flow.

Every document here is fictional. The C-DAC failures these guard against are described in
eval/real/fresh_cdac_asp/REPORT.md; no identifier, file name or label of that family is used.
"""
import pytest

from backend import ocr
from backend.tender import SPLIT_CPPP_ID_RE
from tests.helpers import ask
from tests.test_identity import associations, client, eligibility, pack_of, pdf, value  # noqa: F401 (fixture)

REF, OTHER_REF, TID = "TST-ORG/GPU/01/2026", "TST-ORG/GPU/02/2026", "2026_TST_555555_1"
TITLE = "Request for Empanelment (RFE) of Test Compute Providers for Provisioning of Test Capacity"


def base_doc(ref=REF, eligibility_text=None, extra_pages=()) -> bytes:
    text = eligibility_text or ("The minimum average annual audited turnover of the Bidder during the last three "
                                "years should be a minimum of Rs. 120 Crore.")
    return pdf([f"<p>{TITLE}</p><p>(RFE Ref No: {ref}, Date: 07 Oct 2026)</p>",
                "<p>7.1 Eligibility Criteria</p><p>" + text + "</p>", *extra_pages])


def date_corrigendum(ref=REF) -> bytes:
    return pdf([f"<p>Date change corrigendum</p><p>Reference Number: {ref}</p><p>Tender ID: {TID}</p>"
                "<p>Title: RFE for Empanelment of Test Compute Providers</p>"
                "<table><tr><th>Description</th><th>Existing date</th><th>Revised date</th></tr>"
                "<tr><td>Bid submission end date/time</td><td>29-10-2026 / 3.30 PM</td><td>13-11-2026 / 3.30 PM</td>"
                "</tr></table><p>All other terms and conditions remain same.</p>"])


# ---- identity: rebuilt IDs, reference labels, issue dates --------------------------------------------------------

@pytest.mark.parametrize("cell, expected", [
    ("Print: Tender ID | 2026 DIT 929273 1 _ _ _ | Withdrawal Allowed | Yes", "2026_DIT_929273_1"),
    ("Tender ID | 2026 DIT 929273 2 _ _ _", "2026_DIT_929273_2"),        # a different suffix stays different
    ("Tender Reference Number | 2026 DIT 929273 1 _ _ _", None),          # not the ID field
    ("Tender ID | 2026 DIT 929273 1 _ _", None),                          # one separator missing
    ("Tender ID | 2026 DIT 929273 1", None),                              # no evidence the parts were one ID
    ("Tender ID | 929273 2026 DIT 1 _ _ _", None),                        # parts out of CPPP order
])
def test_a_split_cppp_id_is_rebuilt_only_from_its_field_and_order(cell, expected):
    m = SPLIT_CPPP_ID_RE.search(cell)
    assert ("_".join(m.groups()) if m else None) == expected


@pytest.mark.parametrize("line, expected", [
    ("(RFE Ref No: C-XYZ/GPU/01/2026, Date: 07 Oct 2026)", "C-XYZ/GPU/01/2026"),
    ("Print: Tender Reference Number | C-XYZ/GPU/01/2026", "C-XYZ/GPU/01/2026"),
    ("Reference Number: C-XYZ/GPU/01/2026", "C-XYZ/GPU/01/2026"),
    ("1. RFE No. C-XYZ/GPU/01/2026 2. Project Name", "C-XYZ/GPU/01/2026"),
    ("RFE Ref No:______________________________", None),                 # a blank form field
    ("RFP Reference No.: ________________________", None),
    ("Reference Number: see Annexure/Schedule/Form", None),               # no digit: not a reference
])
def test_rfe_reference_labels_are_read_as_reference_numbers(line, expected):
    found = [r["value"] for r in ocr.readings(line) if r["kind"] == "file_no"]
    assert found == ([expected] if expected else [])


def test_a_shared_reference_number_associates_and_a_similar_one_does_not(client):
    pack = pack_of(client, [("rfe.pdf", base_doc()), ("corr.pdf", date_corrigendum())])
    docs = associations(client, pack)
    assert docs["rfe.pdf"]["status"] == "inferred" and docs["rfe.pdf"]["tender_id"] == TID
    assert any(e["type"] == "file_number" for e in docs["rfe.pdf"]["evidence"])
    answer = ask(client, pack, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "supported" and value(answer) == 1.2e9

    other = pack_of(client, [("rfe.pdf", base_doc()), ("corr.pdf", date_corrigendum(OTHER_REF))])
    assert associations(client, other)["rfe.pdf"]["status"] in ("unassociated", "unresolved")
    review = client.get(f"/v1/packs/{other}/associations").json()
    assert associations(client, other)["rfe.pdf"]["document_id"] in review["needs_review"]   # listed for review
    held = ask(client, other, "What minimum average annual turnover must a bidder have?")
    assert held["status"] == "needs_input" and held["required_input"][0]["field"] == "document_association"


def test_dates_inside_a_date_change_table_are_not_the_issue_date(client):
    pack = pack_of(client, [("rfe.pdf", base_doc()), ("corr.pdf", date_corrigendum())])
    docs = {d["display_name"]: d for d in client.get(f"/v1/packs/{pack}/documents").json()["documents"]}
    assert docs["corr.pdf"]["issue_date"] is None          # the letter states no date of its own
    assert docs["rfe.pdf"]["issue_date"] == "2026-10-07"


# ---- rule interpretation --------------------------------------------------------------------------------------------

def test_positive_net_worth_with_words_between_the_cue_and_the_verb(client):
    pack = pack_of(client, [("rfe.pdf", base_doc(eligibility_text=(
        "The minimum average annual turnover should be Rs. 120 Crore. The Bidder should also have Positive Net "
        "Worth as on 31-03-2026."))), ("corr.pdf", date_corrigendum())])
    answer = ask(client, pack, "Must a bidder have a positive net worth?")
    assert answer["status"] == "supported" and "positive net worth" in answer["conclusion"]["text"].lower()

    waived = pack_of(client, [("rfe.pdf", base_doc(eligibility_text=(
        "The minimum average annual turnover should be Rs. 120 Crore. Bidders need not have a positive net worth."
        ))), ("corr.pdf", date_corrigendum())])
    held = ask(client, waived, "Must a bidder have a positive net worth?")
    assert held["status"] == "insufficient_evidence" and held["absence"]["kind"] == "not_interpreted"


def test_a_bid_securing_declaration_in_lieu_of_emd_means_no_deposit(client):
    pack = pack_of(client, [("rfe.pdf", base_doc(extra_pages=[
        "<p>7.4 In lieu of the Earnest Money Deposit (EMD), the bidder must submit a Bid Securing Declaration (BSD) "
        "in the prescribed format along with the RFE response.</p>"])), ("corr.pdf", date_corrigendum())])
    answer = ask(client, pack, "What earnest money deposit must a bidder submit?")
    assert answer["status"] == "supported" and answer["conclusion"]["outcome"] == "not_required"
    assert "Bid Securing Declaration" in answer["conclusion"]["text"]


def test_a_declaration_for_one_category_keeps_the_deposit_for_everyone_else(client):
    pack = pack_of(client, [("rfe.pdf", base_doc(extra_pages=[
        "<p>7.4 The bidder is required to submit EMD of Rs. 5,00,000 (Rs. Five Lakh only). Micro and Small "
        "Enterprises (MSEs) registered with NSIC may submit a Bid Securing Declaration in lieu of EMD.</p>"])),
        ("corr.pdf", date_corrigendum())])
    mse = ask(client, pack, "We are a registered MSE. What EMD must we submit?")
    assert mse["status"] == "supported" and mse["conclusion"]["outcome"] == "exempt"
    assert "Bid Securing Declaration" in mse["conclusion"]["text"]
    other = ask(client, pack, "What EMD must a bidder submit?", bidder_category="none of these")
    assert other["status"] == "supported" and value(other) == 500000


SCORING = ("<p>8. Technical Evaluation Criteria</p><p>Average annual turnover in last three financial years minimum "
           "₹120 crore: 10 marks. 1 additional mark for every 10 Crore above 120 Cr.</p>")


def test_a_scoring_slab_never_becomes_an_eligibility_rule_even_with_the_same_amount(client):
    pack = pack_of(client, [("rfe.pdf", base_doc(extra_pages=[SCORING])), ("corr.pdf", date_corrigendum())])
    answer = ask(client, pack, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "supported" and value(answer) == 1.2e9
    assert {s["page"] for s in answer["source_chain"]} == {2}        # the eligibility page, never the scoring page
    graph = client.get(f"/v1/packs/{pack}/graph").json()
    assert not [r for r in graph["rules"] if r["kind"] == "requirement" and r.get("page_num") == 3]


def test_a_document_with_only_a_scoring_slab_is_not_reported_as_lacking_turnover(client):
    pack = pack_of(client, [("rfe.pdf", base_doc(eligibility_text="The bidder must be a registered company.",
                                                 extra_pages=[SCORING])), ("corr.pdf", date_corrigendum())])
    held = ask(client, pack, "What minimum average annual turnover must a bidder have?")
    assert held["status"] == "insufficient_evidence" and held["absence"]["kind"] == "not_interpreted"
    assert 3 in {p["page"] for p in held["absence"]["pages"]}
    assert "not a finding that the documents lack it" in held["conclusion"]["text"]


def test_related_wording_blocks_a_confirmed_absence(client):
    pack = pack_of(client, [("rfe.pdf", base_doc(extra_pages=[
        "<p>8. Technical Evaluation</p><p>6 Previous Similar Experience with Government Departments: 3 or more "
        "completed projects earn 10 marks.</p>"])), ("corr.pdf", date_corrigendum())])
    held = ask(client, pack, "What minimum value of similar works must a bidder have completed?")
    assert held["status"] == "insufficient_evidence" and held["absence"]["kind"] == "not_interpreted"
    assert any(p["page"] == 3 and p["why"] == "uses related wording" for p in held["absence"]["pages"])
    assert "not citations" in held["absence"]["pages_provenance"]


# ---- absence: blockers before "not in the documents" ----------------------------------------------------------------

def test_confirmed_absence_only_when_no_readable_passage_mentions_the_criterion(client):
    pack = pack_of(client, [("rfe.pdf", base_doc()), ("corr.pdf", date_corrigendum())])
    held = ask(client, pack, "What minimum net worth must a bidder have?")
    assert held["status"] == "insufficient_evidence" and held["absence"]["kind"] == "confirmed_absence"
    assert held["review_required"] is False and set(held["absence"]["searched_documents"]) == {"rfe.pdf", "corr.pdf"}
    coverage = held["absence"]["coverage"]
    assert coverage["passages_searched"] > 0 and "net worth" in coverage["terms"] and "lexical" in coverage["method"]
    assert "lexical check" in held["conclusion"]["text"]


def test_a_requirement_in_an_unassociated_document_is_never_reported_absent(client):
    pack = pack_of(client, [("rfe.pdf", base_doc()), ("corr.pdf", date_corrigendum(OTHER_REF))])
    for retrieval in ("linkrag", "bm25"):
        held = ask(client, pack, "Do we meet the turnover requirement?", retrieval=retrieval)
        assert held["status"] == "needs_input", retrieval
        assert held["required_input"][0]["field"] == "document_association"
        assert "does not contain" not in held["conclusion"]["text"]


# ---- review flow: confirm, reject, clear, provenance ----------------------------------------------------------------

def test_review_confirm_then_reject_rederives_rules_and_keeps_a_log(client):
    pack = pack_of(client, [("rfe.pdf", base_doc()), ("corr.pdf", date_corrigendum(OTHER_REF))])
    doc = associations(client, pack)["rfe.pdf"]
    q = "What minimum average annual turnover must a bidder have?"
    assert ask(client, pack, q)["status"] == "needs_input"

    def post(decision, kind="human"):
        resp = client.post(f"/v1/packs/{pack}/associations", json={
            "document_id": doc["document_id"], "tender_id": TID, "decision": decision, "reviewer": "test",
            "actor_kind": kind})
        assert resp.status_code == 200, resp.text
        return resp.json()

    confirmed = post("confirm")
    answer = ask(client, pack, q)
    assert answer["status"] == "supported" and value(answer) == 1.2e9
    assert answer["association_basis"]["basis"] == "human_review"
    assert answer["pack_revision"] == confirmed["change"]["pack_revision"]

    rejected = post("reject")                                   # rejecting an accepted association
    assert rejected["change"]["previous"]["decision"] == "confirm"
    again = ask(client, pack, q)                                # no candidate left: the blocker is named
    assert again["status"] == "insufficient_evidence" and again["absence"]["kind"] == "unassociated"
    assert again["pack_revision"] > answer["pack_revision"]
    rules = client.get(f"/v1/packs/{pack}/graph").json()["rules"]
    assert not [r for r in rules if r.get("tender_id") == TID and r.get("criterion") == "turnover"]

    post("confirm", kind="simulation")
    simulated = ask(client, pack, q)
    assert simulated["status"] == "supported" and simulated["association_basis"]["basis"] == "simulated_review"
    assert associations(client, pack)["rfe.pdf"]["decisions"][0]["actor_kind"] == "simulation"

    log = client.get(f"/v1/packs/{pack}/associations/log").json()["log"]
    assert [x["decision"] for x in log] == ["confirm", "reject", "confirm"]
    assert [x["actor_kind"] for x in log] == ["human", "human", "simulation"]
    assert log[0]["evidence"]["status"] in ("unassociated", "unresolved") and log[1]["previous"]["decision"] == "confirm"
