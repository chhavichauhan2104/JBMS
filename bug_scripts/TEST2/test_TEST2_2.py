
from playwright.sync_api import expect


def test_TEST2_2(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://open.spotify.com/")
            page.get_by_test_id("search-input").click()
            page.get_by_test_id("search-input").fill("pritam")
            expect(page.get_by_test_id("top-result-card")).to_contain_text("Not Your Type")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
