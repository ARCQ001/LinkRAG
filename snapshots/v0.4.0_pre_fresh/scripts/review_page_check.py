"""Browser check of the three-step reviewer page: hiding before lock, save, reload and restore.

    python -m scripts.review_page_check <page.html> <screenshot-dir>

Needs Playwright with Edge or Chrome. The page's db/user capabilities are replaced by a localStorage-backed mock, so
this checks the page's own save/reload logic, not the claude.ai platform. Entries typed here are TEST DATA.
"""
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

MOCK = """
window.claude = { use: async (name) => {
  if (name === "user") return { id: async () => "u_test_reviewer" };
  if (name === "db") return { doc: (path) => ({
    get: async () => { const raw = localStorage.getItem("mockdb:" + path);
                       return { exists: raw !== null, data: () => raw ? JSON.parse(raw) : undefined }; },
    set: async (data) => { localStorage.setItem("mockdb:" + path, JSON.stringify(data)); } }) };
  return null; } };
"""
WRAP = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
        'initial-scale=1,viewport-fit=cover"><style>:root{color-scheme:light}body{margin:0;font:14px system-ui}'
        'img{max-width:100%}[hidden]{display:none!important}</style></head><body>{}</body></html>')


def main():
    page_path, shots = Path(sys.argv[1]), Path(sys.argv[2])
    shots.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="review_page_"))
    preview = work / "preview.html"
    preview.write_text(WRAP.replace("{}", page_path.read_text(encoding="utf-8")), encoding="utf-8")
    log = []

    def check(cond, label):
        log.append(("PASS " if cond else "FAIL ") + label)
        print(log[-1])
        if not cond:
            raise SystemExit(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1100, "height": 900})
        ctx.add_init_script(MOCK)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(preview.as_uri())
        expect(page.locator("#save")).to_contain_text("Ready", timeout=10000)
        cards = page.locator("article.card")
        check(cards.count() == 12, "12 cases rendered in step 1")
        ids = [cards.nth(i).locator(".qid").inner_text() for i in range(12)]
        check(ids == [f"B{i:02d}" for i in range(1, 13)], "B01-B12 each exactly once, in order")
        body = page.locator("main").inner_text()
        check("Under tender" not in body and "Coding agent's draft" not in body and "Output 1" not in body,
              "step 1 shows no system output and no draft")
        page.screenshot(path=str(shots / "step1.png"))
        for i in range(1, 13):
            cid = f"B{i:02d}"
            page.check(f"#ans-{cid}-yes", force=True)
            page.check(f"#type-{cid}-threshold_applies", force=True)
            page.fill(f"#pages-{cid}", "12")
            page.fill(f"#val-{cid}", "TEST ₹40 crore")
        btn = page.locator("#advance-btn")
        expect(btn).to_be_enabled()
        btn.click(); btn.click()
        expect(page.locator("#st-B")).to_have_attribute("data-on", "true")
        check(page.locator(".answer").count() == 36, "step 2 shows 36 anonymous outputs (3 per case)")
        check(page.locator("input[name^='b-']").count() == 36 * 4, "all 36 citation judgments can be recorded")
        for slot in ("answer_1", "answer_2", "answer_3"):
            page.check(f"#b-B01-{slot}-yes", force=True)
        page.wait_for_timeout(1200)
        page.reload()
        expect(page.locator("#save")).to_contain_text("loaded", timeout=10000)
        check(page.locator("#st-B").get_attribute("data-on") == "true", "after reload: still in step 2")
        check(all(page.is_checked(f"#b-B01-{s}-yes") for s in ("answer_1", "answer_2", "answer_3")),
              "after reload: B01 judgments restored")
        check("TEST ₹40 crore" in page.locator("#q-B05 .mine").inner_text(), "after reload: locked step 1 answer shown")
        check("Step 2: 3/36 judged" in page.locator("#count").inner_text(), "after reload: counts restored")
        page.locator("#q-B01").screenshot(path=str(shots / "step2_B01.png"))
        for i in range(1, 13):
            for slot in ("answer_1", "answer_2", "answer_3"):
                page.check(f"#b-B{i:02d}-{slot}-na", force=True)
        btn.click(); btn.click()
        expect(page.locator("#st-C")).to_have_attribute("data-on", "true")
        check(page.locator(".draft").count() == 12, "step 3 reveals 12 drafts")
        page.check("#c-B01-partly", force=True)
        page.wait_for_timeout(1200)
        page.reload()
        expect(page.locator("#save")).to_contain_text("loaded", timeout=10000)
        check(page.is_checked("#c-B01-partly") and page.locator("#st-C").get_attribute("data-on") == "true",
              "after reload: step 3 and B01 comparison restored")
        page.set_viewport_size({"width": 400, "height": 800})
        page.wait_for_timeout(200)
        check(not page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"),
              "no horizontal scroll at 400px")
        check(not errors, f"no JavaScript errors {errors[:1]}")
        browser.close()
    (shots / "review_page_check.log").write_text("\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
