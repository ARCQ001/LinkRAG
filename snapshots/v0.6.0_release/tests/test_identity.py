"""Document identity, bounded OCR and table interpretation, tested end to end down to the final answer.

Counterexamples (all fictional): similar titles that belong to different tenders, CPPP suffixes _1/_2 linked by one
file number, a revision with no metadata at all, several amendments, scoring and rate amounts that are not
thresholds, a pre-bid table that continues on the next page without its header, and renamed files uploaded in
another order. OCR uses a fake engine that returns fixed lines (a real Windows OCR call is not needed here).
"""
import re
from pathlib import Path

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from backend import ocr
from backend.api import create_app
from backend.identity import classify_role
from scripts.fixtures import TABLE_CSS
from tests.helpers import ask, new_pack, upload

CSS = TABLE_CSS + " table {width: 100%; table-layout: fixed;}"
NOTICE = "<p>Fictional test document for automated tests only.</p>"
TITLE_UK = "Request for Empanelment (RFE) of Consulting Organisations for Implementing Initiatives under the Test Programme"
TITLE_US = "Request for Empanelment (RFE) of Consulting Organizations for Implementing Initiatives under the Test Program"
FN_A, FN_B = "N-11111/1/2026-TST", "N-22222/2/2026-TST"
T2, T1, TB = "2026_TST_123456_2", "2026_TST_123456_1", "2026_TST_777777_1"


def pdf(pages: list[str], height: int = 842) -> bytes:
    doc = fitz.open()
    for body in pages:
        page = doc.new_page(width=595, height=height)
        page.insert_htmlbox(fitz.Rect(40, 40, 555, height - 30), NOTICE + body, css=CSS)
    data = doc.tobytes(garbage=3, deflate=True, no_new_id=True)
    doc.close()
    return data


def with_scanned_cover(body_pages: list[str]) -> bytes:
    """Page 1 is an image without a text layer (its content comes from the fake OCR); the rest is text."""
    doc = fitz.open()
    scratch = fitz.open()
    sp = scratch.new_page(width=595, height=842)
    sp.insert_htmlbox(fitz.Rect(40, 40, 555, 800), "<p>scanned cover</p>")
    cover = doc.new_page(width=595, height=842)
    cover.insert_image(cover.rect, pixmap=sp.get_pixmap(dpi=60))
    for body in body_pages:
        page = doc.new_page(width=595, height=842)
        page.insert_htmlbox(fitz.Rect(40, 40, 555, 812), NOTICE + body, css=CSS)
    data = doc.tobytes(garbage=3, deflate=True, no_new_id=True)
    doc.close()
    return data


def eligibility(sn: int, text: str) -> str:
    return ("<table><tr><th>SN</th><th>Pre-qualification criteria and supporting documentary proof</th></tr>"
            f"<tr><td>{sn}</td><td>{text}</td></tr></table>")


def turnover(crores: int) -> str:
    return (f"The bidder's total turnover in India in IT consulting services should be an average of Rs. {crores} "
            "Crores over the last 3 years viz. 2022-23, 2023-24 and 2024-25.")


def rfe(title=TITLE_UK, file_no=None, dated="01.03.2026", crores=30, tender_line="") -> bytes:
    head = (f"<p>F.N. {file_no}</p>" if file_no else "") + f"<p>{title}</p><p>(Dated: {dated})</p>{tender_line}"
    return pdf([head, "<p>3.1 Pre-Qualification Criteria</p>" + eligibility(3, turnover(crores)),
                "<p>3.3 Earnest Money Deposit (EMD) i) The bidder is required to submit EMD of Rs. 1,00,000 (Rs. One "
                "Lakh only) prior to bid submission.</p>"])


def corrigendum(number: int, tender: str, file_no: str, dated: str, title=TITLE_US, cited="01 March 2026",
                body="<p>The last date of bid submission is extended to 30 April 2026.</p>") -> bytes:
    return pdf([f"<p>F.N. {file_no}</p><p>Dated: {dated}</p><p>Corrigendum / Addendum - {number}</p><p>This is in "
                f"reference to the {title} that was floated vide Tender ID {tender} dated {cited}.</p>" + body])


