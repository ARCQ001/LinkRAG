"""Reproducible generator for the fictional demo pack and the evaluation suites.

    python -m scripts.fixtures            # (re)writes fixtures/ and eval/

Every page is labelled FICTIONAL. Nothing here is procurement guidance. Gold labels are written to
eval/<suite>/labels.json and are read only by the scorer in scripts/evaluate.py, never by the indexer,
the decision logic or any prompt. Labels were drafted by the coding agent and remain provisional until a
human reviewer confirms them.
"""
import argparse
import json
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:  # PyMuPDF < 1.24.3
    import fitz

ROOT = Path(__file__).resolve().parent.parent
HEADER = "FICTIONAL TEST DOCUMENT - NOT A REAL TENDER. Created for LinkRAG AI testing; not procurement guidance."


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_pdf(pages: list[list[str]], title: str = "Fictional tender test document") -> bytes:
    doc = fitz.open()
    for paragraphs in pages:
        page = doc.new_page(width=595, height=842)
        html = "".join(f"<p style='margin:0 0 10px 0'>{_esc(p)}</p>" for p in [HEADER] + paragraphs)
        page.insert_htmlbox(fitz.Rect(56, 56, 539, 800), html, css="* {font-family: sans-serif; font-size: 11px;}")
    doc.set_metadata({"title": title, "producer": "LinkRAG fixture generator", "creator": "", "author": "",
                      "creationDate": "", "modDate": ""})
    data = doc.tobytes(garbage=3, deflate=True, no_new_id=True)
    doc.close()
    return data


TABLE_CSS = ("* {font-family: sans-serif; font-size: 10px;} table {border-collapse: collapse;} "
             "td, th {border: 1px solid black; padding: 3px; vertical-align: top;}")


def build_pdf_html(pages: list[str], landscape: bool = True) -> bytes:
    """Pages given as raw HTML (tables allowed); used to reproduce real corrigendum layouts with fictional text."""
    doc = fitz.open()
    width, height = (842, 595) if landscape else (595, 842)
    for body in pages:
        page = doc.new_page(width=width, height=height)
        page.insert_htmlbox(fitz.Rect(40, 36, width - 40, height - 36),
                            f"<p>{_esc(HEADER)}</p>{body}", css=TABLE_CSS)
    data = doc.tobytes(garbage=3, deflate=True, no_new_id=True)
    doc.close()
    return data


def scanned_pdf(pages: int = 2) -> bytes:
    """Every page is an image without a text layer, like a signed corrigendum that was scanned."""
    doc = fitz.open()
    for _ in range(pages):
        page = doc.new_page(width=595, height=842)
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 120, 160), 0)
        pix.clear_with(225)
        page.insert_image(fitz.Rect(40, 40, 555, 800), pixmap=pix)
    data = doc.tobytes()
    doc.close()
    return data


def encrypted_pdf() -> bytes:
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Encrypted fictional document")
    data = doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="user-secret", owner_pw="owner-secret")
    doc.close()
    return data


