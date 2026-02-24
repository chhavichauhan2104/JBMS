
from playwright.sync_api import expect


def test_TEST2_20(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://open.spotify.com/")
            expect(page.get_by_test_id("home-button")).to_be_visible()
            expect(page.get_by_test_id("global-nav-bar").get_by_role("link", name="Spotify")).to_be_visible()
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