class FakeOCR:
    """Returns fixed lines for a page image; a crop of line i returns that line again, unless `misread` says not."""
    label = "fake OCR (tests)"

    def __init__(self, lines: list[str], misread: dict[int, str] | None = None):
        self.lines, self.misread = lines, misread or {}

    def __call__(self, png: Path) -> dict:
        crop = re.match(r"p\d+_l(\d+)_", Path(png).name)
        if crop:
            text = self.misread.get(int(crop.group(1)), self.lines[int(crop.group(1))])
            return {"width": 400, "height": 40, "lines": [{"text": text, "words": [
                {"text": text, "x": 0, "y": 0, "w": 400, "h": 40}]}]}
        return {"width": 1654, "height": 2339, "lines": [
            {"text": t, "words": [{"text": w, "x": 100 + 60 * k, "y": 100 + 60 * i, "w": 55, "h": 40}
                                  for k, w in enumerate(t.split())]} for i, t in enumerate(self.lines)]}


COVER_1 = [f"F.N. {FN_A}", "Dated: 15 March 2026", "Corrigendum / Addendum - 2",
           f"This is in reference to the {TITLE_US} that was floated vide",
           "Tender ID 2026 TST 123456 1 dated 01 March 2026."]
CHANGE_TO_10 = ["<p>Annexure-C1(B)</p><p>The change should be read as follows: Section 3.1 of the RFE document.</p>"
                + eligibility(3, turnover(10))]


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "t.sqlite3")) as c:
        yield c
    ocr.set_engine(None)


def pack_of(client, files: list[tuple[str, bytes]]) -> str:
    pack_id = new_pack(client, "identity")
    for name, data in files:
        body = upload(client, pack_id, name, data)
        assert body["duplicate"] or body["job"]["state"] in ("ready", "partial"), body
    return pack_id


def associations(client, pack_id) -> dict[str, dict]:
    return {d["display_name"]: d for d in client.get(f"/v1/packs/{pack_id}/associations").json()["documents"]}


def decide(client, pack_id, name, tender, decision="confirm"):
    doc = associations(client, pack_id)[name]
    resp = client.post(f"/v1/packs/{pack_id}/associations", json={"document_id": doc["document_id"],
                                                                  "tender_id": tender, "decision": decision,
                                                                  "reviewer": "TEST"})
    assert resp.status_code == 200, resp.text


def value(answer) -> float | None:
    return (answer["conclusion"].get("applicable_rule") or {}).get("value_inr")


# ---- association: spelling, checks that refute, suffixes, missing metadata -------------------------------------

