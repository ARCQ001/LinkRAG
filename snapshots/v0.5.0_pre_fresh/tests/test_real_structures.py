"""Regressions for failures reproduced on the official NeGD tender 2025_DIT_885957_1 (see eval/real/negd_885957).

The real PDFs are not in source control, so each failure is rebuilt here with fictional text that keeps the
structure that broke: an RFE that never states its CPPP tender ID, a corrigendum whose covenant table puts
"Existing" and "Revised" side by side, an exemption whose evidence continues on the next page, a deleted
non-monetary clause, a pre-bid table where bidders suggest thresholds, a fully scanned corrigendum, and a
numbered heading glued onto the previous list.
"""
import pytest
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.extraction import PageText, segment_pages
from scripts.fixtures import build_pdf_html, scanned_pdf
from tests.helpers import ask, new_pack, upload

TITLE = "Empanelment of Partner Agencies for Supply of Widget Analytics Services under the Test Programme"
TID = "2026_TST_123456_1"
COV_HEAD = "<tr><th>S. No</th><th>Particulars</th><th>Existing Covenants</th><th>Revised Covenants</th></tr>"

RFE = build_pdf_html([
    f"<p>Request for Empanelment for {TITLE}</p><p>November 2026</p><p>Issued by: Test Division (fictional)</p>",
    "<p>5.1.4 Disqualification Conditions A bid is liable to be disqualified for misrepresentation. Failure to agree "
    "to the discovered rates. 5.2 Eligibility (Pre-Qualification) Criteria The bidder must satisfy all conditions.</p>"
    "<table><tr><th>S.No.</th><th>Eligibility Parameter</th><th>Minimum Requirement / Criteria</th>"
    "<th>Evidence / Documents to be Submitted</th></tr>"
    "<tr><td>2</td><td>Financial Turnover</td><td>The bidder should have an average annual turnover of at least "
    "INR 40 Crores during the last three financial years. MSMEs and Startups may be considered for exemption at the "
    "Division's discretion.</td><td>Certificate from a Chartered Accountant.</td></tr>"
    "<tr><td>3</td><td>Positive Net worth</td><td>The Bidder shall have positive net worth for the last three "
    "financial years.</td><td>Net worth certificate signed by a Chartered Accountant.</td></tr></table>",
], landscape=False)

CORRIGENDUM = build_pdf_html([
    "<p>N/9/2026-TD</p><p>16.12.2026</p><p>Corrigendum/ Addendum</p>"
    f"<p>This is in reference to the Request for Empanelment (RFE) for {TITLE} that was floated at Central Public "
    f"Procurement Portal (CPPP) vide {TID}, dated 18.11.2026.</p>"
    "<p>The response to pre-bid queries and the corrigendum are attached.</p>",
    "<table>" + COV_HEAD +
    "<tr><td>5.</td><td>5.2 (Point no. 2) Financial Turnover</td><td>The bidder should have an average annual "
    "turnover of at least INR 40 Crores. MSMEs and Startups may be considered for exemption.</td><td>The bidder "
    "should have an average annual turnover of at least INR 20 Crores. MSMEs and Startups are exempted from this "
    "Criterion. For Startups/MSMEs availing exemption,</td></tr></table>",
    "<table>" + COV_HEAD +
    "<tr><td></td><td></td><td></td><td>bidders must submit a valid Udyam Registration Certificate.</td></tr>"
    "<tr><td>6.</td><td>5.2 (Point no. 3) Positive net worth</td><td>The Bidder shall have positive net worth for "
    "the last three financial years.</td><td>This clause is removed.</td></tr></table>",
    "<table><tr><th>S.NO.</th><th>Clause No.</th><th>Statement as per RFE</th><th>Query by Bidder</th>"
    "<th>Response of Pre-Bid Query</th></tr>"
    "<tr><td>12</td><td>5.2 #2</td><td>The bidder should have an average annual turnover of at least INR 40 "
    "Crores.</td><td>Please allow relaxation for MSMEs from INR 40 Crores to INR 4 Crores.</td><td>Please refer "
    "corrigendum.</td></tr>"
    "<tr><td>13</td><td>5.2 #2</td><td>The average turnover must be at least INR 40 Crores.</td><td>Would the "
    "Division consider revising the minimum turnover criteria to INR 90 Crores?</td><td>Please refer "
    "corrigendum.</td></tr></table>"
    "<p>Note: an employee strength certificate issued by CA is acceptable.</p>",
])


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "t.sqlite3")) as c:
        yield c


@pytest.fixture()
def pack(client):
    pack_id = new_pack(client, "real structures")
    upload(client, pack_id, "rfe.pdf", RFE)
    upload(client, pack_id, "corrigendum_2.pdf", CORRIGENDUM)
    return pack_id


def docs_by_name(client, pack_id):
    return {d["display_name"]: d for d in client.get(f"/v1/packs/{pack_id}/documents").json()["documents"]}


