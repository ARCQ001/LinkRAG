"""Browser verification of the demo flow (dev tool; needs `pip install playwright` and Edge or Chromium).

    python -m scripts.browser_check --url http://127.0.0.1:8000                 # fresh pack, full flow
    python -m scripts.browser_check --url http://127.0.0.1:8000 --reuse NAME    # after a restart: persisted pack

Uses a new, empty browser context (no cookies or storage). Screenshots go to docs/screenshots/. Headless
browsers do not render the built-in PDF viewer, so page opening is verified through the iframe URL
(#page=N) and an HTTP check of the served original, not by looking at rendered PDF pixels.
"""
import argparse
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "fixtures" / "demo" / n for n in ("T71_other_tender.pdf", "T17_amendment_1.pdf",
                                                   "T17_annexure_C.pdf", "T17_base_tender.pdf")]
QUESTION = ("Our registered micro-enterprise has ₹3 crore turnover and is bidding for Lot B. "
            "Do we meet the turnover requirement on 2 July 2026?")


def check(cond, label, log):
    log.append(("PASS" if cond else "FAIL") + " " + label)
    print(log[-1])
    if not cond:
        raise SystemExit(1)


def ask(page, timeout=10000):
    """Clear the previous decision first so assertions only ever see the new answer."""
    page.evaluate("document.getElementById('result').innerHTML=''")
    page.click("#askBtn")
    expect(page.locator("#result .status").first).to_be_visible(timeout=timeout)
    expect(page.locator("#askBtn")).to_be_enabled(timeout=timeout)
    return page.locator("#result")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--reuse", default=None, help="name of an existing pack to re-check after a restart")
    parser.add_argument("--channel", default="msedge", help="installed browser channel (msedge, chrome) or ''")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    shots = ROOT / "docs" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel or None, headless=True)
        context = browser.new_context(viewport={"width": 1366, "height": 1000})  # clean session
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(args.url + "/")
        expect(page.locator("#mode")).to_contain_text("Tender mode", timeout=10000)
        suffix = "restart" if args.reuse else "fresh"
        if args.reuse:
            page.select_option("#pack", label=page.locator("#pack option", has_text=args.reuse).first.inner_text())
        else:
            name = f"Browser check {time.strftime('%H%M%S')}"
            page.fill("#newPack", name)
            page.click("#createPack")
            expect(page.locator("#pack")).to_contain_text(name)
            page.set_input_files("#files", [str(f) for f in FILES])
            page.click("#uploadBtn")
            expect(page.locator("#queue li")).to_have_count(4)
            for i in range(4):
                expect(page.locator("#queue li .status").nth(i)).to_have_text("ready", timeout=30000)
            check(page.locator("#docs li").count() == 4, "4 documents listed with ready state", log)
            page.screenshot(path=str(shots / "1_uploaded.png"), full_page=True)
        page.fill("#question", QUESTION)
        result = ask(page)
        expect(result.locator(".status").first).to_contain_text("supported", timeout=10000)
        text = result.inner_text()
        check("₹2 crore" in text and "Yes" in text, f"[{suffix}] supported, ₹2 crore applies, meets", log)
        check("T17_amendment_1.pdf" in text and "T17_annexure_C.pdf" in text and "T17_base_tender.pdf" in text,
              f"[{suffix}] base clause, amendment and annexure cited", log)
        check("T71_other_tender.pdf" not in text, f"[{suffix}] distractor T-71 not cited", log)
        page.screenshot(path=str(shots / f"2_supported_{suffix}.png"), full_page=True)
        for label, expected_page in (("Open page 3", 3), ("Open page 2", 2)):
            page.locator("#result button", has_text=label).first.click()
            frame = page.locator("#viewerFrame iframe")
            src = frame.get_attribute("src")
            check(src.endswith(f"#page={expected_page}"), f"[{suffix}] viewer opens original at #page={expected_page}",
                  log)
            resp = page.request.get(args.url + src.split("#")[0])
            check(resp.status == 200 and resp.headers["content-type"].startswith("application/pdf"),
                  f"[{suffix}] original PDF served for page {expected_page}", log)
            check(page.locator("#viewerQuote").inner_text().strip() != "", f"[{suffix}] quote shown alongside", log)
        page.screenshot(path=str(shots / f"3_viewer_{suffix}.png"), full_page=True)
        page.fill("#fLot", "A")
        result = ask(page)
        lot_a = result.inner_text()
        check("₹5 crore" in lot_a and "does not meet" in lot_a, f"[{suffix}] Lot A -> ₹5 crore, does not meet", log)
        page.fill("#fLot", "")
        page.fill("#question", QUESTION.replace("Our registered micro-enterprise", "Our firm"))
        result = ask(page)
        expect(result.locator(".status").first).to_contain_text("needs input", timeout=10000)
        check("Needed to decide" in result.inner_text(), f"[{suffix}] category missing -> targeted follow-up", log)
        page.screenshot(path=str(shots / f"4_follow_up_{suffix}.png"), full_page=True)
        result.locator("button[data-field='bidder_category']").first.click()
        expect(page.locator("#result .status").first).to_contain_text("supported", timeout=10000)
        expect(page.locator("#askBtn")).to_be_enabled()
        check("₹2 crore" in result.inner_text(), f"[{suffix}] follow-up answer button -> supported ₹2 crore", log)
        check(not errors, f"[{suffix}] no JavaScript errors ({errors[:1]})", log)
        browser.close()
    (ROOT / "docs" / f"browser_check_{suffix}.log").write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
