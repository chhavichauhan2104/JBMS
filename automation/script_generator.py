import os
from templates.test_template import TEMPLATE


def extract_actions(recorded_file):
    with open(recorded_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    action_lines = []

    for line in lines:
        stripped = line.strip()

        if "page." in stripped and "page.close" not in stripped:
            action_lines.append(stripped + "\n")

        elif stripped.startswith("expect("):
            action_lines.append(stripped + "\n")

    return "".join(action_lines)


def indent_code(code, spaces=12):
    indentation = " " * spaces
    return "\n".join(
        indentation + line if line.strip() else ""
        for line in code.splitlines()
    )


def make_pytest_safe_filename(output_file):
    directory = os.path.dirname(output_file)
    filename = os.path.basename(output_file)

    name, ext = os.path.splitext(filename)

    name = name.replace("-", "_")

    if not name.startswith("test_"):
        name = f"test_{name}"

    return os.path.join(directory, f"{name}{ext}")


def generate_structured_script(recorded_file, output_file):

    safe_output_file = make_pytest_safe_filename(output_file)

    actions = indent_code(extract_actions(recorded_file), spaces=12)

    user_assertions = ""

    if os.path.exists(safe_output_file):
        with open(safe_output_file, "r", encoding="utf-8") as f:
            content = f.read()

        if (
            "# --- USER ASSERTIONS START ---" in content
            and "# --- USER ASSERTIONS END ---" in content
        ):
            user_assertions = content.split(
                "# --- USER ASSERTIONS START ---"
            )[1].split(
                "# --- USER ASSERTIONS END ---"
            )[0]

    formatted_assertions = indent_code(user_assertions, spaces=12)

    test_name = os.path.basename(safe_output_file)\
        .replace("test_", "")\
        .replace(".py", "")

    final_script = TEMPLATE.format(
        test_name=test_name,
        auto_generated_code=actions,
        user_assertions=formatted_assertions
    )

    directory = os.path.dirname(safe_output_file)
    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(safe_output_file, "w", encoding="utf-8") as f:
        f.write(final_script)

    print(f"Structured script created: {safe_output_file}")

    return safe_output_file