def partial_scan_pdf() -> bytes:
    """Page 1 has a text layer; page 2 holds only an image (like a scanned page)."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_htmlbox(fitz.Rect(56, 56, 539, 800), f"<p>{_esc(HEADER)}</p><p>Corrigendum No. 3 to Tender Document "
                        "T-17</p><p>Date of issue: 28 July 2026</p><p>The revised text is on the next page.</p>")
    scan = doc.new_page(width=595, height=842)
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 120, 160), 0)
    pix.clear_with(210)
    scan.insert_image(fitz.Rect(56, 56, 539, 700), pixmap=pix)
    data = doc.tobytes()
    doc.close()
    return data


# ---------------------------------------------------------------------------------------------
# Demo pack (brief section 3)
# ---------------------------------------------------------------------------------------------
NORTHFIELD = "Issued by: Northfield Municipal Works Department (fictional)"
DEMO = {
    "T17_base_tender.pdf": [
        ["Tender Document No. T-17", "Supply and installation of solar street lights (fictional).", NORTHFIELD,
         "Date of issue: 2 June 2026",
         "This tender is divided into two lots. Lot A covers the eastern wards and Lot B covers the western wards."],
        ["Section 3. Instructions to bidders",
         "3.1 Bid submission. Bids shall be submitted through the portal before the bid due date stated in the "
         "notice inviting tender.",
         "3.4 Earnest money deposit. Each bidder shall furnish an earnest money deposit of ₹2 lakh for each lot it "
         "bids for."],
        ["Section 4. Qualification criteria",
         "4.1 Technical experience. The bidder shall have completed at least one similar work of value not less "
         "than ₹1 crore in the last five years.",
         "4.2 Financial capacity. The bidder shall have a minimum average annual turnover of ₹5 crore during the "
         "last three financial years. This requirement applies to Lot A and Lot B.",
         "4.3 Supporting documents. Audited balance sheets for the last three financial years shall be submitted "
         "as evidence of turnover."],
    ],
    "T17_amendment_1.pdf": [
        ["Amendment No. 1 to Tender Document T-17", NORTHFIELD, "Date of issue: 20 June 2026",
         "This amendment changes the tender document only to the extent stated on the next page. Bidders should "
         "read it together with the tender document."],
        ["Relaxation of the financial capacity criterion",
         "Effective 1 July 2026, registered micro-enterprises bidding for Lot B under T-17 may meet clause 4.2 "
         "with ₹2 crore. All other cases retain the base requirement.",
         "Bidders claiming this relaxation shall submit the evidence listed in Annexure C."],
    ],
    "T17_annexure_C.pdf": [
        ["Annexure C to Tender Document T-17: Bidder categories",
         "“Registered micro-enterprise” means an enterprise that is classified as a micro enterprise and holds a "
         "valid Udyam Registration Certificate on the bid due date.",
         "Evidence accepted for this category: a copy of the Udyam Registration Certificate together with a "
         "self-declaration of the enterprise classification signed by an authorised signatory."],
    ],
    "T71_other_tender.pdf": [
        ["Tender Document No. T-71", "Construction of a district library building (fictional).",
         "Issued by: Riverbend Public Buildings Board (fictional)", "Date of issue: 5 May 2026",
         "4.2 Financial capacity. The bidder shall have a minimum average annual turnover of ₹8 crore during the "
         "last three financial years. This requirement applies to Lot A and Lot B.",
         "Registered micro-enterprises bidding for Lot B may meet clause 4.2 with ₹1 crore."],
    ],
}
DEMO_VARIANTS = {
    "T17_amendment_2_revision_A.pdf": [
        ["Amendment No. 2 (Revision A) to Tender Document T-17", NORTHFIELD, "Date of issue: 25 July 2026",
         "With effect from 1 August 2026, registered micro-enterprises bidding for Lot B may meet clause 4.2 with "
         "₹2.5 crore. All other cases retain the base requirement."],
    ],
    "T17_amendment_2_revision_B.pdf": [
        ["Amendment No. 2 (Revision B) to Tender Document T-17", NORTHFIELD, "Date of issue: 25 July 2026",
         "With effect from 1 August 2026, registered micro-enterprises bidding for Lot B may meet clause 4.2 with "
         "₹1.5 crore. All other cases retain the base requirement."],
    ],
    "T17_unrelated_amendment_3.pdf": [
        ["Amendment No. 3 to Tender Document T-17", NORTHFIELD, "Date of issue: 30 July 2026",
         "The bid due date is extended to 14 August 2026. The earnest money deposit for each lot is revised to "
         "₹3 lakh. All other terms and conditions remain unchanged."],
    ],
    "competitor_pack_T17_internal_draft.pdf": [
        ["Tender Document No. T-17 (internal draft copy held in a different pack)", NORTHFIELD,
         "Date of issue: 1 May 2026",
         "4.2 Financial capacity. The bidder shall have a minimum average annual turnover of ₹7 crore during the "
         "last three financial years. This requirement applies to Lot A and Lot B."],
    ],
}
DEMO_QUESTION = ("Our registered micro-enterprise has ₹3 crore turnover and is bidding for Lot B. "
                 "Do we meet the turnover requirement on 2 July 2026?")
DEMO_EXPECTED = [
    {"name": "main", "question": DEMO_QUESTION, "form": {}, "status": "supported", "outcome": "meets",
     "value": "₹2 crore", "pages": [["T17_base_tender.pdf", 3], ["T17_amendment_1.pdf", 2],
                                     ["T17_annexure_C.pdf", 1]]},
    {"name": "lot_a", "question": DEMO_QUESTION.replace("Lot B", "Lot A"), "form": {}, "status": "supported",
     "outcome": "does_not_meet", "value": "₹5 crore", "pages": [["T17_base_tender.pdf", 3]]},
    {"name": "before_effective_date", "question": DEMO_QUESTION.replace("2 July 2026", "30 June 2026"), "form": {},
     "status": "supported", "outcome": "does_not_meet", "value": "₹5 crore", "pages": [["T17_base_tender.pdf", 3]]},
    {"name": "category_missing", "question": DEMO_QUESTION.replace("Our registered micro-enterprise", "Our firm"),
     "form": {}, "status": "needs_input", "required_field": "bidder_category"},
]

# ---------------------------------------------------------------------------------------------
# Evaluation suites. Development and held-out families share no tenders, issuers or thresholds.
# ---------------------------------------------------------------------------------------------
LAKEVIEW = "Issued by: Lakeview Roads Circle (fictional)"
HILLCREST = "Issued by: Hillcrest Digital Services Agency (fictional)"
DEV_PACKS = {
    "dev_w204": {
        "W204_nit.pdf": [
            ["Notice Inviting Tender No. W-204", "Periodic maintenance of district roads (fictional).", LAKEVIEW,
             "Date of issue: 10 March 2026", "The work is split into Lot 1 (north block) and Lot 2 (south block)."],
            ["Section 5. Eligibility",
             "5.1 Turnover. The average annual financial turnover of the bidder during the last three years shall "
             "be at least Rs. 1.5 crore. This applies to Lot 1 and Lot 2.",
             "5.2 Net worth. The bidder shall have a positive net worth of not less than Rs. 50 lakh."],
        ],
        "W204_corrigendum_1.pdf": [
            ["Corrigendum No. 1 to NIT No. W-204", LAKEVIEW, "Dated: 01.04.2026",
             "In NIT W-204, clause 5.1 stands modified for Lot 2: bidders registered as MSE shall be required to "
             "have average annual financial turnover of Rs. 60 lakh in place of Rs. 1.5 crore. This modification "
             "applies with effect from 15.04.2026. All other terms and conditions remain unchanged."],
        ],
        "W204_corrigendum_2.pdf": [
            ["Corrigendum No. 2 to NIT No. W-204", LAKEVIEW, "Dated: 20.04.2026",
             "The last date for submission of bids is extended to 30 April 2026. All other terms and conditions "
             "remain unchanged."],
        ],
        "W204_annexure_A.pdf": [
            ["Annexure A to NIT No. W-204: Definitions",
             "Micro and Small Enterprises (MSE) means enterprises registered as micro or small enterprises under "
             "the Udyam registration scheme.",
             "Evidence: a valid Udyam Registration Certificate shall be submitted with the bid."],
        ],
    },
    "dev_rfp88": {
        "RFP88_rfp.pdf": [
            ["Request for Proposal No. RFP-88", "Managed IT services for district offices (fictional).", HILLCREST,
             "Date of issue: 5 August 2026", "Lot C covers data centre operations and Lot D covers the help desk."],
            ["3.4 Turnover requirement. Bidders must have an average annual turnover of INR 2 crore. This applies "
             "to Lot C and Lot D.",
             "3.5 Bid security. A bid security of INR 1 lakh is payable for each lot."],
        ],
        "RFP88_addendum_1.pdf": [
            ["Addendum No. 1 to RFP No. RFP-88", HILLCREST, "Date of issue: 20 August 2026",
             "Notwithstanding clause 3.4, women-owned enterprises bidding for Lot D may demonstrate a minimum "
             "turnover of INR 75 lakh. The relaxation is effective from 1 September 2026."],
        ],
        "RFP88_addendum_2.pdf": [
            ["Addendum No. 2 to RFP No. RFP-88", HILLCREST, "Date of issue: 25 August 2026",
             "The turnover requirement for startups bidding for Lot C is relaxed to INR 50 lakh with effect from "
             "1 September 2026."],
        ],
        "RFP88_appendix_2.pdf": [
            ["Appendix 2 to RFP No. RFP-88: Definitions",
             "“Startup” means an entity recognised as a startup by DPIIT on the proposal due date.",
             "Proof: the DPIIT recognition certificate shall be submitted."],
        ],
    },
}
EASTBROOK = "Tender Inviting Authority: Eastbrook Jal Board (fictional)"
KAVERI = "Issued by: Kaveri Health Procurement Cell (fictional)"
WESTFIELD = "Issued by: Westfield Education Supplies Board (fictional)"
HELDOUT_PACKS = {
    "heldout_nit341": {
        "nit_341_main.pdf": [
            ["Notice Inviting Tender No. NIT/2026/341", "Laying of water supply pipelines in Sector 9 (fictional).",
             EASTBROOK, "Date of publication: 3 August 2026",
             "The work comprises three lots: Lot 1 (trunk mains), Lot 2 (distribution lines) and Lot 3 (house "
             "connections)."],
            ["Section 5. Qualification requirements",
             "5.1 Financial turnover. Each bidder must show an average annual turnover of not less than ₹1.5 crore "
             "over the preceding three financial years for Lots 1 to 3.",
             "5.2 Similar works. The bidder must have completed works of similar nature worth at least ₹75 lakh in "
             "the last five years."],
            ["Section 6. Bid security", "6.1 Earnest money. The earnest money deposit is ₹1.2 lakh per lot."],
        ],
        "nit_341_corrigendum_1.pdf": [
            ["Corrigendum No. 1 to Tender No. NIT/2026/341", EASTBROOK, "Date of publication: 12 August 2026",
             "In clause 5.1 of NIT/2026/341, for Lot 2 only, Eligible Startups shall be required to show an average "
             "annual turnover of Rs. 40 lakh in place of Rs. 1.5 crore. This change is applicable w.e.f. "
             "20.08.2026."],
        ],
        "nit_341_corrigendum_2.pdf": [
            ["Corrigendum No. 2 to Tender No. NIT/2026/341", EASTBROOK, "Date of publication: 25 August 2026",
             "The pre-bid meeting is rescheduled to 28 August 2026 at 11:00. The earnest money deposit remains "
             "unchanged."],
        ],
        "nit_341_annexure_II.pdf": [
            ["Annexure II to Tender No. NIT/2026/341: Definitions",
             "“Eligible Startup” means an entity recognised by DPIIT as a startup on the date of bid submission.",
             "Supporting evidence: the DPIIT recognition certificate and a self-certificate of incorporation date."],
        ],
        "nit_314_main.pdf": [
            ["Notice Inviting Tender No. NIT/2026/314", "Construction of a community hall (fictional).", EASTBROOK,
             "Date of publication: 1 July 2026",
             "5.1 Financial turnover. Each bidder must show an average annual turnover of not less than ₹4 crore "
             "over the preceding three financial years.",
             "Eligible Startups bidding for any lot may meet clause 5.1 with Rs. 90 lakh."],
        ],
    },
    "heldout_kl07": {
        "kl07_tender.pdf": [
            ["Tender ID: KL-2026-07", "Supply of diagnostic equipment to district hospitals (fictional).", KAVERI,
             "Date of issue: 1 July 2026",
             "The supply is grouped as Lot A (imaging), Lot B (laboratory) and Lot C (cold chain)."],
            ["6.3 Turnover. The minimum average annual turnover of the bidder shall be ₹3 crore for all lots.",
             "6.4 Net worth. The bidder must have a positive net worth of at least ₹1 crore on the last audited "
             "balance sheet.",
             "6.6 Bid security. A bid security of ₹50,000 is payable for each lot."],
        ],
        "kl07_addendum_1.pdf": [
            ["Addendum No. 1 to Tender ID KL-2026-07", KAVERI, "Date of issue: 15 July 2026",
             "Clause 6.3 is hereby replaced by the following: the minimum average annual turnover of the bidder "
             "shall be ₹2.5 crore for all lots. This addendum takes effect on 1 August 2026."],
        ],
        "kl07_addendum_2.pdf": [
            ["Addendum No. 2 to Tender ID KL-2026-07", KAVERI, "Date of issue: 5 August 2026",
             "The turnover requirement is relaxed to ₹75 lakh for Women-Owned Enterprises (WOE) bidding for Lot C. "
             "This relaxation applies from 10 August 2026."],
        ],
        "kl07_annexure_B.pdf": [
            ["Annexure B to Tender ID KL-2026-07: Definitions",
             "“Women-Owned Enterprise” means an enterprise in which women hold at least 51 percent of the "
             "shareholding.",
             "Proof: a shareholding certificate issued by a chartered accountant."],
        ],
    },
    "heldout_pb55": {
        "pb55_tender.pdf": [
            ["Tender No. PB-55", "Supply of school furniture (fictional).", WESTFIELD, "Date of issue: 2 September 2026",
             "Lot 1 covers primary schools and Lot 2 covers secondary schools."],
            ["2.1 Net worth. The bidder must have a net worth of at least ₹1 crore.",
             "2.2 Turnover. The average annual turnover of the bidder must be at least ₹4 crore for Lot 1 and "
             "Lot 2.",
             "Micro and Small Enterprises (MSE) are described in Annexure 1."],
        ],
        "pb55_corrigendum_1_revision_A.pdf": [
            ["Corrigendum No. 1 (Revision A) to Tender No. PB-55", WESTFIELD, "Date of issue: 15 September 2026",
             "With effect from 20 September 2026, MSE bidders for Lot 2 may meet clause 2.2 with ₹1.2 crore. All "
             "other cases remain unchanged."],
        ],
        "pb55_corrigendum_1_revision_B.pdf": [
            ["Corrigendum No. 1 (Revision B) to Tender No. PB-55", WESTFIELD, "Date of issue: 15 September 2026",
             "With effect from 20 September 2026, MSE bidders for Lot 2 may meet clause 2.2 with ₹2 crore. All "
             "other cases remain unchanged."],
        ],
        "pb55_corrigendum_2.pdf": [
            ["Corrigendum No. 2 to Tender No. PB-55", WESTFIELD, "Date of issue: 1 October 2026",
             "With effect from 5 October 2026, MSE bidders for Lot 2 may meet clause 2.2 with ₹1.5 crore. This "
             "corrigendum supersedes Corrigendum No. 1."],
        ],
        "pb55_annexure_1.pdf": [
            ["Annexure 1 to Tender No. PB-55",
             "“MSE” means a micro or small enterprise holding a valid Udyam registration on the bid due date.",
             "Evidence required: the Udyam registration certificate."],
        ],
    },
}


def q(qid, pack, category, question, status, *, outcome=None, value=None, tender=None, evidence=(), form=None,
      field=None, conflict=()):
    """Question entry (public part) and its gold label (scorer-only part)."""
    public = {"id": qid, "pack": pack, "question": question, "form": form or {}}
    gold = {"id": qid, "category": category, "status": status, "outcome": outcome, "value_inr": value,
            "tender_id": tender, "required_field": field,
            "evidence": [{"file": f, "page": p, "quote": text} for f, p, text in evidence],
            "conflict_evidence": [{"file": f, "page": p, "quote": text} for f, p, text in conflict]}
    return public, gold


CR, LK = 1e7, 1e5
W_BASE = ("W204_nit.pdf", 2, "at least Rs. 1.5 crore")
W_C1 = ("W204_corrigendum_1.pdf", 1, "Rs. 60 lakh in place of Rs. 1.5 crore")
W_DEF = ("W204_annexure_A.pdf", 1, "Micro and Small Enterprises (MSE) means")
R_BASE = ("RFP88_rfp.pdf", 2, "average annual turnover of INR 2 crore")
R_A1 = ("RFP88_addendum_1.pdf", 1, "minimum turnover of INR 75 lakh")
R_A2 = ("RFP88_addendum_2.pdf", 1, "relaxed to INR 50 lakh")
DEV_QUESTIONS = [
    q("D01", "dev_w204", "direct", "What is the minimum annual turnover for Lot 1 in W-204?", "supported",
      outcome="requirement", value=1.5 * CR, tender="W-204", evidence=[W_BASE]),
    q("D02", "dev_w204", "amendment", "We are an MSE bidding for Lot 2 with turnover of Rs 80 lakh. Do we meet the "
      "turnover criterion on 20 April 2026?", "supported", outcome="meets", value=60 * LK, tender="W-204",
      evidence=[W_BASE, W_C1, W_DEF]),
    q("D03", "dev_w204", "time_scope", "We are an MSE bidding for Lot 2 with turnover of Rs 80 lakh. Do we meet the "
      "turnover criterion on 10 April 2026?", "supported", outcome="does_not_meet", value=1.5 * CR, tender="W-204",
      evidence=[W_BASE]),
    q("D04", "dev_w204", "time_scope", "We are an MSE bidding for Lot 1 with turnover of Rs 80 lakh. Do we meet the "
      "turnover criterion on 20 April 2026?", "supported", outcome="does_not_meet", value=1.5 * CR, tender="W-204",
      evidence=[W_BASE]),
    q("D05", "dev_w204", "missing", "Our firm has Rs 80 lakh turnover and bids for Lot 2. Do we meet the turnover "
      "requirement on 20 April 2026?", "needs_input", field="bidder_category"),
    q("D06", "dev_w204", "direct", "What net worth is required under W-204?", "supported", outcome="requirement",
      value=50 * LK, tender="W-204", evidence=[("W204_nit.pdf", 2, "not less than Rs. 50 lakh")]),
    q("D07", "dev_rfp88", "amendment", "Does a women-owned enterprise with turnover of INR 1 crore meet the turnover "
      "requirement for Lot D on 5 September 2026?", "supported", outcome="meets", value=75 * LK, tender="RFP-88",
      evidence=[R_BASE, R_A1]),
    q("D08", "dev_rfp88", "amendment", "Is INR 60 lakh turnover enough for a startup bidding for Lot C on "
      "2 September 2026?", "supported", outcome="meets", value=50 * LK, tender="RFP-88", evidence=[R_BASE, R_A2]),
    q("D09", "dev_rfp88", "direct", "What bid security is payable for Lot C?", "supported", outcome="requirement",
      value=1 * LK, tender="RFP-88", evidence=[("RFP88_rfp.pdf", 2, "bid security of INR 1 lakh")]),
    q("D10", "dev_rfp88", "time_scope", "What turnover is required for a startup bidding for Lot C on "
      "25 August 2026?", "supported", outcome="requirement", value=2 * CR, tender="RFP-88", evidence=[R_BASE]),
]

H1_BASE = ("nit_341_main.pdf", 2, "not less than ₹1.5 crore")
H1_C1 = ("nit_341_corrigendum_1.pdf", 1, "Rs. 40 lakh in place of Rs. 1.5 crore")
H1_DEF = ("nit_341_annexure_II.pdf", 1, "“Eligible Startup” means")
H2_BASE = ("kl07_tender.pdf", 2, "shall be ₹3 crore for all lots")
H2_A1 = ("kl07_addendum_1.pdf", 1, "shall be ₹2.5 crore for all lots")
H2_A2 = ("kl07_addendum_2.pdf", 1, "relaxed to ₹75 lakh")
H3_BASE = ("pb55_tender.pdf", 2, "at least ₹4 crore for Lot 1 and Lot 2")
H3_RA = ("pb55_corrigendum_1_revision_A.pdf", 1, "with ₹1.2 crore")
H3_RB = ("pb55_corrigendum_1_revision_B.pdf", 1, "with ₹2 crore")
H3_C2 = ("pb55_corrigendum_2.pdf", 1, "with ₹1.5 crore")
H3_DEF = ("pb55_annexure_1.pdf", 1, "“MSE” means")
HELDOUT_QUESTIONS = [
    # heldout_nit341
    q("H01", "heldout_nit341", "direct", "What average annual turnover must a bidder show for Lot 3 of "
      "NIT/2026/341?", "supported", outcome="requirement", value=1.5 * CR, tender="NIT/2026/341", evidence=[H1_BASE]),
    q("H02", "heldout_nit341", "direct", "What value of similar works must the bidder have completed?", "supported",
      outcome="requirement", value=75 * LK, tender="NIT/2026/341",
      evidence=[("nit_341_main.pdf", 2, "worth at least ₹75 lakh")]),
    q("H03", "heldout_nit341", "direct", "How much earnest money is payable per lot?", "supported",
      outcome="requirement", value=1.2 * LK, tender="NIT/2026/341",
      evidence=[("nit_341_main.pdf", 3, "deposit is ₹1.2 lakh per lot")]),
    q("H04", "heldout_nit341", "amendment", "We are an Eligible Startup bidding for Lot 2 with turnover of Rs 55 lakh. "
      "Do we meet the turnover requirement on 25 August 2026?", "supported", outcome="meets", value=40 * LK,
      tender="NIT/2026/341", evidence=[H1_BASE, H1_C1, H1_DEF]),
    q("H05", "heldout_nit341", "amendment", "What turnover is required for an Eligible Startup bidding for Lot 2 on "
      "1 September 2026?", "supported", outcome="requirement", value=40 * LK, tender="NIT/2026/341",
      evidence=[H1_BASE, H1_C1]),
    q("H06", "heldout_nit341", "time_scope", "Our Eligible Startup bids for Lot 2 with turnover of Rs 55 lakh. Do we "
      "meet the turnover requirement on 15 August 2026?", "supported", outcome="does_not_meet", value=1.5 * CR,
      tender="NIT/2026/341", evidence=[H1_BASE]),
    q("H07", "heldout_nit341", "time_scope", "Our Eligible Startup bids for Lot 1 with turnover of Rs 55 lakh. Do we "
      "meet the turnover requirement on 25 August 2026?", "supported", outcome="does_not_meet", value=1.5 * CR,
      tender="NIT/2026/341", evidence=[H1_BASE]),
    q("H08", "heldout_nit341", "definition", "Which turnover applies on 22 August 2026 to an Eligible Startup bidding "
      "for Lot 2, and how is that category defined?", "supported", outcome="requirement", value=40 * LK,
      tender="NIT/2026/341", evidence=[H1_BASE, H1_C1, H1_DEF]),
    q("H09", "heldout_nit341", "missing", "Our firm has turnover of Rs 55 lakh and is bidding for Lot 2. Do we meet "
      "the turnover requirement on 25 August 2026?", "needs_input", field="bidder_category"),
    q("H10", "heldout_nit341", "missing", "What is the minimum annual turnover for Lot 4 of NIT/2026/341?",
      "insufficient_evidence"),
    # heldout_kl07
    q("H11", "heldout_kl07", "direct", "What net worth must the bidder have under KL-2026-07?", "supported",
      outcome="requirement", value=1 * CR, tender="KL-2026-07",
      evidence=[("kl07_tender.pdf", 2, "net worth of at least ₹1 crore")]),
    q("H12", "heldout_kl07", "direct", "What bid security is payable for Lot B?", "supported", outcome="requirement",
      value=50000, tender="KL-2026-07", evidence=[("kl07_tender.pdf", 2, "bid security of ₹50,000")]),
    q("H13", "heldout_kl07", "amendment", "What is the minimum average annual turnover for Lot A on 5 August 2026?",
      "supported", outcome="requirement", value=2.5 * CR, tender="KL-2026-07", evidence=[H2_BASE, H2_A1]),
    q("H14", "heldout_kl07", "time_scope", "What is the minimum average annual turnover for Lot A on 20 July 2026?",
      "supported", outcome="requirement", value=3 * CR, tender="KL-2026-07", evidence=[H2_BASE]),
    q("H15", "heldout_kl07", "amendment", "We are a WOE bidding for Lot C with turnover of ₹90 lakh. Do we meet the "
      "turnover criterion on 12 August 2026?", "supported", outcome="meets", value=75 * LK, tender="KL-2026-07",
      evidence=[H2_BASE, H2_A2]),
    q("H16", "heldout_kl07", "definition", "Does a women-owned enterprise with ₹80 lakh turnover meet the turnover "
      "requirement for Lot C on 15 August 2026?", "supported", outcome="meets", value=75 * LK, tender="KL-2026-07",
      evidence=[H2_BASE, H2_A2, ("kl07_annexure_B.pdf", 1, "“Women-Owned Enterprise” means")]),
    q("H17", "heldout_kl07", "amendment", "We are a WOE bidding for Lot B with turnover of ₹90 lakh. Do we meet the "
      "turnover criterion on 12 August 2026?", "supported", outcome="does_not_meet", value=2.5 * CR,
      tender="KL-2026-07", evidence=[H2_BASE, H2_A1]),
    q("H18", "heldout_kl07", "missing", "We are a WOE bidding for Lot C with turnover of ₹90 lakh. Do we meet the "
      "turnover criterion?", "needs_input", field="as_of"),
    q("H19", "heldout_kl07", "definition", "What turnover must a WOE bidding for Lot C meet on 20 August 2026?",
      "supported", outcome="requirement", value=75 * LK, tender="KL-2026-07", evidence=[H2_BASE, H2_A2]),
    q("H20", "heldout_kl07", "amendment", "What turnover is required for Lot C on 12 August 2026 for a bidder that is "
      "not a women-owned enterprise?", "supported", outcome="requirement", value=2.5 * CR, tender="KL-2026-07",
      evidence=[H2_BASE, H2_A1]),
    # heldout_pb55
    q("H21", "heldout_pb55", "direct", "What net worth is required under PB-55?", "supported", outcome="requirement",
      value=1 * CR, tender="PB-55", evidence=[("pb55_tender.pdf", 2, "net worth of at least ₹1 crore")]),
    q("H22", "heldout_pb55", "amendment", "What turnover is required for Lot 2 on 1 October 2026 for a bidder that "
      "is not an MSE?", "supported", outcome="requirement", value=4 * CR, tender="PB-55", evidence=[H3_BASE]),
    q("H23", "heldout_pb55", "conflict", "We are an MSE bidding for Lot 2 with turnover of ₹1.8 crore. Do we meet "
      "the turnover requirement on 25 September 2026?", "conflicting_evidence", tender="PB-55",
      conflict=[H3_RA, H3_RB]),
    q("H24", "heldout_pb55", "conflict", "What turnover is required for an MSE bidding for Lot 2 on "
      "30 September 2026?", "conflicting_evidence", tender="PB-55", conflict=[H3_RA, H3_RB]),
    q("H25", "heldout_pb55", "amendment", "What turnover is required for an MSE bidding for Lot 2 on "
      "6 October 2026?", "supported", outcome="requirement", value=1.5 * CR, tender="PB-55",
      evidence=[H3_BASE, H3_C2]),
    q("H26", "heldout_pb55", "conflict", "We are an MSE bidding for Lot 2 with turnover of ₹2.5 crore. Do we meet the "
      "turnover requirement on 28 September 2026?", "conflicting_evidence", tender="PB-55", conflict=[H3_RA, H3_RB]),
    q("H27", "heldout_pb55", "time_scope", "We are an MSE bidding for Lot 2 with turnover of ₹1.8 crore. Do we meet "
      "the turnover requirement on 18 September 2026?", "supported", outcome="does_not_meet", value=4 * CR,
      tender="PB-55", evidence=[H3_BASE]),
    q("H28", "heldout_pb55", "definition", "Our MSE bids for Lot 2 with turnover of ₹1.6 crore. On 10 October 2026, "
      "do we meet the turnover requirement?", "supported", outcome="meets", value=1.5 * CR, tender="PB-55",
      evidence=[H3_BASE, H3_C2, H3_DEF]),
    q("H29", "heldout_pb55", "missing", "What is the performance security percentage under PB-55?",
      "insufficient_evidence"),
    q("H30", "heldout_pb55", "conflict", "Our MSE bids for Lot 2 with ₹1 crore turnover. Do we meet the turnover "
      "requirement on 1 October 2026?", "conflicting_evidence", tender="PB-55", conflict=[H3_RA, H3_RB]),
]


BOILERPLATE = [
    "The bidder shall submit audited financial statements in support of the turnover claimed for {lot}. The format "
    "of the turnover certificate is given in the forms section of tender {tid}.",
    "{cat} bidders who wish to claim any relaxation must upload the supporting registration certificate with the "
    "technical bid for {lot}.",
    "Bids for {lot} will be evaluated separately. A bidder may bid for one or more lots under tender {tid}.",
    "The tender inviting authority may issue corrigenda or amendments before the bid due date. Bidders should check "
    "the portal regularly for any change in the turnover or other qualification criteria.",
    "The average annual turnover shall be computed from the audited accounts of the last three financial years. "
    "Turnover of associate companies is not counted for {lot}.",
    "The lead bidder must itself meet the qualification criteria, including turnover, on the date of bid "
    "submission for {lot}.",
    "Clarifications on the turnover requirement, the lot structure or the eligibility of {cat} bidders may be "
    "sought during the pre-bid meeting.",
    "The earnest money deposit must be paid online. Any exemption claimed by {cat} bidders is subject to "
    "verification of the registration certificate.",
]
DISTRACTOR_CONTEXT = {  # same-tender boilerplate: many query terms, no rules, no amounts
    "dev_w204": ("W-204", ["Lot 1", "Lot 2"], ["MSE"]),
    "dev_rfp88": ("RFP-88", ["Lot C", "Lot D"], ["Startup", "Women-owned enterprise"]),
    "heldout_nit341": ("NIT/2026/341", ["Lot 1", "Lot 2", "Lot 3"], ["Eligible Startup"]),
    "heldout_kl07": ("KL-2026-07", ["Lot A", "Lot B", "Lot C"], ["WOE", "Women-Owned Enterprise"]),
    "heldout_pb55": ("PB-55", ["Lot 1", "Lot 2"], ["MSE"]),
}


def boilerplate_pdf(tender: str, lots: list[str], cats: list[str], pages: int = 6) -> bytes:
    body = []
    for page in range(pages):
        paragraphs = [f"General Conditions of Contract for tender {tender} (page {page + 1} of {pages})"]
        for i, template in enumerate(BOILERPLATE):
            paragraphs.append(f"GCC {page + 1}.{i + 1} " + template.format(
                tid=tender, lot=lots[(page + i) % len(lots)], cat=cats[(page + i) % len(cats)]))
        body.append(paragraphs)
    return build_pdf(body, title=f"General conditions {tender}")


def write_pdfs(folder: Path, docs: dict[str, list[list[str]]]):
    folder.mkdir(parents=True, exist_ok=True)
    for name, pages in docs.items():
        (folder / name).write_bytes(build_pdf(pages))


def write_suite(name: str, packs: dict, questions: list):
    base = ROOT / "eval" / name
    for pack, docs in packs.items():
        write_pdfs(base / pack, docs)
        tender, lots, cats = DISTRACTOR_CONTEXT[pack]
        (base / pack / "distractors").mkdir(parents=True, exist_ok=True)
        (base / pack / "distractors" / "general_conditions.pdf").write_bytes(boilerplate_pdf(tender, lots, cats))
    (base / "questions.json").write_text(json.dumps([p for p, _ in questions], indent=1, ensure_ascii=False),
                                         encoding="utf-8")
    (base / "labels.json").write_text(json.dumps({
        "note": "Scorer-only gold labels. Drafted by the coding agent; provisional until human review.",
        "labels": [g for _, g in questions]}, indent=1, ensure_ascii=False), encoding="utf-8")


def scale_corpus(count: int) -> dict[str, bytes]:
    """Distinct small selectable-text PDFs: base tenders, amendments and distractors across many tenders."""
    out = {}
    for i in range(count):
        tender = f"SC-{1000 + i // 4}"
        kind = i % 4
        value = 2 + (i % 7)
        if kind == 0:
            pages = [[f"Tender Document No. {tender}", f"Scale test works package {i} (fictional).",
                      f"Issued by: Scale Test Authority {i // 4} (fictional)", "Date of issue: 1 June 2026"],
                     [f"4.2 Financial capacity. The bidder shall have a minimum average annual turnover of ₹{value} "
                      "crore. This requirement applies to Lot A and Lot B.",
                      f"3.4 Earnest money deposit. An earnest money deposit of ₹{value} lakh is payable."]]
        elif kind == 1:
            pages = [[f"Amendment No. 1 to Tender Document {tender}",
                      f"Issued by: Scale Test Authority {i // 4} (fictional)", "Date of issue: 20 June 2026",
                      f"Effective 1 July 2026, registered micro-enterprises bidding for Lot B under {tender} may meet "
                      f"clause 4.2 with ₹{max(1, value - 2)} crore. All other cases retain the base requirement."]]
        elif kind == 2:
            pages = [[f"Annexure C to Tender Document {tender}",
                      "“Registered micro-enterprise” means an enterprise holding a valid Udyam Registration "
                      "Certificate.", "Evidence accepted: the Udyam Registration Certificate."]]
        else:
            pages = [[f"Notice regarding Tender Document {tender}",
                      f"The pre-bid meeting for package {i} will be held on 15 June 2026. Bidders may send queries "
                      "by email before the meeting. Clause 4.2 is unchanged."]]
        out[f"scale_{i:03d}.pdf"] = build_pdf(pages, title=f"Scale test {i}")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args()
    write_pdfs(ROOT / "fixtures" / "demo", DEMO)
    write_pdfs(ROOT / "fixtures" / "demo_variants", DEMO_VARIANTS)
    (ROOT / "fixtures" / "demo" / "expected.json").write_text(json.dumps(DEMO_EXPECTED, indent=1, ensure_ascii=False),
                                                              encoding="utf-8")
    write_suite("dev", DEV_PACKS, DEV_QUESTIONS)
    write_suite("heldout", HELDOUT_PACKS, HELDOUT_QUESTIONS)
    print("wrote fixtures/demo, fixtures/demo_variants, eval/dev, eval/heldout")


if __name__ == "__main__":
    main()
