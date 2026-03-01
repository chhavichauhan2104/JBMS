import os
import pytest
from datetime import datetime
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="function")
def page(request):

    os.makedirs("bug_videos", exist_ok=True)
    os.makedirs("reports/screenshots", exist_ok=True)

    headless = os.getenv("HEADLESS", "false") == "true"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)

        context = browser.new_context(
            record_video_dir="bug_videos/",
            record_video_size={"width": 1280, "height": 720}
        )

        page = context.new_page()

        yield page

        context.close()
        browser.close()


# 🔥 Automatic Screenshot On Failure
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):

    outcome = yield
    rep = outcome.get_result()

    if rep.when == "call" and rep.failed:
        page = item.funcargs.get("page")

        if page:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = f"reports/screenshots/{item.name}_{timestamp}.png"

            try:
                page.screenshot(path=screenshot_path)
                print(f"Screenshot saved at: {screenshot_path}")
            except Exception as e:
                print("Failed to capture screenshot:", e)