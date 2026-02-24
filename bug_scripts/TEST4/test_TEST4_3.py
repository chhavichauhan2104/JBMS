
from playwright.sync_api import expect


def test_TEST4_3(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://open.spotify.com/")
            page.locator("#onetrust-banner-sdk").click()
            page.get_by_test_id("search-input").click()
            page.get_by_test_id("search-input").fill("vishakl shekhar")
            expect(page.get_by_test_id("top-result-card")).to_contain_text("Best of Vishal-Shekhar")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
