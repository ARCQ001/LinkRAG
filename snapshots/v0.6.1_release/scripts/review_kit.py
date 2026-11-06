"""Reviewer kit: three printable worksheets (HTML + PDF) and three CSVs that record a consultant's verdicts.

    python -m scripts.review_kit --family eval/real/blind_negd_890571 \
        --results results/blind_negd_890571.json --key results/blind_negd_890571_reviewer_key.json --out review

Part A  Determine. Questions only. The consultant finds the answer, document, physical pages and controlling passages in
        the official PDFs, and records whether the documents answer the question at all. Nothing from the coding agent
        or the systems is shown.
Part B  Citations. The three anonymous system outputs per case. Judge whether each output's citations support its
        decision. Which system wrote which output stays in the key file, away from the reviewer.
Part C  Draft. The coding agent's drafted answer, revealed last, to record agreement with the consultant's Part A.

`--verify` re-reads the generated PDFs and CSVs and checks that every case appears exactly once per part and that all
output judgments can be recorded. PDFs are printed with headless Edge or Chrome through Playwright (a dev dependency).
"""
import argparse
import csv
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS = {"supported": "Definite answer", "needs_input": "Asked a question first", "insufficient_evidence": "Abstained",
          "conflicting_evidence": "Flagged a conflict"}
OUTCOME = {"requirement": "Requirement applies", "does_not_meet": "Bidder does not meet it", "meets": "Bidder meets it",
           "exempt": "Exempt", "not_required": "Not required", "yes": "Yes"}
ANSWER_TYPES = ["threshold_applies", "meets", "does_not_meet", "exempt", "not_required", "must_ask", "not_in_documents",
                "other"]
A_COLUMNS = ["case_id", "question", "answerable_from_documents (yes/partly/no)",
             "answer_type (" + "/".join(ANSWER_TYPES) + ")", "value (e.g. ₹40 crore)", "must_ask_what",
             "your_answer_in_words", "source_documents", "physical_pages", "controlling_passages", "notes"]
B_COLUMNS = ["case_id", "output_slot", "output_status", "output_conclusion", "output_citations",
             "citations_support_decision (yes/partly/no/na)", "notes"]
