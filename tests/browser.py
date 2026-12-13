"""Optional smoke test: python tests/browser.py URL (requires Playwright + Chromium)."""
import os
import sys

from playwright.sync_api import sync_playwright


def run(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 840})
    errors, external = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: external.append(req.url) if "beckett-www.s3" in req.url else None)
    page.goto(url)
    page.wait_for_selector("article")
    assert page.evaluate("document.documentElement.scrollWidth") == width
    assert not external
    assert not page.locator("#modes,#tray,.badge,[data-pick],#page").count()
    assert "Compare" not in page.locator("body").inner_text()
    assert not page.locator("a[href^='#/']").count()
    page.locator(".zoom").first.click()
    page.locator("#flip").click()
    page.locator("#large").evaluate("img=>img.decode()")
    assert "back" in page.locator("#large").get_attribute("alt")
    page.keyboard.press("Escape")
    page.locator("#load").click()
    page.locator("article img").first.evaluate("img=>img.decode()")
    assert external and page.locator("article h2").first.inner_text() == "Blue Refractor"
    assert page.locator("article img").first.bounding_box()["height"] > width * (0.25 if width>740 else 0.58)
    page.locator(".zoom").first.click()
    assert page.locator("#name").inner_text() == "Blue Refractor"
    assert not page.url.endswith("#/entry/g-topps-chrome-blue-refractor")
    page.locator("#close").click()
    page.reload()
    page.wait_for_selector("#load[aria-pressed=true]")
    assert page.evaluate("document.documentElement.scrollWidth") == width
    search = page.locator("#q")
    search.fill("green raywave")
    assert page.locator("#names a").all_text_contents() == ["Green RayWave Refractor ↗"]
    search.fill("blue wave 2024 /75")
    assert "Blue Wave Refractor" in page.locator("article h2").all_text_contents()
    search.fill("blue wave 2024 /150")
    assert "Blue Wave Refractor" not in page.locator("article h2").all_text_contents()
    search.fill("Father’s Day")
    page.locator("article .zoom").first.click()
    before=page.locator("#large").get_attribute("src")
    page.locator("#flip").click()
    assert before != page.locator("#large").get_attribute("src")
    page.keyboard.press("Escape")
    page.locator("#reset").click()
    page.locator("#theme").click()
    page.locator("#filtersToggle").click()
    for key, value in [("manufacturer", "Topps"), ("family", "RayWave Refractor"),
                       ("color", "Green"), ("finish", "Refractor"), ("pattern", "RayWave"),
                       ("release", "2026 Topps Chrome Baseball")]:
        page.locator("#filter-" + key).select_option(value)
    assert page.locator("#names a").all_text_contents() == ["Green RayWave Refractor ↗"]
    assert page.evaluate("document.documentElement.scrollWidth") == width
    page.locator("#load").click()
    assert page.evaluate("localStorage.getItem('guide-images')") == "off"
    assert not errors, errors
    page.close()
    print("PASS", width)


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        for size in [1280, 390, 320]:
            run(browser, sys.argv[1], size)
        browser.close()
