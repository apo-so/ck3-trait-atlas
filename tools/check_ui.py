"""Optional checks for the actual offline HTML using Playwright."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "atlas.json").read_text(encoding="utf-8"))


def open_at(page, address):
    page.goto(address, wait_until="load", timeout=45000)
    page.wait_for_selector('html[data-opened="yes"]', state="attached", timeout=15000)
    expect(page.locator("#opening")).to_have_count(0)
    if page.evaluate("document.documentElement.scrollWidth > innerWidth + 2"):
        raise AssertionError("Unexpected horizontal page overflow")


def run(page, uri, desktop):
    open_at(page, uri)
    if desktop:
        entries = page.locator("#list a.item")
        expect(entries).to_have_count(CFG["collections"]["A"])
        entries.last.scroll_into_view_if_needed()
        page.wait_for_function(
            "() => document.querySelector('#list a.item:last-of-type img')?.naturalWidth > 0"
        )
        calm = page.locator("#list [data-trait=calm]")
        calm.click()
        page.mouse.move(1, 1)
        calm.hover()
        expect(page.locator('.tip[data-code="a/calm"]')).to_contain_text("美德权重 40")
        page.mouse.move(1, 1)
        page.keyboard.press("Escape")
    open_at(page, uri + "#calm")
    expect(page.locator("#detail .vows")).to_contain_text("罗马礼好感")
    page.locator("select[data-input=judge]").select_option("norse_pagan")
    expect(page.locator("#detail .vows")).to_contain_text("阿萨神族")
    expect(page.locator("#detail .vows")).to_contain_text("+1／月")
    open_at(page, uri + "#wrathful")
    expect(page.locator("#detail .vows")).to_contain_text("罪恶权重 40")
    open_at(page, uri + "#lifestyle_traveler")
    page.locator('[data-track=travel] button[data-pt="50"]').click()
    expect(page.locator("[data-track=travel] [data-slide]")).to_have_value("50")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("html", nargs="?", type=Path, default=ROOT / "dist" / CFG["file"])
    parser.add_argument("--channel", default="chrome", help="chrome, msedge or chromium")
    args = parser.parse_args()
    uri = args.html.resolve().as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, headless=True)
        for w, h in [(1440, 1000), (390, 844)]:
            issues = []
            page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
            page.set_default_timeout(9000)
            page.on("pageerror", lambda error: issues.append(str(error)))
            page.on(
                "console", lambda msg: issues.append(msg.text[:220]) if msg.type == "error" else None
            )
            page.on(
                "request",
                lambda req: issues.append(req.url[:180])
                if req.url.startswith(("http:", "https:"))
                or (req.url.startswith("file:") and req.resource_type != "document")
                else None,
            )
            run(page, uri, w > 800)
            expect(page.locator(".rawphoto, .galleryLink")).to_have_count(0)
            if issues:
                raise AssertionError(issues[:5])
            print(f"OK {w}x{h} offline")
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
