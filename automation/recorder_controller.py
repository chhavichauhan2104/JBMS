import os
import subprocess
import sys
from urllib.parse import urlparse

from PyQt6.QtWidgets import (
    QMessageBox, QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QLineEdit, QWidget
)
from PyQt6.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QPalette, QColor

from services.jira_service import JiraService
from automation.script_generator import generate_structured_script, extract_actions
from automation.semantic_extractor import SemanticExtractor
from services.llm_service import LLMService
from ui.dialogs.bug_creation_dialog import BugCreationDialog
from ui.dialogs.loading_dialog import LoadingDialog
from ui.dialogs.select_issue_dialog import SelectIssueDialog
from core.activity_log import add_activity, TYPE_BUG_RECORD, STATUS_CREATED

from automation.codegen_runner import CodegenWorker
from automation.llm_parser import LLMParser

# Reusable custom dialogs

def _base_dialog(parent, width=400):
    """Creates a frameless dialog with the standard dark styling."""
    dlg = QDialog(parent)
    dlg.setWindowTitle("")
    dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
    dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
    dlg.setFixedWidth(width)
    dlg.setAutoFillBackground(True)
    pal = dlg.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor("#0d0d12"))
    dlg.setPalette(pal)
    dlg.setStyleSheet("""
        QDialog { background-color: #0d0d12; border: 1px solid #252535; }
        QFrame  { background-color: #0d0d12; }
        QLabel  { background: transparent; }
    """)
    return dlg

def _accent_bar():
    bar = QFrame()
    bar.setFixedHeight(3)
    bar.setStyleSheet("""
        QFrame {
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0 #0d0d12, stop:0.2 #4cc2ff,
                stop:0.5 #7f9fff, stop:0.8 #4cc2ff, stop:1 #0d0d12
            ); border: none;
        }
    """)
    return bar

def _badge_bar(text):
    bar = QFrame()
    bar.setFixedHeight(38)
    bar.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    layout = QHBoxLayout(bar)
    layout.setContentsMargins(20, 0, 20, 0)
    lbl = QLabel(text)
    lbl.setStyleSheet("""
        QLabel {
            color: #2a2a48; font-size: 8px; font-weight: 700;
            letter-spacing: 3px; font-family: 'Segoe UI', sans-serif;
            background: transparent;
        }
    """)
    layout.addWidget(lbl, 0, Qt.AlignmentFlag.AlignVCenter)
    return bar

def _separator():
    sep = QFrame()
    sep.setFixedHeight(1)
    sep.setStyleSheet("QFrame { background-color: #16161e; border: none; }")
    return sep

def _footer_separator():
    sep = QFrame()
    sep.setFixedHeight(1)
    sep.setStyleSheet("QFrame { background-color: #111120; border: none; }")
    return sep

def _primary_btn(text):
    btn = QPushButton(text)
    btn.setFixedHeight(32)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet("""
        QPushButton {
            background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                stop:0 #1a3a5c, stop:1 #1a2a4c);
            border: 1px solid #2a4a7c; border-radius: 6px;
            padding: 0 20px; font-size: 11px;
            font-family: 'Segoe UI', sans-serif; font-weight: 600;
            color: #4cc2ff; letter-spacing: 0.8px; min-width: 80px;
        }
        QPushButton:hover {
            background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                stop:0 #1e4a74, stop:1 #1e3a64);
            border-color: #4cc2ff; color: #7fd8ff;
        }
        QPushButton:pressed { background-color: #0e1e30; }
    """)
    return btn

def _ghost_btn(text):
    btn = QPushButton(text)
    btn.setFixedHeight(32)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet("""
        QPushButton {
            background-color: #111118; border: 1px solid #1e1e30;
            border-radius: 6px; padding: 0 18px; font-size: 11px;
            font-family: 'Segoe UI', sans-serif; color: #8888aa;
            letter-spacing: 0.5px; min-width: 80px;
        }
        QPushButton:hover {
            background-color: #141422; border-color: #4cc2ff; color: #4cc2ff;
        }
        QPushButton:pressed { background-color: #0e0e1c; }
    """)
    return btn

