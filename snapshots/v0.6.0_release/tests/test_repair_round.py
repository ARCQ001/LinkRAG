"""Regressions for the five wrong definitive answers reproduced on NeGD 890571 (eval/real/blind_negd_890571/repro),
plus the minimal pairs that separate a bidder's own figure from a figure bidders asked for, a requirement question
from a compliance question, and a bidder proposal from the issuer's response.

The official PDFs are not in source control, so each structure is rebuilt with fictional text: an eligibility table
whose wrapped cells sit under row-spanning SN/Requirement cells, a technical-evaluation row that mixes the threshold
with scoring bands, and a pre-bid response table that states no tender ID, restates the RFE in a "Relevant Content
from RFE" column and answers with "ok", "As per RFE" and "As per Sl. No. N".
"""
import sqlite3

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.extraction import PageText, segment_pages
from backend.store import SCHEMA_VERSION, Store
from scripts.fixtures import TABLE_CSS, build_pdf_html
from tests.helpers import ask, new_pack, upload

# The response table must not share the RFE's page header: the real one shares no title, ID or date with the RFE.
NOTICE = "Fictional pre-bid response table for automated tests only."


def response_pdf(body: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=842, height=595)
    page.insert_htmlbox(fitz.Rect(40, 36, 802, 559), f"<p>{NOTICE}</p>{body}", css=TABLE_CSS)
    data = doc.tobytes(garbage=3, deflate=True, no_new_id=True)
    doc.close()
    return data

TID = "N-9/77/2026-TST"
TURNOVER_TEXT = ("The Bidder must have an Average Annual Turnover (AAT) of at least ₹ 40 crores in India in any three "
                 "(3) financial years during the last seven (7) financial years.")
EMD_TEXT = ("At the time of bid submission the agencies/bidders have to submit the Earnest Money Deposit (EMD)/Bid "
            "security of Rs 5,00,000 /- (Five Lakhs) only.")
NET_WORTH_TEXT = "The Bidder must have a positive net worth in the last three (3) financial years, as per audited " \
                 "financial statements."


def _wrapped(sn, requirement, lines, documents):
    """One eligibility row: SN, Requirement and Documents span every physical row the requirement text wraps onto."""
    span = len(lines)
    rows = f"<tr><td rowspan='{span}'>{sn}</td><td rowspan='{span}'>{requirement}</td><td>{lines[0]}</td>" \
           f"<td rowspan='{span}'>{documents}</td></tr>"
    return rows + "".join(f"<tr><td>{line}</td></tr>" for line in lines[1:])


RFE = build_pdf_html([
    f"<p>Request for Empanelment (RFE) of Call Centre Agencies for the Test Programme (fictional)</p>"
    f"<p>Tender ID: {TID}</p><p>Issued by: Test Division (fictional)</p>",
    "<p>5.1.8.1 The agency shall maintain call records for audit.</p>"
    "<p>6 PRE QUALIFICATION /ELIGIBILITY CRITERIA</p>"
    "<table><tr><th>SN</th><th>Requirement</th><th>Specific Requirements</th><th>Documents Required</th></tr>"
    + _wrapped(3, "Net Worth", ["The Bidder must have a positive net worth in the last",
                                "three (3) financial years, as per audited", "financial statements."],
               "Statutory Auditor's Certificate specifying the net worth.")
    + _wrapped(4, "Turnover", ["The Bidder must have an Average Annual Turnover",
                               "(AAT) of at least ₹ 40 crores in India in any three (3)",
                               "financial years during the last seven (7) financial years."],
               "Statutory Auditor's Certificate specifying the turnover.")
    + "</table>",
    f"<p>7.18.3 Earnest Money Deposit (EMD)/Bid security – {EMD_TEXT} Bids received without EMD/Bid Security will "
    "be rejected.</p>",
    "<p>9 TECHNICAL EVALUATION</p>"
    "<table><tr><th>SN</th><th>Description</th><th>Maximum Marks</th></tr>"
    "<tr><td>1.</td><td>Turnover: The Bidder must have an Average Annual Turnover (AAT) of at least ₹40 crores in "
    "India in any three (3) financial years. INR >100 Crore AAT: 15 Marks INR >60 Crore to INR 100 Crore: 10 Marks"
    "</td><td>15</td></tr></table>",
], landscape=False)

HEAD = ("<tr><th>Sr. No.</th><th>RFE Page No.</th><th>Relevant Section / Annexure of RFE</th>"
        "<th>Relevant Content from RFE</th><th>Vendor's Query / Comment</th><th>Division Response</th></tr>")
