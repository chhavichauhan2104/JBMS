
from playwright.sync_api import expect


def test_TEST4_1(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://open.spotify.com/")
            page.get_by_test_id("search-input").click()
            page.get_by_test_id("search-input").fill("arijit singh")
            expect(page.get_by_test_id("top-result-card")).to_contain_text("Arijit Singh All Songs ❤️")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---



    # --- USER ASSERTIONS END ---
