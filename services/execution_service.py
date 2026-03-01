import os
import sys
import subprocess
from datetime import datetime


class ExecutionService:

    @staticmethod
    def run_script(script_path, issue_key):

        os.makedirs("reports/screenshots", exist_ok=True)

        today = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = f"reports/{issue_key}_{today}.html"

        command = [
            sys.executable,
            "-m",
            "pytest",
            script_path,
            "-v",
            f"--html={report_path}",
            "--self-contained-html"
        ]

        try:
            print("Running command:", command)
            print("Current working directory:", os.getcwd())
            print("Script path exists:", os.path.exists(script_path))

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300
            )

            print("\n===== STDOUT =====")
            print(result.stdout)

            print("\n===== STDERR =====")
            print(result.stderr)

            print("\nRETURN CODE:", result.returncode)

            status = result.returncode
            screenshot_path = None

            if status != 0:
                screenshot_path = ExecutionService.capture_failure_screenshot(issue_key)

            return status, report_path, screenshot_path

        except subprocess.TimeoutExpired:
            return 1, "Execution timed out", None

        except Exception as e:
            return 1, str(e), None
    
    @staticmethod
    def capture_failure_screenshot(issue_key):

        screenshot_dir = "reports/screenshots"

        if not os.path.exists(screenshot_dir):
            return None

        files = [
            os.path.join(screenshot_dir, f)
            for f in os.listdir(screenshot_dir)
            if f.endswith(".png")
        ]

        if not files:
            return None

        latest = max(files, key=os.path.getctime)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_name = f"{issue_key}_{timestamp}.png"
        new_path = os.path.join(screenshot_dir, new_name)

        try:
            os.rename(latest, new_path)
            return new_path
        except Exception:
            return latest

    @staticmethod
    def run_regression_suite(project_key, scripts=None, headless=False):

        os.makedirs("reports/screenshots", exist_ok=True)

        today = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = f"reports/{project_key}_regression_{today}.html"

        project_folder = os.path.join("bug_scripts", project_key)

        if not os.path.exists(project_folder):
            return {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "failed_tests": [],
                "report": None,
                "screenshot": None
            }

        command = [
            sys.executable,
            "-m",
            "pytest",
            project_folder,
            "-v",  
            f"--html={report_path}",
            "--self-contained-html"
        ]

        try:
            print("Running regression command:", command)
            print("Regression working directory:", os.getcwd())
            print("Project folder exists:", os.path.exists(project_folder))
            
            # Set execution mode environment variable
            env = os.environ.copy()

            if headless:
                env["HEADLESS"] = "true"
            else:
                env["HEADLESS"] = "false"

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=600,
                env = env
            )

            print("\n===== REGRESSION STDOUT =====")
            print(result.stdout)

            print("\n===== REGRESSION STDERR =====")
            print(result.stderr)

            print("\nRETURN CODE:", result.returncode)

            stdout = result.stdout

            # 🔥 Clean and correct parsing

            collected = 0
            passed_count = 0
            failed_count = 0

            for line in stdout.splitlines():
                # Extract collected count
                if "collected" in line and "items" in line:
                    try:
                        collected = int(line.split("collected")[1].split("items")[0].strip())
                    except:
                        collected = 0

                # Count only real test result lines
                import re

                passed_count = len(re.findall(r"::.*?\sPASSED", stdout))
                failed_count = len(re.findall(r"::.*?\sFAILED", stdout))

            total = collected
            failed_tests = []
            for line in stdout.splitlines():
                if "::" in line and "FAILED" in line:
                    failed_tests.append(line.strip())

            screenshot_path = None
            if failed_count > 0:
                screenshot_path = ExecutionService.capture_failure_screenshot(project_key)

            return {
                "total": total,
                "passed": passed_count,
                "failed": failed_count,
                "failed_tests": failed_tests,
                "report": report_path,
                "screenshot": screenshot_path
            }

        except subprocess.TimeoutExpired:
            return {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "failed_tests": [],
                "report": report_path,
                "screenshot": None,
                "error": "Regression execution timed out"
            }

        except Exception as e:
            return {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "failed_tests": [],
                "report": report_path,
                "screenshot": None,
                "error": str(e)
            }