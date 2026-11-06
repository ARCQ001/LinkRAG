"""Browser verification of the association review flow (dev tool; needs playwright and Edge or Chromium).

    python -m scripts.browser_review_check --url http://127.0.0.1:8000              # fresh pack, full flow
    python -m scripts.browser_review_check --url http://127.0.0.1:8000 --reuse      # after a restart

Two fictional PDFs: an RFE with its own reference number and no tender ID, and a corrigendum that states a tender ID
under a different reference number. Their association cannot be established automatically, so the answer asks for a
review. The check confirms the association in the page, sees the answer recomputed and cited, opens the citation,
rejects the association again (the answer must lose its rules), and after a restart checks that the decisions and
their log persisted. Screenshots go to docs/screenshots/review_*.png.
"""
import argparse
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PACK = "Review flow (fictional)"
QUESTION = "What minimum average annual turnover must a bidder have?"


def check(cond, label, log):
    log.append(("PASS" if cond else "FAIL") + " " + label)
    print(log[-1])
    if not cond:
        raise SystemExit(1)


def documents() -> list[Path]:
    from tests.test_release_round import OTHER_REF, base_doc, date_corrigendum
    folder = Path(tempfile.mkdtemp(prefix="review_check_"))
    (folder / "rfe.pdf").write_bytes(base_doc())
    (folder / "corrigendum.pdf").write_bytes(date_corrigendum(OTHER_REF))
    return [folder / "rfe.pdf", folder / "corrigendum.pdf"]


def answer(page, recomputed=False, timeout=15000):
    if recomputed:  # the caller cleared #askStatus before clicking the decision
        expect(page.locator("#askStatus")).to_contain_text("recomputed", timeout=timeout)
    else:
        page.evaluate("document.getElementById('result').innerHTML=''")
        page.click("#askBtn")
    expect(page.locator("#result .status").first).to_be_visible(timeout=timeout)
    expect(page.locator("#askBtn")).to_be_enabled(timeout=timeout)
    return page.locator("#result")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--reuse", action="store_true", help="re-check the persisted pack after a restart")
    parser.add_argument("--channel", default="msedge")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    shots = ROOT / "docs" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    suffix = "restart" if args.reuse else "fresh"
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel or None, headless=True)
        page = browser.new_context(viewport={"width": 1366, "height": 1100}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.goto(args.url + "/")
        expect(page.locator("#mode")).to_contain_text("Tender mode", timeout=10000)
        if args.reuse:
            page.select_option("#pack", label=page.locator("#pack option", has_text=PACK).first.inner_text())
            expect(page.locator("#assoc")).to_contain_text("Rejected", timeout=10000)
            text = page.locator("#assoc").inner_text()
            check("human reviewer" in text and "web reviewer" in text,
                  "[restart] the rejection persisted with its reviewer and kind", log)
            pack_id = page.evaluate("PACK")
            entries = page.request.get(f"{args.url}/v1/packs/{pack_id}/associations/log").json()["log"]
            check([e["decision"] for e in entries] == ["confirm", "reject"],
                  "[restart] decision log kept both decisions in order", log)
            page.fill("#question", QUESTION)
            result = answer(page)
            check("insufficient evidence" in result.locator(".status").first.inner_text().lower()
                  and "Why there is no answer" in result.inner_text(),
                  "[restart] answer still blocked by the rejected association, with the reason", log)
        else:
            page.fill("#newPack", PACK)
            page.click("#createPack")
            expect(page.locator("#pack")).to_contain_text(PACK)
            page.set_input_files("#files", [str(f) for f in documents()])
            page.click("#uploadBtn")
            expect(page.locator("#queue li")).to_have_count(2)
            for i in range(2):
                expect(page.locator("#queue li .status").nth(i)).to_have_text("ready", timeout=30000)
            expect(page.locator("#assocBox")).to_be_visible(timeout=10000)
            box = page.locator("#assoc").inner_text()
            check("rfe.pdf" in box and "Confirm 2026_TST_555555_1" in box,
                  "ambiguous association listed with a confirm action", log)
            check(page.locator("#assoc a[href*='#page=']").count() > 0, "supporting pages linked", log)
            page.screenshot(path=str(shots / "review_1_pending.png"), full_page=True)
            page.fill("#question", QUESTION)
            result = answer(page)
            check("needs input" in result.locator(".status").first.inner_text().lower()
                  and result.locator("button[data-goassoc]").count() == 1,
                  "answer asks for the association review instead of answering", log)
            page.evaluate("document.getElementById('askStatus').textContent=''")
            page.locator("#assoc li[data-assoc] button[data-decision='confirm']").first.click()
            result = answer(page, recomputed=True)
            text = result.inner_text()
            check("supported" in result.locator(".status").first.inner_text().lower() and "Rs. 120 Crore" in text,
                  "after confirming, the answer is recomputed: Rs. 120 Crore", log)
            check("human-confirmed" in text, "answer marked as relying on a human-confirmed association", log)
            page.screenshot(path=str(shots / "review_2_confirmed.png"), full_page=True)
            result.locator("button", has_text="Open page 2").first.click()
            src = page.locator("#viewerFrame iframe").get_attribute("src")
            check(src.endswith("#page=2"), "citation opens the original at #page=2", log)
            resp = page.request.get(args.url + src.split("#")[0])
            check(resp.status == 200 and resp.headers["content-type"].startswith("application/pdf"),
                  "original PDF served for the citation", log)
            page.evaluate("document.getElementById('askStatus').textContent=''")
            page.locator("#assoc button[data-decision='reject']", has_text="Reject instead").first.click()
            result = answer(page, recomputed=True)
            conclusion = result.locator(".conclusion").first.inner_text()
            check("insufficient evidence" in result.locator(".status").first.inner_text().lower()
                  and "associated with no tender" in conclusion and "Rs. 120 Crore" not in conclusion
                  and result.locator(".source button[data-open^='S']").count() == 0,
                  "rejecting the accepted association removes its rules from the answer", log)
            page.screenshot(path=str(shots / "review_3_rejected.png"), full_page=True)
        check(not errors, f"[{suffix}] no JavaScript errors ({errors[:1]})", log)
        browser.close()
    (ROOT / "docs" / f"browser_review_check_{suffix}.log").write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
