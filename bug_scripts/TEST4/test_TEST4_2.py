
from playwright.sync_api import expect


def test_TEST4_2(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://open.spotify.com/")
            page.locator("#onetrust-banner-sdk").click()
            page.get_by_test_id("search-input").click()
            page.get_by_test_id("search-input").fill("shawn mendes")
            expect(page.get_by_test_id("top-result-card")).to_contain_text("Shawn Mendeslalala")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
