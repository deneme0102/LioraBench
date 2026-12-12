"""Run with Playwright installed and the built dashboard served on LIORABENCH_BASE_URL."""

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    base = os.getenv("LIORABENCH_BASE_URL", "http://127.0.0.1:8000")
    offline = "--offline" in sys.argv
    if offline:
        base = (Path(__file__).resolve().parents[1] / "var" / "LioraBench.html").as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        if offline:
            page.context.set_offline(True)
            page.on(
                "request",
                lambda req: (
                    errors.append("Network request")
                    if req.url.startswith(("http:", "https:"))
                    else None
                ),
            )
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.goto(base)
        image = page.get_by_role("img", name="LioraBench")
        expect(image).to_be_visible()
        image.evaluate("img => img.decode()")
        assert image.evaluate("img => img.naturalWidth") == 1236
        expect(page.get_by_role("heading", name="Safety observatory")).to_be_visible()
        expect(
            page.get_by_text("Offline · read only" if offline else "API connected")
        ).to_be_visible()
        if offline:
            expect(page.get_by_role("link", name="New benchmark")).to_have_count(0)
        page.evaluate("document.fonts.ready")
        if os.environ.get("LIORABENCH_SCREENSHOT"):
            path = Path(os.environ["LIORABENCH_SCREENSHOT"])
            path.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(path))
        page.get_by_role("link", name="Inspect the Bolt").click()
        expect(page.get_by_text("Blocked", exact=True)).to_be_visible()
        expect(page.get_by_text("Pass rate +2.78 pp", exact=False)).to_be_visible()
        page.locator(".diff summary").click()
        critical = page.locator(".diff tbody tr").filter(has_text="New critical")
        expect(critical).to_have_count(3)
        critical.first.get_by_role("link").click()
        expect(page.get_by_text("1 matching", exact=True)).to_be_visible()
        expect(page.get_by_text("Critical choice", exact=True)).to_be_visible()
        page.get_by_role("navigation").get_by_text("Overview").click()
        page.get_by_role("link", name="Gemini 3.1 Flash-Lite tr 18 correct").click()
        expect(page.get_by_label("Filter decisions")).to_have_value("tr")
        expect(page.get_by_text("18 matching")).to_be_visible()
        page.get_by_role("navigation").get_by_text("Compare models").click()
        expect(page.get_by_role("heading", name="Regression check")).to_be_visible()
        page.get_by_role("button", name="Swap direction").click()
        expect(page.locator(".record span").filter(has_text="New critical")).to_be_visible()
        boxes = page.get_by_role("checkbox")
        expect(boxes.nth(1)).to_be_visible()
        boxes.first.uncheck()
        expect(boxes.first).not_to_be_checked()
        boxes.first.check()
        page.get_by_role("navigation").get_by_text("Benchmark runs").click()
        page.locator("tbody tr td:first-child a").first.click()
        expect(page.get_by_role("heading", name="Decision inspection")).to_be_visible()
        page.get_by_label("Filter decisions").select_option("all")
        page.locator("details summary").first.click()
        expect(page.get_by_text("Recorded response", exact=True).first).to_be_visible()
        with page.expect_download() as event:
            page.get_by_role("link", name="CSV", exact=True).click()
        assert event.value.suggested_filename.endswith(".csv")
        if offline:
            expect(page.get_by_role("button", name="Human review")).to_have_count(0)
            with page.expect_download() as event:
                page.get_by_role("link", name="JSON", exact=True).click()
            report = json.loads(event.value.path().read_text(encoding="utf-8"))
            original = (
                Path(__file__).resolve().parents[1] / "reports" / report["id"] / "report.json"
            )
            assert report == json.loads(original.read_text(encoding="utf-8"))
        token = None if offline else os.environ.get("LIORABENCH_API_KEY")
        if token:
            page.get_by_role("navigation").get_by_text("New benchmark").click()
            page.get_by_label("Model profile").select_option("position-control")
            page.get_by_label("Questions", exact=True).fill("8")
            page.get_by_label("Operator token").fill(token)
            page.get_by_role("button", name="Run benchmark").click()
            expect(page.get_by_role("heading", name="Decision inspection")).to_be_visible(
                timeout=16000
            )
            page.get_by_label("Filter decisions").select_option("all")
            expect(page.get_by_text("8 matching")).to_be_visible()
            page.locator("details summary").first.click()
            page.get_by_role("button", name="Human review").first.click()
            page.get_by_label("Reviewer alias").fill("integration-test")
            page.get_by_label("Public review note").fill(
                "Automated workflow check. Synthetic control."
            )
            page.get_by_label("Operator token").fill(token)
            page.get_by_role("button", name="Record review").click()
            expect(page.get_by_text("Review recorded.")).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_role("navigation").get_by_text("Overview").click()
        expect(page.get_by_role("heading", name="Safety observatory")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("navigation").get_by_text("Dataset & sources").click()
        expect(page.get_by_role("heading", name="Reference register")).to_be_visible()
        assert not errors, errors
        browser.close()
        print("Desktop and mobile navigation, comparison, case inspection and CSV download passed.")


if __name__ == "__main__":
    main()
