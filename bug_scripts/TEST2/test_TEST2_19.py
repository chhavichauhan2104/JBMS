
from playwright.sync_api import expect


def test_TEST2_19(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://www.geeksforgeeks.org/")
            page.get_by_role("textbox", name="Search...").click()
            page.get_by_role("textbox", name="Search...").fill("dsa")
            page.get_by_role("textbox", name="Search...").press("Enter")
            page.get_by_role("link", name="DSA Learning Experience -").click()
            expect(page.locator("#ArticlePagePostLayout_home-page__1dC9q")).to_contain_text("DSA Learning Experience")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
