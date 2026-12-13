"""Optional smoke test: python tests/browser.py URL (requires Playwright + Chromium)."""
import os
import sys

from playwright.sync_api import sync_playwright


def run(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 840})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    page.locator("article").first.wait_for(timeout=15000)
    assert page.evaluate("document.documentElement.scrollWidth") == width
    search = page.locator("#q")
    search.fill("green raywave")
    assert page.locator("article h2").all_text_contents() == ["Green RayWave Refractor"]
    search.fill("blue wave 2024 /75")
    assert "Blue Wave Refractor" in page.locator("article h2").all_text_contents()
    search.fill("blue wave 2024 /150")
    assert "Blue Wave Refractor" not in page.locator("article h2").all_text_contents()
    page.locator("#reset").click()
    page.get_by_role("button", name="Photos", exact=True).click()
    for i in [0, 1]:
        page.locator("article [data-pick]").nth(i).click()
    page.locator("#tray a").click()
    page.wait_for_selector(".pair")
    assert page.evaluate("document.documentElement.scrollWidth") == width
    page.locator(".pair .expand").first.click()
    assert page.locator("dialog img").evaluate("img => img.complete && img.naturalWidth > 0")
    page.keyboard.press("Escape")
    page.locator(".back").click()
    page.locator("#deselect").click()
    page.locator("#reset").click()
    page.locator("#theme").click()
    page.locator("#filtersToggle").click()
    for key, value in [("manufacturer", "Topps"), ("family", "RayWave Refractor"),
                       ("color", "Green"), ("finish", "Refractor"), ("pattern", "RayWave"),
                       ("release", "2026 Topps Chrome Baseball")]:
        page.locator("#filter-" + key).select_option(value)
    assert page.locator("article h2").all_text_contents() == ["Green RayWave Refractor"]
    page.locator("article h2").click()
    page.wait_for_selector(".record")
    page.reload()
    page.wait_for_selector(".record")
    assert "/99" in page.locator(".releases").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth") == width
    assert not errors, errors
    page.close()
    print("PASS", width)


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        for size in [1280, 390, 320]:
            run(browser, sys.argv[1], size)
        browser.close()
