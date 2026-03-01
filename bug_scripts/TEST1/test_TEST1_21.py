
from playwright.sync_api import expect


def test_TEST1_21(page):

    # --- AUTO-GENERATED START ---
            page.goto("https://www.geeksforgeeks.org/")
            page.get_by_role("textbox", name="Search...").click()
            page.get_by_role("textbox", name="Search...").fill("yolo")
            page.get_by_role("textbox", name="Search...").press("Enter")
            expect(page.locator("#data-mode")).to_contain_text("YOLO : You Only Look Once - Real Time Object Detection")
            page.get_by_role("link", name="YOLO : You Only Look Once -").click()
            expect(page.locator("h1")).to_contain_text("YOLO : You Only Look Once - Real Time Object Detectionjsdgbcg")
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---

    # --- USER ASSERTIONS END ---
