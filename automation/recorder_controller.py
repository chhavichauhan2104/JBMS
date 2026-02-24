# recorder/recorder_controller.py

import os
import subprocess
import sys
from urllib.parse import urlparse

from PyQt6.QtWidgets import QMessageBox, QInputDialog
from PyQt6.QtCore import QTimer

from services.jira_service import JiraService
from automation.script_generator import generate_structured_script, extract_actions
from automation.semantic_extractor import SemanticExtractor
from services.llm_service import LLMService
from ui.bug_creation_dialog import BugCreationDialog
from ui.loading_dialog import LoadingDialog
from ui.select_issue_dialog import SelectIssueDialog

from automation.codegen_runner import CodegenWorker
from automation.llm_parser import LLMParser


class PlaywrightRecorder:

    def __init__(self, project_key, base_url):
        self.project_key = project_key
        self.base_url = base_url

        self.jira = JiraService(base_url)
        self.llm = LLMService(model=os.getenv("JBMS_LLM_MODEL", "phi"))

        os.makedirs("bug_scripts", exist_ok=True)

        self.codegen_worker = None
        self.llm_worker = None

    # ==========================================================
    # ENTRY
    # ==========================================================

    def start(self, parent_widget):

        choice = QMessageBox.question(
            parent_widget,
            "Record Bug",
            "Do you want to record for an existing Jira bug?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No |
            QMessageBox.StandardButton.Cancel
        )

        if choice == QMessageBox.StandardButton.Cancel:
            return

        url = self._get_valid_url(parent_widget)
        if not url:
            return

        if choice == QMessageBox.StandardButton.Yes:
            self.record_existing_bug(parent_widget, url)
        else:
            self.record_new_bug(parent_widget, url)

    # ==========================================================
    # URL VALIDATION
    # ==========================================================

    def _get_valid_url(self, parent_widget):

        while True:
            url, ok = QInputDialog.getText(
                parent_widget,
                "JBMS",
                "Enter application URL to record:"
            )

            if not ok:
                return None

            url = url.strip()

            if not url:
                QMessageBox.warning(parent_widget, "Input Required", "Please enter a URL.")
                continue

            parsed = urlparse(url)

            if not parsed.scheme or not parsed.netloc:
                QMessageBox.warning(parent_widget, "Invalid URL", "Enter a valid URL.")
                continue

            if parsed.scheme not in ["http", "https"]:
                QMessageBox.warning(parent_widget, "Invalid URL", "URL must start with http/https.")
                continue

            return url

    # ==========================================================
    # EXISTING BUG
    # ==========================================================

    def record_existing_bug(self, parent_widget, url):

        issues = self.jira.get_project_issues(self.project_key)

        if not issues:
            QMessageBox.warning(parent_widget, "No Issues", "No Jira issues found.")
            return

        issue_keys = [issue["key"] for issue in issues]

        dialog = SelectIssueDialog(issue_keys, parent_widget)
        if not dialog.exec():
            return

        issue_key = dialog.get_selected_issue()
        self.current_issue_key = issue_key
        safe_key = issue_key.replace("-", "_")

        project_folder = os.path.join("bug_scripts", self.project_key)
        os.makedirs(project_folder, exist_ok=True)

        final_file = os.path.join(project_folder, f"test_{safe_key}.py")
        temp_file = f"temp_codegen_{safe_key}.py"

        if os.path.exists(final_file):
            overwrite = QMessageBox.question(
                parent_widget,
                "Script Exists",
                f"Script for {issue_key} exists. Overwrite?",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No
            )

            if overwrite == QMessageBox.StandardButton.No:
                return

        self.run_codegen(parent_widget, url, temp_file, new_bug=False)

    # ==========================================================
    # NEW BUG
    # ==========================================================

    def record_new_bug(self, parent_widget, url):
        temp_file = "temp_codegen.py"
        self.run_codegen(parent_widget, url, temp_file, new_bug=True)

    # ==========================================================
    # CODEGEN
    # ==========================================================

    def run_codegen(self, parent_widget, url, output_file, new_bug=False):

        self.codegen_loading = LoadingDialog(
            "Recording via Playwright...",
            parent_widget,
            show_cancel=False
        )
        
        # Make dialog compact (small but readable)
        self.codegen_loading.setFixedSize(300, 120)
        
        self.codegen_loading.show()

        self.codegen_worker = CodegenWorker(url, output_file)

        self.codegen_worker.finished.connect(
            lambda path: self._on_codegen_finished(
                parent_widget, path, new_bug
            )
        )

        self.codegen_worker.error.connect(
            lambda err: self._on_codegen_error(parent_widget, err)
        )

        self.codegen_worker.start()

    def _on_codegen_finished(self, parent_widget, file_path, new_bug):

        self.codegen_loading.close()

        if not os.path.exists(file_path):
            QMessageBox.warning(parent_widget, "Recording Failed", "No actions recorded.")
            return

        if new_bug:
            self.start_llm_flow(parent_widget, file_path)
        else:
            issue_key = self.current_issue_key
            safe_key = issue_key.replace("-", "_")

            project_folder = os.path.join("bug_scripts", self.project_key)
            os.makedirs(project_folder, exist_ok=True)

            final_script = os.path.join(project_folder, f"test_{safe_key}.py")

            # 🔥 Transform temp file into structured pytest file
            generate_structured_script(file_path, final_script)

            # Remove temp file
            if os.path.exists(file_path):
                os.remove(file_path)

            folder_path = os.path.abspath(project_folder)

            msg = QMessageBox(parent_widget)
            msg.setWindowTitle("Success")
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setText("Bug Script Created Successfully!")

            msg.setInformativeText(
                f"Bug ID: {issue_key}\n"
                f"Script Name: test_{safe_key}.py"
            )

            open_btn = msg.addButton("Open Script Folder", QMessageBox.ButtonRole.ActionRole)
            ok_btn = msg.addButton(QMessageBox.StandardButton.Ok)

            msg.exec()

            if msg.clickedButton() == open_btn:
                if sys.platform == "win32":
                    os.startfile(folder_path)
                elif sys.platform == "darwin":
                    subprocess.run(["open", folder_path])
                else:
                    subprocess.run(["xdg-open", folder_path])
    
    def _on_codegen_error(self, parent_widget, error):
        self.codegen_loading.close()
        QMessageBox.critical(parent_widget, "Error", error)

    def _cancel_codegen(self, parent_widget):
        if self.codegen_worker:
            self.codegen_worker.stop()
        self.codegen_loading.close()
        QMessageBox.information(parent_widget, "Cancelled", "Recording cancelled.")

    # ==========================================================
    # LLM FLOW
    # ==========================================================

    def start_llm_flow(self, parent_widget, temp_record_file):

        raw_actions = extract_actions(temp_record_file)
        actions_text = SemanticExtractor.extract(raw_actions)

        self.llm_loading = LoadingDialog(
            "Generating Bug Description via AI...",
            parent_widget,
            show_cancel=False
        )
        
        # Make dialog compact
        self.llm_loading.setFixedSize(320, 120)

        self.llm_loading.show()

        from .codegen_runner import CodegenWorker  # lazy safety
        from PyQt6.QtCore import QThread, pyqtSignal

        class LLMWorker(QThread):
            finished = pyqtSignal(str)

            def __init__(self, llm_service, actions):
                super().__init__()
                self.llm_service = llm_service
                self.actions = actions
                self._running = True

            def stop(self):
                self._running = False

            def run(self):
                if not self._running:
                    return
                try:
                    result = self.llm_service.generate_bug_content(self.actions)
                    self.finished.emit(result or "")
                except Exception:
                    self.finished.emit("")

        self.llm_worker = LLMWorker(self.llm, actions_text)

        self.llm_worker.finished.connect(
            lambda output: self._on_llm_finished(
                parent_widget, output, actions_text, temp_record_file
            )
        )

        self.llm_worker.start()

    def _on_llm_finished(self, parent_widget, ai_output, actions_text, temp_file):

        self.llm_loading.close()

        summary, steps = LLMParser.parse(ai_output, actions_text)

        dialog = BugCreationDialog(
            self.project_key,
            summary,
            steps,
            self.jira,
            parent_widget
        )

        if dialog.exec():

            form_data = dialog.get_form_data()

            issue_key = self.jira.create_bug_full(
                project_key=self.project_key,
                form_data=form_data
            )

            if issue_key:
                project_folder = os.path.join("bug_scripts", self.project_key)
                os.makedirs(project_folder, exist_ok=True)

                final_script = os.path.join(project_folder, f"test_{issue_key}.py")
                generate_structured_script(temp_file, final_script)

                script_name = f"test_{issue_key}.py"
                folder_path = os.path.abspath("bug_scripts")

                msg = QMessageBox(parent_widget)
                msg.setWindowTitle("Success")
                msg.setIcon(QMessageBox.Icon.Information)
                msg.setText("Jira Bug Created Successfully!")

                msg.setInformativeText(
                    f"Bug ID: {issue_key}\n"
                    f"Script Name: {script_name}"
                )

                open_btn = msg.addButton("Open Script Folder", QMessageBox.ButtonRole.ActionRole)
                ok_btn = msg.addButton(QMessageBox.StandardButton.Ok)

                msg.exec()

                if msg.clickedButton() == open_btn:
                    if sys.platform == "win32":
                        os.startfile(folder_path)
                    elif sys.platform == "darwin":
                        subprocess.run(["open", folder_path])
                    else:
                        subprocess.run(["xdg-open", folder_path])

                if os.path.exists(temp_file):
                    os.remove(temp_file)

    def _cancel_llm(self, parent_widget):
        if self.llm_worker:
            self.llm_worker.stop()
        self.llm_loading.close()
        QMessageBox.information(parent_widget, "JBMS", "AI generation cancelled.")