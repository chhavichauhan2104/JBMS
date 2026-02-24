
from playwright.sync_api import expect


def test_TEST2_18(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://www.geeksforgeeks.org/")
            page.get_by_role("textbox", name="Search...").click()
            page.get_by_role("textbox", name="Search...").fill("array")
            page.get_by_role("textbox", name="Search...").press("Enter")
            page.get_by_role("link", name="Array Data Structure -").click()
            expect(page.locator("#ArticlePagePostLayout_home-page__1dC9q")).to_contain_text("Array Data Structurelalalla")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