ROW1 = (1, 3, "7.18.3 Earnest Money Deposit (EMD)/Bid security", EMD_TEXT,
        "We understand that EMD is exempt for MSE (Micro and Small Enterprise) who are registered under MSME. "
        "Please confirm.", "ok")
REQUEST_25 = "We request you to amend the Average Annual Turnover requirement of Rs. 25 Crore for wider participation."


def response_table(row2_query=REQUEST_25, row2_response="As per RFE", extra=()):
    rows = [ROW1,
            (2, 2, "6 Pre Qualification /Eligibility Criteria", "Turnover: " + TURNOVER_TEXT, row2_query, row2_response),
            (3, 2, "6 Pre Qualification /Eligibility Criteria SN: 4 Turnover", TURNOVER_TEXT,
             "We respectfully request the Division to kindly consider relaxing the AAT requirement from ₹40 Crores "
             "to ₹25 Crores.", "As per Sl. No.2"),
            (4, 3, "7.18.3", "Earnest Money Deposit (EMD)/Bid security – " + EMD_TEXT,
             "We request exemption from submission of EMD for bidders registered under MSME, subject to a valid "
             "Udyam Registration Certificate.", "As per Sl. No. 1"),
            (5, 2, "Net Worth", NET_WORTH_TEXT,
             "We request to consider CA Certificate as well for support of Bidder's net worth", "Ok"), *extra]
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return response_pdf("<p>Corrigendum 1: Test Division (fictional)</p><table>" + HEAD + body + "</table>")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "t.sqlite3")) as c:
        yield c


def make_pack(client, corrigendum=None):
    pack_id = new_pack(client, "repair round")
    upload(client, pack_id, "rfe.pdf", RFE)
    upload(client, pack_id, "corrigendum.pdf", corrigendum or response_table())
    return pack_id


@pytest.fixture()
def pack(client):
    return make_pack(client)


def rules(client, pack_id, **match):
    return [r for r in client.get(f"/v1/packs/{pack_id}/graph").json()["rules"]
            if all(r.get(k) == v for k, v in match.items())]


def chain(answer):
    return [(s["role"], s["filename"], s["page"]) for s in answer["source_chain"]]


# ---- B01/B02/B11: wrapped table cells, rebuilt with provenance ---------------------------------------------------

def test_wrapped_cells_rebuild_one_row_with_row_column_and_page_provenance(client, pack):
    [rule] = rules(client, pack, kind="requirement", criterion="turnover", display_name="rfe.pdf", page_num=2)
    source = client.get(f"/v1/packs/{pack}/sources/{rule['chunk_id']}").json()
    assert "Average Annual Turnover (AAT) of at least ₹ 40 crores in India" in source["text"]
    prov = source["provenance"]
    assert prov["kind"] == "table_row" and prov["page"] == 2 and prov["rows"][1] - prov["rows"][0] == 2
    spec = next(c for c in prov["cells"] if c["column"] == "Specific Requirements")
    assert spec["rows"] == prov["rows"] and len(spec["col_index"]) == 1
    assert next(c for c in prov["cells"] if c["column"] == "SN")["rows"] == [prov["rows"][0]] * 2
    answer = ask(client, pack, "What minimum average annual turnover must a bidder have to qualify?")
    assert answer["status"] == "supported"
    assert answer["conclusion"]["applicable_rule"]["value_inr"] == 400000000
    base = answer["source_chain"][0]
    assert (base["role"], base["filename"], base["page"]) == ("base_rule", "rfe.pdf", 2)
    assert base["clause"] == "6" and base["provenance"]["rows"] == prov["rows"]


def test_scoring_bands_in_a_rebuilt_row_are_not_requirements(client, pack):
    values = {r["value_display"] for r in rules(client, pack, kind="requirement", criterion="turnover")}
    # Only the eligibility row: a table with a marks column scores bids, so neither 'INR >100 Crore AAT: 15 Marks'
    # nor the technical-evaluation threshold restated beside it is an eligibility requirement (v0.5).
    assert values == {"₹ 40 crores"}


def test_numbered_all_caps_heading_starts_a_new_clause():
    text = "5.1.8.1 The agency shall keep records.\n\n6 PRE QUALIFICATION /ELIGIBILITY CRITERIA\n\n" \
           "The bidder must have a turnover of Rs. 1.5 Crore."
    assert [p.clause for p in segment_pages([PageText(1, text, "ok")])] == ["5.1.8.1", "6", "6"]


# ---- B06: authority attribution and the issuer's "ok" ---------------------------------------------------------

