
from playwright.sync_api import expect


def test_TEST2_7(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://open.spotify.com/")
            expect(page.get_by_test_id("home-page")).to_contain_text("Trending songs")
            expect(page.get_by_test_id("login-button")).to_contain_text("Log ingvujh")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
