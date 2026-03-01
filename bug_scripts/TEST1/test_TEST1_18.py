
from playwright.sync_api import expect


def test_TEST1_18(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://www.geeksforgeeks.org/")
            page.get_by_role("textbox", name="Search...").click()
            page.get_by_role("textbox", name="Search...").fill("dsa")
            page.get_by_role("textbox", name="Search...").press("Enter")
            expect(page.locator("#data-mode")).to_contain_text("DSA Learning Experience - GeeksforGeeks")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
