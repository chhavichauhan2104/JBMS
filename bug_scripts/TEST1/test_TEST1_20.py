
from playwright.sync_api import expect


def test_TEST1_20(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://www.geeksforgeeks.org/")
            page.get_by_role("textbox", name="Search...").click()
            page.get_by_role("textbox", name="Search...").fill("trees")
            page.get_by_role("textbox", name="Search...").press("Enter")
            page.get_by_role("link", name="How do decision trees work").click()
            expect(page.locator("h1")).to_contain_text("How do decision trees work with unbalanced datasets?")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
