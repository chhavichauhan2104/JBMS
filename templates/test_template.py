TEMPLATE = """
from playwright.sync_api import expect


def test_{test_name}(page):

    # --- AUTO-GENERATED START ---
{auto_generated_code}
    # --- AUTO-GENERATED END ---

    # --- USER ASSERTIONS START ---
{user_assertions}
    # --- USER ASSERTIONS END ---
"""