def test_spelling_variants_find_the_candidate_and_two_checks_associate_it(client):
    pack_id = pack_of(client, [("rfe.pdf", rfe()), ("c3.pdf", corrigendum(3, T2, FN_A, "25 March 2026"))])
    a = associations(client, pack_id)["rfe.pdf"]
    assert a["status"] == "inferred" and a["tender_id"] == T2
    kinds = {e["type"]: e for e in a["evidence"]}
    assert "organisation→organization" in kinds["title_quoted"]["normalised"]
    assert kinds["cited_date"]["delta_days"] == 0  # the corrigendum cites the RFE's own date
    answer = ask(client, pack_id, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "supported" and value(answer) == 300000000


def test_similar_titles_of_distinct_tenders_are_not_crossed(client):
    title_b = TITLE_UK + " Phase II"
    pack_id = pack_of(client, [
        ("rfe_a.pdf", rfe(file_no=FN_A)), ("rfe_b.pdf", rfe(title=title_b, file_no=FN_B, dated="05.03.2026", crores=40)),
        ("corr_a.pdf", corrigendum(3, T2, FN_A, "25 March 2026")),
        ("corr_b.pdf", corrigendum(1, TB, FN_B, "26 March 2026", title=TITLE_US + " Phase II", cited="05 March 2026"))])
    a = associations(client, pack_id)
    assert (a["rfe_a.pdf"]["status"], a["rfe_a.pdf"]["tender_id"]) == ("inferred", T2)
    assert (a["rfe_b.pdf"]["status"], a["rfe_b.pdf"]["tender_id"]) == ("inferred", TB)
    assert value(ask(client, pack_id, f"What minimum average annual turnover applies under tender {T2}?")) == 300000000
    assert value(ask(client, pack_id, f"What minimum average annual turnover applies under tender {TB}?")) == 400000000


def test_suffixes_1_and_2_linked_by_a_file_number_are_held_for_review(client):
    ocr.set_engine(FakeOCR(COVER_1))
    pack_id = pack_of(client, [("rfe.pdf", rfe(file_no=FN_A)), ("c2.pdf", with_scanned_cover(CHANGE_TO_10)),
                               ("c3.pdf", corrigendum(3, T2, FN_A, "25 March 2026"))])
    review = client.get(f"/v1/packs/{pack_id}/associations").json()
    assert review["suffix_conflicts"][0]["ids"] == [T1, T2]
    a = associations(client, pack_id)
    assert a["c2.pdf"]["status"] == "conflict" and a["c2.pdf"]["tender_id"] is None
    assert a["rfe.pdf"]["tender_id"] is None
    for question in ("What minimum average annual turnover must a bidder have on 20 March 2026?",
                     "What EMD must a bidder submit?"):
        answer = ask(client, pack_id, question)
        assert answer["status"] == "needs_input" and answer["review_required"]
        assert answer["required_input"][0]["field"] == "document_association"
    # One reviewer decision settles the family; what follows from it is marked as depending on review.
    decide(client, pack_id, "c2.pdf", T2)
    a = associations(client, pack_id)
    assert a["c2.pdf"]["status"] == "confirmed" and a["rfe.pdf"]["tender_id"] == T2
    docs = {d["display_name"]: d for d in client.get(f"/v1/packs/{pack_id}/documents").json()["documents"]}
    assert docs["rfe.pdf"]["meta"]["association"]["depends_on_review"] is True
    assert docs["c2.pdf"]["doc_role"] == "amendment" and docs["c2.pdf"]["amendment_no"] == 2
    assert docs["c2.pdf"]["issue_date"] == "2026-03-15"  # read by OCR, confirmed against the image
    after = ask(client, pack_id, "What minimum average annual turnover must a bidder have on 20 March 2026?")
    assert after["status"] == "supported" and value(after) == 100000000
    before = ask(client, pack_id, "What minimum average annual turnover must a bidder have on 10 March 2026?")
    assert before["status"] == "supported" and value(before) == 300000000


def test_unconfirmed_ocr_reading_is_surfaced_and_never_used(client):
    ocr.set_engine(FakeOCR(COVER_1, misread={4: "Tender ID 2026 TST 123456 7 dated 01 March 2026."}))
    pack_id = pack_of(client, [("rfe.pdf", rfe(file_no=FN_A)), ("c2.pdf", with_scanned_cover(CHANGE_TO_10)),
                               ("c3.pdf", corrigendum(3, T2, FN_A, "25 March 2026"))])
    c2 = associations(client, pack_id)["c2.pdf"]
    assert c2["status"] == "unresolved" and c2["tender_id"] is None
    assert [r["kind"] for r in c2["unresolved_readings"]] == ["tender_id"]
    answer = ask(client, pack_id, "What minimum average annual turnover must a bidder have on 20 March 2026?")
    assert answer["required_input"][0]["field"] == "document_association"
    pages = client.get(f"/v1/packs/{pack_id}/documents/{c2['document_id']}/ocr").json()["pages"]
    assert pages[0]["engine"] == "fake OCR (tests)" and pages[0]["image_url"]
    reading = next(f for f in pages[0]["fields"] if f["kind"] == "tender_id")
    assert reading["check"]["status"] == "unresolved" and reading["check"]["crop_values"] == ["2026_TST_123456_7"]
    assert client.get(reading["check"]["crop_url"]).headers["content-type"] == "image/png"
    assert client.get(pages[0]["image_url"]).status_code == 200


def test_a_revision_with_no_metadata_is_not_silently_ignored(client):
    stray = pdf(["<p>The turnover requirement for bidders is revised to an average of Rs. 10 Crores.</p>"])
    pack_id = pack_of(client, [("rfe.pdf", rfe(tender_line=f"<p>Tender ID: {T2}</p>")), ("note.pdf", stray)])
    assert associations(client, pack_id)["note.pdf"]["status"] == "unassociated"
    answer = ask(client, pack_id, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "needs_input" and answer["required_input"][0]["field"] == "document_association"
    decide(client, pack_id, "note.pdf", T2, "reject")
    assert value(ask(client, pack_id, "What minimum average annual turnover must a bidder have?")) == 300000000


# ---- several amendments, unrelated amounts, renaming and upload order --------------------------------------------

TQ = ("<p>3.2 Technical Evaluation Criteria</p><table><tr><th>SN</th><th>Evaluation Criteria</th><th>Max. Marks</th>"
      "</tr><tr><td>1</td><td>Average annual turnover above Rs. 100 Crores: 10 marks; above Rs. 50 Crores: 5 marks"
      "</td><td>10</td></tr></table>")
RATES = pdf([f"<p>F.N. {FN_A}</p><p>Office Order</p><p>Subject: Revision of rates for empanelled agencies.</p>"
             "<p>The monthly rate for a Senior Consultant is revised to Rs. 1,50,000 per month with effect from "
             "1 April 2026.</p>"])


def amendments_pack():
    base = pdf([f"<p>F.N. {FN_A}</p><p>{TITLE_UK}</p><p>Tender ID: {T2}</p><p>(Dated: 01.03.2026)</p>",
                "<p>3.1 Pre-Qualification Criteria</p>" + eligibility(3, turnover(30)) + TQ])
    first = corrigendum(1, T2, FN_A, "10 March 2026",
                        body="<p>Corrigendum No. 1: In clause 3.1 the average turnover stands revised from Rs. 30 "
                             "Crores to Rs. 20 Crores.</p>")
    second = pdf([f"<p>F.N. {FN_A}</p><p>Dated: 20 March 2026</p><p>Corrigendum / Addendum - 2</p>"
                  "<p>Corrigendum No. 2: In clause 3.1 the average turnover stands revised to Rs. 10 Crores.</p>"])
    return [("rfe.pdf", base), ("corr1.pdf", first), ("corr2.pdf", second), ("rates.pdf", RATES)]


def outcome(client, pack_id, date_text):
    a = ask(client, pack_id, f"What minimum average annual turnover must a bidder have on {date_text}?")
    return a["status"], value(a), sorted((s["page"], s["quote"]) for s in a["source_chain"])


def test_several_amendments_apply_in_document_order_and_other_amounts_stay_out(client):
    pack_id = pack_of(client, amendments_pack())
    a = associations(client, pack_id)
    assert (a["corr2.pdf"]["status"], a["corr2.pdf"]["tender_id"]) == ("inferred", T2)  # shared file number
    assert outcome(client, pack_id, "5 March 2026")[:2] == ("supported", 300000000)
    assert outcome(client, pack_id, "15 March 2026")[:2] == ("supported", 200000000)
    assert outcome(client, pack_id, "25 March 2026")[:2] == ("supported", 100000000)
    rules = client.get(f"/v1/packs/{pack_id}/graph").json()["rules"]
    turnover_values = {r["value_display"] for r in rules if r["criterion"] == "turnover"}
    assert not turnover_values & {"Rs. 100 Crores", "Rs. 50 Crores", "Rs. 1,50,000"}


def test_renaming_and_upload_order_do_not_change_outcomes(client):
    files = amendments_pack()
    first = pack_of(client, files)
    renamed = [(f"upload_{i}.pdf", data) for i, (_, data) in enumerate(reversed(files))]
    second = pack_of(client, renamed)
    for date_text in ("5 March 2026", "15 March 2026", "25 March 2026"):
        assert outcome(client, first, date_text) == outcome(client, second, date_text)
    ocr.set_engine(FakeOCR(COVER_1))
    conflict = [("rfe.pdf", rfe(file_no=FN_A)), ("c2.pdf", with_scanned_cover(CHANGE_TO_10)),
                ("c3.pdf", corrigendum(3, T2, FN_A, "25 March 2026"))]
    p1 = pack_of(client, conflict)
    p2 = pack_of(client, [(f"x{i}.pdf", d) for i, (_, d) in enumerate(reversed(conflict))])
    q = "What minimum average annual turnover must a bidder have on 20 March 2026?"
    assert ask(client, p1, q)["required_input"][0]["field"] == ask(client, p2, q)["required_input"][0]["field"]


# ---- table interpretation and roles ----------------------------------------------------------------------------

HEAD = ("<colgroup><col style='width:8%'/><col style='width:30%'/><col style='width:32%'/><col style='width:30%'/>"
        "</colgroup><tr><th>S.N.</th><th>Reference clause of RFE</th><th>Clarification sought by prospective bidder</th>"
        "<th>Clarification by Division</th></tr>")
COLS = HEAD.split("<tr>")[0]


def test_a_pre_bid_table_continuing_without_its_header_keeps_its_columns(client):
    rows = "".join(f"<tr><td>{i}</td><td>Clause {i} text of the RFE restated here for the record.</td>"
                   f"<td>Query {i} from a bidder.</td><td>There is no change.</td></tr>" for i in range(1, 6))
    rows += ("<tr><td>6</td><td>The bidder should have completed at least three projects, each</td><td>MSME exemption "
             "for work completion may be allowed.</td><td>There is no special exemption made to</td></tr>")
    rest = ("<tr><td></td><td>of value more than Rs. 1 Crore, in the last five years.</td><td></td><td>waive off the "
            "experience criteria.</td></tr><tr><td>7</td><td>" + turnover(30) + "</td><td>Please reduce it to Rs. 20 "
            "Crores.</td><td>There is no change.</td></tr>")
    table = pdf(["<p>Response to pre-bid queries</p><table>" + HEAD + rows + "</table>",
                 "<table>" + COLS + rest + "</table>"], height=420)
    pack_id = pack_of(client, [("rfe.pdf", rfe(tender_line=f"<p>Tender ID: {T2}</p>")), ("prebid.pdf", table)])
    rules = client.get(f"/v1/packs/{pack_id}/graph").json()["rules"]
    assert not [r for r in rules if r["display_name"] == "prebid.pdf" and r["kind"] in ("requirement", "modification")]
    chunks = [s for s in client.get(f"/v1/packs/{pack_id}/graph").json()["rules"]]
    assert chunks is not None
    row = next(r for r in rules if r["display_name"] == "prebid.pdf" and r["kind"] == "confirmation")
    source = client.get(f"/v1/packs/{pack_id}/sources/{row['chunk_id']}").json()
    assert source["page"] == 2 and source["provenance"]["header_from"] == "previous page"
    answer = ask(client, pack_id, "What minimum average annual turnover must a bidder have?")
    assert answer["status"] == "supported" and value(answer) == 300000000


@pytest.mark.parametrize("lines, role", [
    (["F.N. N-1/2/2026", "Dated: 12 January 2026", "Subject: Request for Empanelment (RFE) of agencies – Extension for "
      "the date of submission of bids regarding."], "amendment"),
    (["Response regarding clarification on the pre-bid queries", "The change can be seen at Annexure-C1(A) of "
      "Corrigendum."], "amendment"),
    (["Subject: Notification of empanelment done through Request for Empanelment (RFE) of Consulting Organizations"],
     "other"),
    (["This is in reference to the Request for Empanelment (RFE) of agencies.", "Annexure 1 The contact details"],
     "annexure"),
    (["National Test Division", "Request for Empanelment (RFE) of Consulting Organisations"], "base"),
])
def test_role_comes_from_the_documents_own_heading(lines, role):
    assert classify_role(lines)[0] == role