def show_info_dialog(parent, badge_text, heading, detail, extra_btn_text=None):
    """
    Shows a styled info dialog. Returns True if extra_btn was clicked, False otherwise.
    """
    dlg = _base_dialog(parent, width=420)
    root = QVBoxLayout(dlg)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    root.addWidget(_accent_bar())
    root.addWidget(_badge_bar(badge_text))
    root.addWidget(_separator())

    body = QFrame()
    body.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    body_layout = QVBoxLayout(body)
    body_layout.setContentsMargins(26, 18, 26, 6)
    body_layout.setSpacing(0)

    # Icon + heading row
    icon_row = QHBoxLayout()
    icon_row.setSpacing(12)

    icon_lbl = QLabel("✓")
    icon_lbl.setFixedSize(38, 38)
    icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    icon_lbl.setStyleSheet("""
        QLabel {
            color: #3de89a; font-size: 18px; font-weight: 700;
            background-color: rgba(61,232,154,0.08);
            border: 1px solid rgba(61,232,154,0.25);
            border-radius: 19px;
        }
    """)

    heading_lbl = QLabel(heading)
    heading_lbl.setStyleSheet("""
        QLabel {
            color: #e8e8f0; font-size: 14px; font-weight: 400;
            font-family: 'Segoe UI', sans-serif; background: transparent;
        }
    """)

    icon_row.addWidget(icon_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
    icon_row.addWidget(heading_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
    icon_row.addStretch()
    body_layout.addLayout(icon_row)

    body_layout.addSpacing(14)

    # Detail box
    detail_box = QFrame()
    detail_box.setStyleSheet("""
        QFrame {
            background-color: #0a0a14;
            border: 1px solid #1a1a2e;
            border-radius: 7px;
        }
    """)
    detail_box_layout = QVBoxLayout(detail_box)
    detail_box_layout.setContentsMargins(14, 12, 14, 12)
    detail_box_layout.setSpacing(6)

    for line in detail.split("\n"):
        if not line.strip():
            continue
        if ":" in line:
            key, _, val = line.partition(":")
            row = QHBoxLayout()
            row.setSpacing(8)
            k_lbl = QLabel(key.strip().upper())
            k_lbl.setStyleSheet("""
                QLabel {
                    color: #2a2a45; font-size: 9px; font-weight: 700;
                    letter-spacing: 1.5px; font-family: 'Segoe UI', sans-serif;
                    background: transparent; min-width: 90px;
                }
            """)
            v_lbl = QLabel(val.strip())
            v_lbl.setStyleSheet("""
                QLabel {
                    color: #4c6aaa; font-size: 11px;
                    font-family: 'Courier New', monospace;
                    background: transparent; letter-spacing: 0.3px;
                }
            """)
            v_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            row.addWidget(k_lbl)
            row.addWidget(v_lbl)
            row.addStretch()
            detail_box_layout.addLayout(row)
        else:
            plain = QLabel(line.strip())
            plain.setStyleSheet("""
                QLabel {
                    color: #6666aa; font-size: 11px;
                    font-family: 'Segoe UI', sans-serif;
                    background: transparent;
                }
            """)
            detail_box_layout.addWidget(plain)

    body_layout.addWidget(detail_box)
    body_layout.addSpacing(18)

    root.addWidget(body)
    root.addWidget(_footer_separator())
    root.addSpacing(14)

    # Buttons
    btn_frame = QFrame()
    btn_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    btn_row = QHBoxLayout(btn_frame)
    btn_row.setContentsMargins(24, 0, 24, 0)
    btn_row.setSpacing(10)
    btn_row.addStretch()

    extra_clicked = [False]

    if extra_btn_text:
        extra_btn = _ghost_btn(f"⊞   {extra_btn_text}")
        extra_btn.clicked.connect(lambda: (extra_clicked.__setitem__(0, True), dlg.accept()))
        btn_row.addWidget(extra_btn)

    ok_btn = _primary_btn("OK")
    ok_btn.clicked.connect(dlg.accept)
    btn_row.addWidget(ok_btn)
    btn_row.addStretch()

    root.addWidget(btn_frame)
    root.addSpacing(16)

    dlg.adjustSize()
    dlg.exec()
    return extra_clicked[0]

def show_question_dialog(parent, badge_text, heading, question):
    """
    Shows a styled Yes/No/Cancel question dialog.
    Returns QMessageBox.StandardButton.Yes / No / Cancel
    """
    dlg = _base_dialog(parent, width=400)
    root = QVBoxLayout(dlg)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    root.addWidget(_accent_bar())
    root.addWidget(_badge_bar(badge_text))
    root.addWidget(_separator())

    body = QFrame()
    body.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    body_layout = QVBoxLayout(body)
    body_layout.setContentsMargins(26, 18, 26, 18)
    body_layout.setSpacing(8)

    q_lbl = QLabel(question)
    q_lbl.setWordWrap(True)
    q_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    q_lbl.setStyleSheet("""
        QLabel {
            color: #9090b8; font-size: 12px; font-weight: 400;
            font-family: 'Segoe UI', sans-serif; background: transparent;
            letter-spacing: 0.2px;
        }
    """)
    body_layout.addWidget(q_lbl)

    root.addWidget(body)
    root.addWidget(_footer_separator())
    root.addSpacing(14)

    btn_frame = QFrame()
    btn_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    btn_row = QHBoxLayout(btn_frame)
    btn_row.setContentsMargins(24, 0, 24, 0)
    btn_row.setSpacing(10)
    btn_row.addStretch()

    result = [QMessageBox.StandardButton.Cancel]

    yes_btn = _primary_btn("Yes")
    no_btn = _ghost_btn("No")

    cancel_btn = QPushButton("Cancel")
    cancel_btn.setFixedHeight(32)
    cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    cancel_btn.setStyleSheet("""
        QPushButton {
            background: transparent; border: none;
            font-size: 10px; font-family: 'Segoe UI', sans-serif;
            color: #252540; padding: 0 8px; letter-spacing: 0.5px;
        }
        QPushButton:hover { color: #555570; }
    """)

    yes_btn.clicked.connect(lambda: (result.__setitem__(0, QMessageBox.StandardButton.Yes), dlg.accept()))
    no_btn.clicked.connect(lambda: (result.__setitem__(0, QMessageBox.StandardButton.No), dlg.accept()))
    cancel_btn.clicked.connect(dlg.reject)

    btn_row.addWidget(cancel_btn)
    btn_row.addWidget(no_btn)
    btn_row.addWidget(yes_btn)
    btn_row.addStretch()

    root.addWidget(btn_frame)
    root.addSpacing(16)

    dlg.adjustSize()
    dlg.exec()
    return result[0]

def show_warning_dialog(parent, badge_text, message):
    """Simple styled warning dialog."""
    dlg = _base_dialog(parent, width=380)
    root = QVBoxLayout(dlg)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    root.addWidget(_accent_bar())

    # Red-tinted accent for warning
    warn_bar = QFrame()
    warn_bar.setFixedHeight(3)
    warn_bar.setStyleSheet("""
        QFrame {
            background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                stop:0 #0d0d12, stop:0.3 #ff5f72, stop:0.7 #ff5f72, stop:1 #0d0d12);
            border: none;
        }
    """)

    root.addWidget(_badge_bar(badge_text))
    root.addWidget(_separator())

    body = QFrame()
    body.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    body_layout = QVBoxLayout(body)
    body_layout.setContentsMargins(26, 18, 26, 18)

    icon_row = QHBoxLayout()
    icon_row.setSpacing(12)

    warn_icon = QLabel("⚠")
    warn_icon.setFixedSize(34, 34)
    warn_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
    warn_icon.setStyleSheet("""
        QLabel {
            color: #ff5f72; font-size: 16px;
            background-color: rgba(255,95,114,0.08);
            border: 1px solid rgba(255,95,114,0.25);
            border-radius: 17px;
        }
    """)

    msg_lbl = QLabel(message)
    msg_lbl.setWordWrap(True)
    msg_lbl.setStyleSheet("""
        QLabel {
            color: #9090b8; font-size: 11px;
            font-family: 'Segoe UI', sans-serif; background: transparent;
        }
    """)

    icon_row.addWidget(warn_icon, 0, Qt.AlignmentFlag.AlignVCenter)
    icon_row.addWidget(msg_lbl, 1, Qt.AlignmentFlag.AlignVCenter)
    body_layout.addLayout(icon_row)

    root.addWidget(body)
    root.addWidget(_footer_separator())
    root.addSpacing(14)

    btn_frame = QFrame()
    btn_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    btn_row = QHBoxLayout(btn_frame)
    btn_row.setContentsMargins(24, 0, 24, 0)
    btn_row.addStretch()
    ok_btn = _primary_btn("OK")
    ok_btn.clicked.connect(dlg.accept)
    btn_row.addWidget(ok_btn)
    btn_row.addStretch()

    root.addWidget(btn_frame)
    root.addSpacing(16)

    dlg.adjustSize()
    dlg.exec()

def show_url_input_dialog(parent):
    """Styled URL input dialog. Returns (url_string, ok_bool)."""
    dlg = _base_dialog(parent, width=400)
    root = QVBoxLayout(dlg)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    root.addWidget(_accent_bar())
    root.addWidget(_badge_bar("◈  RECORD BUG"))
    root.addWidget(_separator())

    body = QFrame()
    body.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    body_layout = QVBoxLayout(body)
    body_layout.setContentsMargins(26, 18, 26, 18)
    body_layout.setSpacing(8)

    heading = QLabel("Enter Application URL")
    heading.setStyleSheet("""
        QLabel {
            color: #e8e8f0; font-size: 16px; font-weight: 300;
            font-family: 'Segoe UI Light', 'Segoe UI', sans-serif;
            background: transparent;
        }
    """)
    sub = QLabel("The browser will open and begin recording your actions")
    sub.setStyleSheet("""
        QLabel {
            color: #333355; font-size: 10px;
            font-family: 'Segoe UI', sans-serif; background: transparent;
        }
    """)
    body_layout.addWidget(heading)
    body_layout.addWidget(sub)
    body_layout.addSpacing(6)

    url_input = QLineEdit()
    url_input.setPlaceholderText("https://your-app.com")
    url_input.setFixedHeight(34)
    url_input.setStyleSheet("""
        QLineEdit {
            background-color: #0a0a14; border: 1px solid #1a1a2e;
            border-radius: 7px; padding: 0 12px;
            font-size: 11px; font-family: 'Courier New', monospace;
            color: #8888bb; letter-spacing: 0.3px;
        }
        QLineEdit:focus { border-color: #2a4a7c; color: #b0b0cc; }
    """)
    body_layout.addWidget(url_input)

    root.addWidget(body)
    root.addWidget(_footer_separator())
    root.addSpacing(14)

    btn_frame = QFrame()
    btn_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
    btn_row = QHBoxLayout(btn_frame)
    btn_row.setContentsMargins(24, 0, 24, 0)
    btn_row.setSpacing(10)
    btn_row.addStretch()

    ok_result = [False]

    cancel_btn = _ghost_btn("Cancel")
    cancel_btn.clicked.connect(dlg.reject)

    ok_btn = _primary_btn("Start Recording")
    ok_btn.clicked.connect(lambda: (ok_result.__setitem__(0, True), dlg.accept()))

    btn_row.addWidget(cancel_btn)
    btn_row.addWidget(ok_btn)
    btn_row.addStretch()

    root.addWidget(btn_frame)
    root.addSpacing(16)

    url_input.returnPressed.connect(ok_btn.click)

    dlg.adjustSize()
    dlg.exec()

    return url_input.text().strip(), ok_result[0]

# PlaywrightRecorder

class PlaywrightRecorder:

    def __init__(self, project_key, base_url):
        self.project_key = project_key
        self.base_url = base_url
        self._on_complete = None   # optional callback set by caller

        self.jira = JiraService(base_url)
        self.llm = LLMService(model=os.getenv("JBMS_LLM_MODEL", "phi"))

        os.makedirs("bug_scripts", exist_ok=True)

        self.codegen_worker = None
        self.llm_worker = None

    # ENTRY

    def start(self, parent_widget):
        choice = show_question_dialog(
            parent_widget,
            "◈  RECORD BUG",
            "Record Bug",
            "Do you want to record for an existing Jira bug?"
        )

        if choice == QMessageBox.StandardButton.Cancel:
            return

        if choice == QMessageBox.StandardButton.Yes:
            # Existing bug → first select issue
            self.record_existing_bug(parent_widget)

        else:
            # New bug → ask URL first
            url = self._get_valid_url(parent_widget)
            if not url:
                return
            self.record_new_bug(parent_widget, url)            
    # URL VALIDATION

    def _get_valid_url(self, parent_widget):
        while True:
            url, ok = show_url_input_dialog(parent_widget)

            if not ok:
                return None

            if not url:
                show_warning_dialog(parent_widget, "◈  INPUT REQUIRED", "Please enter a URL.")
                continue

            parsed = urlparse(url)

            if not parsed.scheme or not parsed.netloc:
                show_warning_dialog(parent_widget, "◈  INVALID URL", "Enter a valid URL (e.g. https://...).")
                continue

            if parsed.scheme not in ["http", "https"]:
                show_warning_dialog(parent_widget, "◈  INVALID URL", "URL must start with http:// or https://")
                continue

            return url

    # EXISTING BUG

    def record_existing_bug(self, parent_widget):
        issues = self.jira.get_project_issues(self.project_key)

        if not issues:
            show_warning_dialog(parent_widget, "◈  NO ISSUES", "No Jira issues found for this project.")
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
            overwrite = show_question_dialog(
                parent_widget,
                "◈  SCRIPT EXISTS",
                "Script Already Exists",
                f"A script for {issue_key} already exists.\nDo you want to overwrite it?"
            )

            if overwrite == QMessageBox.StandardButton.No:
                return
            if overwrite == QMessageBox.StandardButton.Cancel:
                return

        # Ask URL AFTER selecting issue
        url = self._get_valid_url(parent_widget)
        if not url:
            return

        self.run_codegen(parent_widget, url, temp_file, new_bug=False)

    # NEW BUG

    def record_new_bug(self, parent_widget, url):
        temp_file = "temp_codegen.py"
        self.run_codegen(parent_widget, url, temp_file, new_bug=True)

    # CODEGEN

    def run_codegen(self, parent_widget, url, output_file, new_bug=False):
        self.codegen_loading = LoadingDialog(
            "Recording via Playwright...",
            parent_widget,
            show_cancel=False
        )
        self.codegen_loading.show()

        self.codegen_worker = CodegenWorker(url, output_file)

        self.codegen_worker.finished.connect(
            lambda path: self._on_codegen_finished(parent_widget, path, new_bug)
        )
        self.codegen_worker.error.connect(
            lambda err: self._on_codegen_error(parent_widget, err)
        )
        self.codegen_worker.start()

    def _on_codegen_finished(self, parent_widget, file_path, new_bug):
        self.codegen_loading.close()

        if not os.path.exists(file_path):
            show_warning_dialog(parent_widget, "◈  RECORDING FAILED", "No actions were recorded.")
            return

        if new_bug:
            self.start_llm_flow(parent_widget, file_path)
        else:
            issue_key = self.current_issue_key
            safe_key = issue_key.replace("-", "_")

            project_folder = os.path.join("bug_scripts", self.project_key)
            os.makedirs(project_folder, exist_ok=True)

            final_script = os.path.join(project_folder, f"test_{safe_key}.py")
            generate_structured_script(file_path, final_script)

            if os.path.exists(file_path):
                os.remove(file_path)

            folder_path = os.path.abspath(project_folder)
            detail = f"Bug ID: {issue_key}\nScript Name: test_{safe_key}.py"

            open_folder = show_info_dialog(
                parent_widget,
                "◈  SCRIPT CREATED",
                "Bug Script Created Successfully!",
                detail,
                extra_btn_text="Open Script Folder"
            )

            if open_folder:
                self._open_folder(folder_path)

    def _on_codegen_error(self, parent_widget, error):
        self.codegen_loading.close()
        show_warning_dialog(parent_widget, "◈  ERROR", error)

    def _cancel_codegen(self, parent_widget):
        if self.codegen_worker:
            self.codegen_worker.stop()
        self.codegen_loading.close()
        show_warning_dialog(parent_widget, "◈  CANCELLED", "Recording was cancelled.")

    # LLM FLOW

    def start_llm_flow(self, parent_widget, temp_record_file):
        raw_actions = extract_actions(temp_record_file)
        actions_text = SemanticExtractor.extract(raw_actions)

        self.llm_loading = LoadingDialog(
            "Generating Bug Description via AI...",
            parent_widget,
            show_cancel=False
        )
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
        
    class BugCreateWorker(QThread):
        finished = pyqtSignal(object, object)  # issue_key, error

        def __init__(self, jira, project_key, form_data):
            super().__init__()
            self.jira = jira
            self.project_key = project_key
            self.form_data = form_data

        def run(self):
            try:
                issue_key = self.jira.create_bug_full(
                    project_key=self.project_key,
                    form_data=self.form_data
                )
                self.finished.emit(issue_key, None)
            except Exception as e:
                self.finished.emit(None, str(e))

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

        if not dialog.exec():
            return

        form_data = dialog.get_form_data()

        # 🔹 SHOW LOADING SCREEN
        self.create_loading = LoadingDialog(
            "Creating Jira Bug...",
            parent_widget,
            show_cancel=False
        )
        self.create_loading.show()

        # 🔹 START WORKER THREAD
        self.bug_worker = self.BugCreateWorker(
            self.jira,
            self.project_key,
            form_data
        )

        self.bug_worker.finished.connect(
            lambda issue_key, error:
            self._on_bug_created(
                parent_widget,
                issue_key,
                error,
                temp_file
            )
        )

        self.bug_worker.start()
    
    def _on_bug_created(self, parent_widget, issue_key, error, temp_file):
        self.create_loading.close()

        if error:
            show_warning_dialog(
                parent_widget,
                "◈  ERROR",
                f"Failed to create Jira bug.\n\n{error}"
            )
            return

        if not issue_key:
            show_warning_dialog(
                parent_widget,
                "◈  ERROR",
                "Bug creation failed. No issue key returned."
            )
            return

        project_folder = os.path.join("bug_scripts", self.project_key)
        os.makedirs(project_folder, exist_ok=True)

        final_script = os.path.join(project_folder, f"test_{issue_key}.py")
        generate_structured_script(temp_file, final_script)

        script_name = f"test_{issue_key}.py"
        folder_path = os.path.abspath("bug_scripts")

        detail = f"Bug ID: {issue_key}\nScript Name: {script_name}"

        # ── Record activity ───────────────────────────────────
        add_activity(
            activity_type=TYPE_BUG_RECORD,
            status=STATUS_CREATED,
            project_key=self.project_key,
            issue_key=issue_key,
            details=f"Bug created — {script_name}",
        )
        if callable(self._on_complete):
            self._on_complete()

        open_folder = show_info_dialog(
            parent_widget,
            "◈  BUG CREATED",
            "Jira Bug Created Successfully!",
            detail,
            extra_btn_text="Open Script Folder"
        )

        if open_folder:
            self._open_folder(folder_path)

        if os.path.exists(temp_file):
            os.remove(temp_file)

    def _cancel_llm(self, parent_widget):
        if self.llm_worker:
            self.llm_worker.stop()
        self.llm_loading.close()
        show_warning_dialog(parent_widget, "◈  CANCELLED", "AI generation was cancelled.")

    def _open_folder(self, folder_path):
        if sys.platform == "win32":
            os.startfile(folder_path)
        elif sys.platform == "darwin":
            subprocess.run(["open", folder_path])
        else:
            subprocess.run(["xdg-open", folder_path])