import re


class SemanticExtractor:

    @staticmethod
    def extract(actions_text):
        """
        Convert Playwright automation actions into
        structured human-readable semantic steps.
        """

        semantic_lines = []

        for line in actions_text.split("\n"):
            line = line.strip()

            if not line:
                continue

            # ----------------------------
            # Navigate
            # ----------------------------
            if "page.goto" in line:
                match = re.search(r'page\.goto\("([^"]+)"', line)
                if match:
                    url = match.group(1)
                    semantic_lines.append(f"User navigates to {url}.")
                continue

            # ----------------------------
            # Click / Double Click
            # ----------------------------
            if ".click(" in line or ".dblclick(" in line:
                locator_match = re.search(r'get_by_\w+\("([^"]+)"\)', line)

                if locator_match:
                    element = locator_match.group(1)
                    semantic_lines.append(f"User clicks on '{element}'.")
                else:
                    semantic_lines.append("User clicks on a page element.")
                continue

            # ----------------------------
            # Fill / Enter Text
            # ----------------------------
            if ".fill(" in line:
                value_match = re.search(r'\.fill\("([^"]+)"\)', line)
                locator_match = re.search(r'get_by_\w+\("([^"]+)"\)', line)

                if value_match:
                    value = value_match.group(1)

                    if locator_match:
                        field = locator_match.group(1)
                        semantic_lines.append(
                            f"User enters '{value}' into '{field}'."
                        )
                    else:
                        semantic_lines.append(
                            f"User enters '{value}' into a field."
                        )
                continue

            # ----------------------------
            # Select Option
            # ----------------------------
            if ".select_option(" in line:
                semantic_lines.append("User selects an option from dropdown.")
                continue

            # ----------------------------
            # Check / Uncheck
            # ----------------------------
            if ".check(" in line:
                semantic_lines.append("User checks a checkbox.")
                continue

            if ".uncheck(" in line:
                semantic_lines.append("User unchecks a checkbox.")
                continue

            # ----------------------------
            # Press Key
            # ----------------------------
            if ".press(" in line:
                key_match = re.search(r'\.press\("([^"]+)"\)', line)
                if key_match:
                    semantic_lines.append(
                        f"User presses '{key_match.group(1)}' key."
                    )
                continue

            # ----------------------------
            # Expect Text Assertion
            # ----------------------------
            if "expect" in line and "to_contain_text" in line:
                match = re.search(r'to_contain_text\("([^"]+)"\)', line)
                if match:
                    semantic_lines.append(
                        f"System should display '{match.group(1)}'."
                    )
                else:
                    semantic_lines.append("System should display expected text.")
                continue

            # ----------------------------
            # Fallback
            # ----------------------------
            if "page." in line:
                semantic_lines.append("User performs an interaction.")

        return "\n".join(semantic_lines)