def test_response_table_without_tender_id_is_attributed_by_its_quoted_rfe_text(client, pack):
    docs = {d["display_name"]: d for d in client.get(f"/v1/packs/{pack}/documents").json()["documents"]}
    corr = docs["corrigendum.pdf"]
    assert corr["tender_id"] == TID and corr["doc_role"] == "amendment"
    association = corr["meta"]["association"]
    assert association["status"] == "inferred" and association["tender_id"] == TID
    quoted = [e for e in association["evidence"] if e["type"] == "quotes_document"]
    assert quoted and quoted[0]["cells"] >= 2 and quoted[0]["via"] == "rfe.pdf"


def test_restated_rfe_text_never_becomes_a_rule(client, pack):
    corr = rules(client, pack, display_name="corrigendum.pdf")
    assert not [r for r in corr if r["kind"] in ("requirement", "modification")]
    assert all("Relevant Content from RFE" not in r["quote"] for r in corr)


def test_ok_accepts_the_single_proposition_the_bidder_stated(client, pack):
    answer = ask(client, pack, "We are an MSE registered under MSME. Do we have to pay the EMD?")
    assert answer["status"] == "supported" and answer["conclusion"]["outcome"] == "exempt"
    amendment = next(s for s in answer["source_chain"] if s["role"] == "amendment")
    assert amendment["filename"] == "corrigendum.pdf" and amendment["relation"] == "exempts"
    assert amendment["quote"].startswith("EMD is exempt for MSE") and amendment["quote"].endswith("Response: ok")
    assert ("repeated_ruling", "corrigendum.pdf", 1) in chain(answer)  # Sr. No. 4: "As per Sl. No. 1"
    assert ask(client, pack, "What EMD must a bidder submit?")["required_input"][0]["field"] == "bidder_category"
    large = ask(client, pack, "We are a large company, not an MSE. What EMD must we submit?")
    assert large["conclusion"]["applicable_rule"]["value_inr"] == 500000


def test_as_per_sl_no_resolves_to_the_referenced_row(client, pack):
    by_serial = {r["quote"][:40]: r for r in rules(client, pack, display_name="corrigendum.pdf")}
    links = client.get(f"/v1/packs/{pack}/graph").json()["links"]
    row4 = next(r for q, r in by_serial.items() if q.startswith("We request exemption from submission"))
    row1 = next(r for q, r in by_serial.items() if q.startswith("EMD is exempt for MSE"))
    assert row4["kind"] == "reference" and row1["kind"] == "exemption"
    assert any(l["source_rule_id"] == row4["id"] and l["target_rule_id"] == row1["id"] and l["relation"] == "references"
               and l["data"]["row_ref"] == 1 for l in links)
    row3 = next(r for q, r in by_serial.items() if q.startswith("We respectfully request the Division"))
    assert row3["kind"] == "confirmation"


# ---- B03 and the minimal pairs -----------------------------------------------------------------------------------

def test_bidder_proposal_answered_as_per_rfe_keeps_the_requirement_and_is_cited(client, pack):
    answer = ask(client, pack, "Bidders asked in the pre-bid queries to reduce the turnover requirement to ₹25 crore. "
                               "What turnover requirement applies after the responses?")
    assert answer["status"] == "supported" and answer["inputs"]["intent"] == "requirement"
    assert answer["inputs"]["bidder_value_inr"] is None
    assert answer["conclusion"]["applicable_rule"]["value_inr"] == 400000000
    confirmations = [s for s in answer["source_chain"] if s["role"] == "issuer_confirmation"]
    assert any("Rs. 25 Crore" in s["quote"] and s["quote"].endswith("As per RFE") for s in confirmations)
    assert any("through Sr. No. 2" in st["text"] for st in answer["conclusion"]["statements"])


@pytest.mark.parametrize("question, intent, bidder_value", [
    ("Our turnover is ₹25 crore. Do we meet the turnover requirement?", "compliance", 250000000),
    ("Bidders requested ₹25 crore. What turnover requirement applies?", "requirement", None),
    ("Our turnover is ₹25 crore. What turnover threshold applies?", "requirement", 250000000),
    ("Our turnover is ₹25 crore. Do we qualify on turnover?", "compliance", 250000000),
    ("Bidders asked NeGD in the pre-bid queries to reduce the turnover requirement to ₹25 crore. What turnover "
     "requirement applies after NeGD's responses?", "requirement", None),
    ("We asked NeGD to lower the threshold to ₹25 crore, and our turnover is ₹30 crore. Do we qualify?",
     "compliance", 300000000),
    ("We are an MSE registered under MSME. Do we have to pay the EMD?", "compliance", None),
])
def test_question_parse_minimal_pairs(question, intent, bidder_value):
    from collections import Counter

    from backend.tender import Lexicon, PackContext, parse_inputs
    ctx = PackContext("p", 0, {}, [], {}, Lexicon(), [], Counter())
    inp = parse_inputs(question, {}, ctx)
    assert inp.intent == intent
    assert (inp.bidder_value.inr if inp.bidder_value else None) == bidder_value