C_COLUMNS = ["case_id", "draft_status", "draft_answer", "draft_evidence", "draft_rationale",
             "agrees_with_your_part_A (yes/partly/no)", "notes"]

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font: 10.5pt/1.45 "Segoe UI", "IBM Plex Sans", Arial, sans-serif; color: #111; }
h1 { font-size: 16pt; margin: 0 0 2mm; } .sub { margin: 0 0 4mm; color: #333; }
.intro { border: 1px solid #555; padding: 3mm 4mm; margin-bottom: 5mm; } .intro p { margin: 1mm 0; }
.intro ol { margin: 1mm 0 1mm 5mm; padding: 0; }
.case { border-top: 2px solid #111; padding-top: 3mm; margin-top: 6mm; }
.case.newpage { break-before: page; margin-top: 0; }
.caseid { font: 700 12pt/1 "Consolas", "IBM Plex Mono", monospace; }
.question { font-weight: 600; font-size: 11pt; margin: 1.5mm 0 3mm; }
.field { border: 1px solid #777; border-radius: 1.5mm; padding: 1.5mm 2.5mm; margin: 2mm 0; break-inside: avoid; }
.field .lbl { font-size: 9pt; font-weight: 600; color: #222; }
.box1 { min-height: 9mm; } .box2 { min-height: 16mm; } .box3 { min-height: 24mm; } .box4 { min-height: 32mm; }
.opts { font-size: 10pt; display: flex; flex-wrap: wrap; column-gap: 4mm; } .opt { white-space: nowrap; }
.output { border: 1px solid #555; border-radius: 1.5mm; padding: 2mm 3mm; margin: 2.5mm 0; break-inside: avoid; }
.outhead { display: flex; justify-content: space-between; font-weight: 700; }
.status { font: 600 9pt/1.3 "Consolas", monospace; text-transform: uppercase; }
.concl { margin: 1mm 0; }
.cite { font-size: 9pt; margin: 0.8mm 0; } .ref { font: 600 8.5pt/1.3 "Consolas", monospace; }
.draft { background: #f1f1f1; border-radius: 1.5mm; padding: 2mm 3mm; margin: 2mm 0; }
.small { font-size: 9pt; color: #333; }
"""


def esc(text) -> str:
    return html.escape(str(text or ""))


def checkbox_row(options) -> str:
    return "<div class='opts'>" + "".join(f"<span class='opt'>☐ {esc(o)}</span>" for o in options) + "</div>"


def field(label, size=1, options=None) -> str:
    inner = checkbox_row(options) if options else ""
    return f"<div class='field box{size}'><div class='lbl'>{esc(label)}</div>{inner}</div>"


def money(v):
    if v is None:
        return ""
    return f"₹{v / 1e7:g} crore" if v >= 1e7 else f"₹{v / 1e5:g} lakh" if v >= 1e5 else f"₹{v:,.0f}"


def draft_text(g) -> str:
    if g["status"] == "needs_input":
        return f"Ask the bidder first: {(g.get('required_field') or '').replace('_', ' ')}"
    parts = [OUTCOME.get(g.get("outcome"), g.get("outcome") or "")]
    if g.get("value_inr") is not None:
        parts.append(money(g["value_inr"]))
    parts += [f"mentions “{m}”" for m in g.get("answer_must_contain") or []]
    return " · ".join(p for p in parts if p)


def load(family: Path, results: str, key: str):
    questions = json.loads((family / "questions.json").read_text(encoding="utf-8"))
    labels = {g["id"]: g for g in json.loads((family / "labels.json").read_text(encoding="utf-8"))["labels"]}
    res = json.loads((family / results).read_text(encoding="utf-8"))
    mapping = json.loads((family / key).read_text(encoding="utf-8"))["mapping"]
    rows = {r["id"]: r for r in res["rows"]}
    cases = []
    for q in questions:
        outputs = []
        for slot, system in sorted(mapping[q["id"]].items()):
            x = rows[q["id"]][system]
            outputs.append({"slot": slot, "status": x["status"], "conclusion": x["conclusion"] or "",
                            "citations": x.get("citations") or []})
        cases.append({"id": q["id"], "question": q["question"], "label": labels[q["id"]], "outputs": outputs})
    return cases, res


def page_shell(title, subtitle, intro_html, body_html) -> str:
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>{esc(title)}</title><style>{CSS}</style></head>"
            f"<body><h1>{esc(title)}</h1><p class='sub'>{esc(subtitle)}</p><div class='intro'>{intro_html}</div>"
            f"{body_html}</body></html>")


def family_documents(family: Path) -> list[str]:
    """File names of the family's pack, in manifest order: the source-document choices in Part A."""
    manifest = json.loads((family / "manifest.json").read_text(encoding="utf-8"))
    return [Path(f).name for files in manifest["packs"].values() for f in files]


def part_a(cases, docs, doc_choices) -> str:
    intro = ("<p><b>Do this part first, with only the official PDFs open.</b> Do not open Part B or Part C until every "
             "case below is finished.</p><ol><li>Find the answer in the official documents.</li><li>Write the physical "
             "page numbers (the PDF viewer's page count, not printed page labels) and the controlling passages "
             "(quote them, with SN / Sl. No.).</li><li>Say whether the documents answer the question at all. "
             "This is about the documents, not about any software.</li></ol>"
             f"<p class='small'>Documents: {esc(docs)}</p>")
    body = []
    for i, c in enumerate(cases):
        body.append(f"<section class='case{' newpage' if i else ''}'><div class='caseid'>CASE {c['id']}</div>"
                    f"<div class='question'>{esc(c['question'])}</div>"
                    + field("Can the official documents answer this question?", 1, ["Yes", "Partly", "No"])
                    + field("Answer type", 1, ["Threshold / requirement applies", "Bidder meets it",
                                               "Bidder does not meet it", "Exempt", "Not required",
                                               "Must ask the bidder first", "Not in the documents", "Other"])
                    + field("Your answer in words (include the value and unit, if any)", 2)
                    + field("If the bidder must be asked first: what must be asked?", 1)
                    + field("Source document(s)", 1, doc_choices + ["Other"])
                    + field("Physical page number(s)", 1)
                    + field("Controlling passage(s): quote or describe, with SN / Sl. No.", 3)
                    + field("Notes", 1) + "</section>")
    return "".join(body), intro


def part_b(cases) -> tuple[str, str]:
    intro = ("<p><b>Start only after Part A is complete.</b> Each case shows three outputs from different systems, "
             "in a different order on each case. The systems are not named.</p><p>For each output, judge only whether "
             "<i>its citations support the decision it gives</i>. Tick n/a when it gave no decision (abstained or "
             "asked a question).</p>")
    body = []
    for i, c in enumerate(cases):
        outs = []
        for o in c["outputs"]:
            cites = "".join(f"<div class='cite'><span class='ref'>{esc(ct['file'])} · page {esc(ct['page'])} · "
                            f"{esc(ct['role'].replace('_', ' '))}</span><br>“{esc(ct['quote'])}”</div>"
                            for ct in o["citations"]) or "<div class='cite small'>No citations.</div>"
            outs.append(f"<div class='output'><div class='outhead'><span>OUTPUT {o['slot'][-1]} · {c['id']}</span>"
                        f"<span class='status'>{esc(STATUS.get(o['status'], o['status']))}</span></div>"
                        f"<div class='concl'>{esc(o['conclusion'])}</div>{cites}"
                        + field("Do these citations support this output's decision?", 1,
                                ["Yes", "Partly", "No", "n/a (no decision)"]) + field("Note", 1) + "</div>")
        body.append(f"<section class='case{' newpage' if i else ''}'><div class='caseid'>CASE {c['id']}</div>"
                    f"<div class='question'>{esc(c['question'])}</div>{''.join(outs)}</section>")
    return "".join(body), intro


def part_c(cases) -> tuple[str, str]:
    intro = ("<p><b>Open this part last.</b> It shows the answer the coding agent drafted before any review. Compare it "
             "with your own Part A answer; do not change Part A.</p>")
    body = []
    for i, c in enumerate(cases):
        g = c["label"]
        ev = "".join(f"<div class='cite'><span class='ref'>{esc(e['file'])} · page {esc(e['page'])}</span> "
                     f"“{esc(e['quote'])}”</div>" for e in g["evidence"]) or "<div class='cite small'>No evidence listed.</div>"
        body.append(f"<section class='case{' newpage' if i and i % 3 == 0 else ''}'><div class='caseid'>CASE {c['id']}"
                    f"</div><div class='question'>{esc(c['question'])}</div><div class='draft'><b>Drafted answer:</b> "
                    f"{esc(draft_text(g))}<br><span class='small'>Drafted status: {esc(g['status'])}</span>{ev}"
                    f"<div class='small'>{esc(g.get('rationale', ''))}</div></div>"
                    + field("Does the draft agree with your Part A answer?", 1, ["Yes", "Partly", "No"])
                    + field("Note", 1) + "</section>")
    return "".join(body), intro


def write_csvs(out: Path, cases):
    def w(name, header, rows):
        with (out / name).open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(header)
            writer.writerows(rows)
    w("part_A_determine.csv", A_COLUMNS, [[c["id"], c["question"]] + [""] * (len(A_COLUMNS) - 2) for c in cases])
    w("part_B_citations.csv", B_COLUMNS,
      [[c["id"], o["slot"], STATUS.get(o["status"], o["status"]), o["conclusion"],
        " | ".join(f"{ct['file']} p{ct['page']} [{ct['role']}]: \"{ct['quote']}\"" for ct in o["citations"]), "", ""]
       for c in cases for o in c["outputs"]])
    w("part_C_draft.csv", C_COLUMNS,
      [[c["id"], c["label"]["status"], draft_text(c["label"]),
        " | ".join(f"{e['file']} p{e['page']}: \"{e['quote']}\"" for e in c["label"]["evidence"]),
        c["label"].get("rationale", ""), "", ""] for c in cases])


def write_page(cases, out_path: Path, template: Path = ROOT / "scripts" / "templates" / "review_page.html"):
    """The three-step reviewer page (published as an artifact). Outputs and drafts are embedded but only rendered
    after the reviewer locks Step 1; the system key is never included."""
    items = [{"id": c["id"], "question": c["question"],
              "outputs": [{"slot": o["slot"], "status": o["status"], "conclusion": o["conclusion"],
                           "citations": [{"file": ct["file"], "page": ct["page"], "role": ct["role"], "quote": ct["quote"]}
                                         for ct in o["citations"]]} for o in c["outputs"]],
              "draft": {"status": c["label"]["status"], "text": draft_text(c["label"]),
                        "rationale": c["label"].get("rationale", ""),
                        "evidence": [{"file": e["file"], "page": e["page"], "quote": e["quote"]}
                                     for e in c["label"]["evidence"]]}} for c in cases]
    data = json.dumps({"items": items}, ensure_ascii=False).replace("</", "<\\/")
    out_path.write_text(template.read_text(encoding="utf-8").replace("__DATA__", data), encoding="utf-8")


def print_pdf(html_path: Path, pdf_path: Path, part_label: str):
    from playwright.sync_api import sync_playwright
    footer = ("<div style='font:8px Segoe UI,Arial;width:100%;padding:0 12mm;display:flex;justify-content:space-between'>"
              f"<span>{esc(part_label)}</span><span>page <span class='pageNumber'></span> of "
              "<span class='totalPages'></span></span></div>")
    with sync_playwright() as p:
        for channel in ("msedge", "chrome", None):
            try:
                browser = p.chromium.launch(channel=channel, headless=True) if channel else p.chromium.launch()
                break
            except Exception:
                continue
        page = browser.new_page()
        page.goto(html_path.resolve().as_uri())
        page.pdf(path=str(pdf_path), format="A4", print_background=True, display_header_footer=True,
                 header_template="<div></div>", footer_template=footer,
                 margin={"top": "14mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
        browser.close()


def verify(out: Path, case_ids: list[str], outputs_per_case: int) -> list[str]:
    """Problems found; empty means every case is present exactly once and every judgment can be recorded."""
    import pymupdf
    problems = []
    for part in "ABC":  # case ids are a letter and two digits (B01, F12, ...)
        marker_re = r"CASE ([A-Z]\d\d)"
        pdf = out / f"part_{part}.pdf"
        text = "\n".join(pg.get_text() for pg in pymupdf.open(pdf))
        found = re.findall(marker_re, text)
        for cid in case_ids:
            if found.count(cid) != 1:
                problems.append(f"Part {part} PDF: {cid} appears {found.count(cid)} times")
        if [c for c in found if c not in case_ids]:
            problems.append(f"Part {part} PDF: unexpected cases {sorted(set(found) - set(case_ids))}")
        if part == "B":
            heads = re.findall(r"OUTPUT (\d) · ([A-Z]\d\d)", text)
            for cid in case_ids:
                slots = sorted(s for s, c in heads if c == cid)
                if slots != [str(n) for n in range(1, outputs_per_case + 1)]:
                    problems.append(f"Part B PDF: {cid} has outputs {slots}")
            judgments = len(re.findall(r"Do these citations support this output", text))
            if judgments != len(case_ids) * outputs_per_case:
                problems.append(f"Part B PDF: {judgments} judgment fields, expected {len(case_ids) * outputs_per_case}")
    for name, expected in (("part_A_determine.csv", 1), ("part_B_citations.csv", outputs_per_case),
                           ("part_C_draft.csv", 1)):
        with (out / name).open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        keys = [(r["case_id"], r.get("output_slot", "")) for r in rows]
        if len(keys) != len(set(keys)):
            problems.append(f"{name}: duplicate rows")
        for cid in case_ids:
            n = sum(1 for k in keys if k[0] == cid)
            if n != expected:
                problems.append(f"{name}: {cid} has {n} rows, expected {expected}")
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", required=True)
    parser.add_argument("--results", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--out", default="review")
    parser.add_argument("--page-out", default=None, help="also write the three-step reviewer page to this path")
    parser.add_argument("--title", default="Tender 890571 review")
    parser.add_argument("--docs", default="RFE Document.pdf (47 pages) and Corrigendum.pdf (5 pages), "
                                          "negd-media.digitalindiacorporation.in/wp-content/uploads/2026/03/")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    family = ROOT / args.family
    out = family / args.out
    out.mkdir(parents=True, exist_ok=True)
    cases, res = load(family, args.results, args.key)
    sub = f"Run of {res['run_at']} · {len(cases)} cases · physical PDF page numbers throughout"
    choices = family_documents(family)
    for part, builder, label in (("A", lambda: part_a(cases, args.docs, choices), "Part A of 3 · Determine the answer"),
                                 ("B", lambda: part_b(cases), "Part B of 3 · Citation review"),
                                 ("C", lambda: part_c(cases), "Part C of 3 · Coding agent's draft")):
        body, intro = builder()
        page = page_shell(f"{args.title} · {label}", sub, intro, body)
        (out / f"part_{part}.html").write_text(page, encoding="utf-8")
        print_pdf(out / f"part_{part}.html", out / f"part_{part}.pdf", f"{args.title} · {label}")
    write_csvs(out, cases)
    if args.page_out:
        write_page(cases, Path(args.page_out))
    problems = verify(out, [c["id"] for c in cases], max(len(c["outputs"]) for c in cases))
    import pymupdf
    for part in "ABC":
        print(f"part_{part}.pdf: {pymupdf.open(out / f'part_{part}.pdf').page_count} pages")
    print("verification:", "OK" if not problems else problems)
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