def test_cppp_tender_id_and_rfe_attributed_by_quoted_title(client, pack):
    docs = docs_by_name(client, pack)
    assert docs["corrigendum_2.pdf"]["tender_id"] == TID
    assert docs["rfe.pdf"]["tender_id"] == TID and docs["rfe.pdf"]["doc_role"] == "base"
    assert docs["rfe.pdf"]["meta"]["tender_id_source"]["display_name"] == "corrigendum_2.pdf"


def test_issuer_and_issue_date_come_from_the_documents_own_header(client, pack):
    corr = docs_by_name(client, pack)["corrigendum_2.pdf"]
    assert corr["issue_date"] == "2026-12-16"  # not the referenced RFE date 18.11.2026
    assert corr["issuer"] is None  # not "CA" from "certificate issued by CA" on a later page


def test_revised_column_applies_and_existing_column_is_ignored(client, pack):
    answer = ask(client, pack, "What minimum average annual turnover must a bidder that is not an MSME or startup "
                               "show on 20 December 2026?")
    assert answer["status"] == "supported"
    assert answer["conclusion"]["applicable_rule"]["value_display"] == "INR 20 Crores"
    assert {(s["filename"], s["page"]) for s in answer["source_chain"]} == {("rfe.pdf", 2), ("corrigendum_2.pdf", 2)}
    before = ask(client, pack, "What minimum average annual turnover must a bidder that is not an MSME or startup "
                               "show on 10 December 2026?")
    assert before["conclusion"]["applicable_rule"]["value_display"] == "INR 40 Crores"  # corrigendum dated 16.12


def test_exemption_with_evidence_continuing_on_next_page(client, pack):
    answer = ask(client, pack, "We are an MSME bidder. On 20 December 2026, what evidence must we submit to claim "
                               "the exemption from the turnover criterion?")
    assert answer["status"] == "supported" and answer["conclusion"]["outcome"] == "exempt"
    roles = {(s["role"], s["page"]) for s in answer["source_chain"]}
    assert ("amendment", 2) in roles and ("evidence_continuation", 3) in roles
    assert "Udyam Registration Certificate" in answer["conclusion"]["text"]


def test_deleted_non_monetary_clause_is_not_required(client, pack):
    answer = ask(client, pack, "Does a bidder need to show positive net worth on 20 December 2026?")
    assert answer["status"] == "supported" and answer["conclusion"]["outcome"] == "not_required"
    assert any(s["quote"].endswith("This clause is removed.") for s in answer["source_chain"])
    earlier = ask(client, pack, "Does a bidder need to show positive net worth on 1 December 2026?")
    assert earlier["conclusion"]["outcome"] == "requirement"
    assert earlier["conclusion"]["applicable_rule"]["value_display"] == "positive net worth"


def test_bidder_suggestions_and_restated_text_never_become_rules(client, pack):
    rules = client.get(f"/v1/packs/{pack}/graph").json()["rules"]
    values = {r["value_display"] for r in rules if r["kind"] in ("requirement", "modification")}
    assert "INR 4 Crores" not in values and "INR 90 Crores" not in values
    corr_rules = [r for r in rules if r["display_name"] == "corrigendum_2.pdf"
                  and r["kind"] in ("requirement", "modification")]
    assert [r["value_display"] for r in corr_rules] == ["INR 20 Crores"]  # only the Revised column
    answer = ask(client, pack, "Bidders asked in pre-bid queries to change the turnover threshold. What turnover "
                               "requirement applies to an MSME bidder on 20 December 2026?")
    assert answer["conclusion"]["outcome"] == "exempt"


def test_numbered_heading_glued_to_previous_list_starts_a_new_clause(client, pack):
    rfe_rules = [r for r in client.get(f"/v1/packs/{pack}/graph").json()["rules"] if r["display_name"] == "rfe.pdf"]
    assert {r["clause"] for r in rfe_rules if r["kind"] == "requirement"} == {"5.2"}
    text = "1. Failure to agree to the discovered rates. 5.2 Eligibility Criteria The bidder must pay Rs. 1.5 Crore."
    passages = segment_pages([PageText(1, text, "ok")])
    assert [p.clause for p in passages] == [None, "5.2"]
    assert passages[1].text.startswith("5.2 Eligibility") and passages[1].text.endswith("Rs. 1.5 Crore.")


def test_fully_scanned_corrigendum_is_kept_and_routes_answers_to_review(client, pack):
    job = upload(client, pack, "corrigendum_1_scan.pdf", scanned_pdf(3))["job"]
    assert job["state"] == "partial" and "No page has a text layer" in job["warnings"][0]
    doc = docs_by_name(client, pack)["corrigendum_1_scan.pdf"]
    assert doc["unreadable_pages"] == [1, 2, 3] and doc["passage_count"] == 0
    answer = ask(client, pack, "Does a bidder need to show positive net worth on 20 December 2026?")
    assert answer["review_required"] is True
    assert any("corrigendum_1_scan.pdf" in w for w in answer["warnings"])
