"""Optional browser check: run with a Python that has Playwright installed.

Pass the URL of a local instance with an empty knowledge folder and no API key.
Use --browser for an installed Chromium browser and --screens for local QA images.
"""
import argparse
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def check(url, executable, screens):
    if urlsplit(url).hostname not in {"localhost", "127.0.0.1"}:
        raise ValueError("Use a local test server")
    if screens:
        screens.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable, headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844}, locale="zh-CN")
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        with page.expect_response(lambda response: response.url.endswith("/api/languages")):
            page.goto(url)
        expect(page.locator(".topic")).to_have_count(7)
        expect(page.locator(".coast")).to_be_visible()
        assert page.locator(".coast").evaluate("(img) => img.complete && img.naturalWidth > 0")
        if screens:
            page.screenshot(path=screens / "mobile.png", full_page=True)
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if screens:
            page.screenshot(path=screens / "desktop.png", full_page=True)
        light = page.locator("html").evaluate("(el) => getComputedStyle(el).backgroundColor")
        page.emulate_media(color_scheme="dark", reduced_motion="reduce")
        dark = page.locator("html").evaluate("(el) => getComputedStyle(el).backgroundColor")
        assert dark != light
        if screens:
            page.screenshot(path=screens / "dark.png", full_page=True)
        page.emulate_media(color_scheme="light")
        page.set_viewport_size({"width": 390, "height": 844})

        page.locator("#suggestions button").nth(5).click()
        expect(page.locator("#question")).to_have_value("宿舍空调坏了，怎么报修？")
        page.locator("#send").click()
        expect(page.locator(".answer-block.unknown")).to_have_count(1)
        page.locator("#restart").click()
        requests = []
        page.on("request", lambda req: requests.append(req.url) if req.url.endswith("/api/ask") else None)
        page.locator("#question").fill("银行卡号：1234567890123456")
        page.locator("#send").click()
        expect(page.locator("#notice")).to_contain_text("敏感")
        assert not requests
        page.locator("#question").fill("我的证丢了")
        page.locator("#send").click()
        page.locator(".clarify input").fill("校园卡")
        page.locator(".clarify button").click()
        expect(page.locator(".answer-block.unknown")).to_have_count(1)
        page.locator("#restart").click()
        page.locator("#languages").click()
        expect(page.locator("#choices button")).to_have_count(28)
        page.locator("#ui-language").select_option("de")
        expect(page.locator("#reply-label")).to_have_text("Antwortsprache")
        page.locator("#ui-language").select_option("en")
        expect(page.locator("#send-label")).to_have_text("Send")
        page.locator("#ui-language").select_option("zh")
        page.locator("#filter").fill("摩洛哥")
        page.locator("#choices button").filter(has_text="الدارجة المغربية").click()
        expect(page.locator("html")).to_have_attribute("dir", "rtl")
        expect(page.locator("#welcome")).to_have_attribute("lang", "ary")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#question").fill("ما كيتنفسش")
        page.locator("#send").click()
        expect(page.locator('.emergency a[href="tel:120"]')).to_be_visible()
        page.locator("#restart").click()

        # Test markup and pending/error states using controlled responses in this browser only.
        item = {"title":"Browser fixture", "steps":["First step"], "materials":[], "original_fields":["title"],
                "source":{"id":"fixture", "title":"Test notice", "file":"knowledge/fixture.md",
                          "updated":"2026-01-01", "scope":"test", "url":"https://example.org/notice"}}
        def answer(route):
            route.fulfill(json={"status":"partial", "language":"ary", "message":"Test reply",
                                "unanswered":"Fees", "items":[item], "clarify_kind":"school"})
        page.route("**/api/ask", answer)
        page.locator("#question").fill("test")
        page.locator("#send").click()
        expect(page.locator(".answer-block ol li")).to_have_text("First step")
        expect(page.locator(".answer-block dd").first).to_have_text("资料未说明")
        page.locator(".source summary").click()
        expect(page.locator('.source a[href="/sources/fixture"]')).to_be_visible()
        expect(page.locator('.source a[href="https://example.org/notice"]')).to_be_visible()
        page.locator(".clarify input").fill("学校甲")
        with page.expect_request("**/api/ask") as request:
            page.locator(".clarify button").click()
        assert request.value.post_data_json["school"] == "学校甲"
        expect(page.locator("#send")).to_be_enabled()
        page.unroute("**/api/ask", answer)
        pending = []
        page.route("**/api/ask", lambda route: pending.append(route))
        page.locator("#question").fill("test retry")
        page.locator("#send").click()
        expect(page.locator("#notice")).to_contain_text("正在查询")
        expect(page.locator("#send")).to_be_disabled()
        pending[0].fulfill(status=429, headers={"Retry-After":"15"},
                           json={"status":"error", "language":"zh", "message":"测试限流", "items":[]})
        expect(page.locator(".answer-block.error")).to_contain_text("15")
        expect(page.locator("#question")).to_have_value("test retry")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--browser")
    parser.add_argument("--screens", type=Path)
    options = parser.parse_args()
    check(options.url, options.browser, options.screens)
    print("Browser checks passed.")