@pytest.mark.parametrize("question, intent, bidder_value, outcome", [
    ("Our turnover is ₹25 crore. Do we meet the turnover requirement?", "compliance", 250000000, "does_not_meet"),
    ("Bidders requested ₹25 crore. What turnover requirement applies?", "requirement", None, "requirement"),
    ("Our turnover is ₹25 crore. What turnover threshold applies?", "requirement", 250000000, "requirement"),
    ("Our turnover is ₹25 crore. Do we qualify on turnover?", "compliance", 250000000, "does_not_meet"),
])
def test_minimal_pairs_own_figure_versus_requested_figure_and_threshold_versus_qualify(
        client, pack, question, intent, bidder_value, outcome):
    answer = ask(client, pack, question)
    assert answer["status"] == "supported"
    assert answer["inputs"]["intent"] == intent and answer["inputs"]["bidder_value_inr"] == bidder_value
    assert answer["conclusion"]["outcome"] == outcome
    assert answer["conclusion"]["applicable_rule"]["value_inr"] == 400000000


@pytest.mark.parametrize("response, value", [
    ("As per RFE", 400000000),  # the issuer declined the bidder's proposal
    ("ok", 250000000),  # the issuer accepted it
    ("Revised: the bidder must have an Average Annual Turnover of at least ₹30 crore.", 300000000),  # its own text
])
def test_minimal_pair_bidder_proposal_versus_issuer_response(client, response, value):
    pack_id = make_pack(client, response_table(row2_response=response))
    answer = ask(client, pack_id, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "supported"
    assert answer["conclusion"]["applicable_rule"]["value_inr"] == value
    values = {r["value_display"] for r in rules(client, pack_id, display_name="corrigendum.pdf")}
    assert not values & {"₹ 40 crores", "₹40 Crores"}  # the restated base value is never re-read as a rule


@pytest.mark.parametrize("query, response", [
    ("We request you to reduce the Average Annual Turnover requirement to ₹25 crore. We also request you to accept a "
     "CA certificate as proof of turnover.", "ok"),  # two propositions: which one was accepted?
    ("Please clarify how the average annual turnover will be calculated.", "Ok"),  # nothing to accept
    (REQUEST_25, "As per Sl. No. 9"),  # no row 9
])
def test_ruling_that_cannot_be_established_shows_the_row_and_abstains(client, query, response):
    pack_id = make_pack(client, response_table(row2_query=query, row2_response=response))
    answer = ask(client, pack_id, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "insufficient_evidence" and answer["review_required"]
    roles = chain(answer)
    assert roles[0] == ("base_rule", "rfe.pdf", 2) and ("unresolved_ruling", "corrigendum.pdf", 1) in roles
    assert "Not decided" in answer["conclusion"]["text"]


def test_one_table_keeping_and_changing_the_requirement_is_a_conflict(client):
    accepted = (6, 2, "6 Pre Qualification /Eligibility Criteria", "Turnover: " + TURNOVER_TEXT,
                "We understand that the Average Annual Turnover requirement is reduced to ₹25 crore. Please confirm.",
                "ok")
    pack_id = make_pack(client, response_table(extra=[accepted]))
    answer = ask(client, pack_id, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "conflicting_evidence"
    text = answer["conclusion"]["text"]
    assert "says ₹25 crore" in text and "'As per RFE' (requirement kept)" in text and "same document" in text


# ---- B08 guard and storage ---------------------------------------------------------------------------------------

def test_document_acceptance_question_gets_no_verdict_but_requirement_question_does(client, pack):
    acceptance = ask(client, pack, "Can a CA certificate be submitted instead of a statutory auditor's certificate "
                                   "to prove net worth?")
    assert acceptance["status"] == "insufficient_evidence" and acceptance["source_chain"] == []
    required = ask(client, pack, "Is a positive net worth required?")
    assert required["status"] == "supported"
    assert required["conclusion"]["applicable_rule"]["value_display"] == "positive net worth"


def test_schema_v2_database_gains_the_provenance_column(tmp_path):
    db = tmp_path / "v2.sqlite3"
    Store(db)
    cx = sqlite3.connect(db)
    cx.execute("ALTER TABLE chunks DROP COLUMN provenance")
    cx.execute("PRAGMA user_version=2")
    cx.commit()
    cx.close()
    store = Store(db)
    with store.read() as cx:
        assert "provenance" in {r[1] for r in cx.execute("PRAGMA table_info(chunks)")}
    assert store.schema_version() == SCHEMA_VERSION >= 3
