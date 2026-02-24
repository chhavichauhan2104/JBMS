import os
from datetime import datetime

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QListWidget, QPushButton, QMessageBox,
    QLineEdit, QHBoxLayout, QFrame, QWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QColor

from ui.review_mode_dialog import ReviewModeDialog
from ui.manual_review_dialog import ManualReviewDialog
from ui.loading_dialog import LoadingDialog

from services.execution_service import ExecutionService
from services.jira_service import JiraService
from core.config_manager import load_config


# ==========================================================
# Worker Thread
# ==========================================================
class ScriptRunnerWorker(QThread):
    finished = pyqtSignal(str, int, str, str)

    def __init__(self, script_path, issue_key):
        super().__init__()
        self.script_path = script_path
        self.issue_key = issue_key

    def run(self):
        try:
            status, report, screenshot = ExecutionService.run_script(
                self.script_path, self.issue_key
            )
        except Exception:
            status, report, screenshot = 1, "", ""

        self.finished.emit(self.issue_key, status, report or "", screenshot or "")
        
class JiraReviewWorker(QThread):
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, jira, issue_key, status, report_path, screenshot_path, project_key):
        super().__init__()
        self.jira = jira
        self.issue_key = issue_key
        self.status = status
        self.report_path = report_path
        self.screenshot_path = screenshot_path
        self.project_key = project_key

    def run(self):
        try:
            execution_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            previous_status = self.jira.get_issue_status(self.issue_key)
            current_state = previous_status.upper()

            if self.status != 0:

                comment = (
                    "❌ Test Case FAILED\n\n"
                    f"🕒 Executed at: {execution_time}\n"
                )

                self.jira.add_comment(self.issue_key, comment)

                if self.screenshot_path and os.path.exists(self.screenshot_path):
                    self.jira.add_attachment(self.issue_key, self.screenshot_path)

                if current_state == "IN REVIEW":
                    self.jira.transition_issue(self.issue_key, "IN PROGRESS")

                elif current_state == "DONE":
                    self.jira.transition_issue(self.issue_key, "REOPENED")

            else:

                if current_state in ["IN PROGRESS", "TO DO"]:
                    self.finished.emit({
                        "warning": True,
                        "message": "Bug must be moved to 'In Review' before automated review."
                    })
                    return

                comment = (
                    "✅ Automation verification PASSED\n\n"
                    f"🕒 Executed at: {execution_time}\n"
                )

                self.jira.add_comment(self.issue_key, comment)

                if current_state == "IN REVIEW":
                    self.jira.transition_issue(self.issue_key, "DONE")

            current_status = self.jira.get_issue_status(self.issue_key)

            self.finished.emit({
                "warning": False,
                "previous_status": previous_status,
                "current_status": current_status
            })

        except Exception as e:
            self.error.emit(str(e))


# ==========================================================
# Custom Result Dialog
# ==========================================================
class AutomationResultDialog(QDialog):
    """Premium-styled result dialog replacing the default QMessageBox."""

    def __init__(self, project_name, issue_key, status, report_path,
                 screenshot_path, previous_status, current_status, parent=None):
        super().__init__(parent)

        self.report_path = report_path
        self.screenshot_path = screenshot_path
        self.status = status
        self._clicked = None

        passed = status == 0
        result_text   = "PASSED" if passed else "FAILED"
        accent        = "#22c55e" if passed else "#ef4444"      # green / red
        accent_dim    = "#166534" if passed else "#7f1d1d"
        accent_glow   = "rgba(34,197,94,0.18)" if passed else "rgba(239,68,68,0.18)"
        status_icon   = "✓" if passed else "✗"

        self.setWindowTitle("Automation Review Completed")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedSize(420, 0)          # height will be set by layout
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setStyleSheet(f"""
            QDialog {{
                background-color: #0c0c0f;
                font-family: 'Segoe UI', sans-serif;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Coloured top bar ──────────────────────────────────────────────
        top_bar = QWidget()
        top_bar.setFixedHeight(4)
        top_bar.setStyleSheet(f"background: qlineargradient("
                              f"x1:0,y1:0,x2:1,y2:0,"
                              f"stop:0 {accent}, stop:1 transparent);")
        root.addWidget(top_bar)

        # ── Body ──────────────────────────────────────────────────────────
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(28, 24, 28, 24)
        body_layout.setSpacing(0)

        # ── Status badge row ──────────────────────────────────────────────
        badge_row = QHBoxLayout()
        badge_row.setSpacing(14)

        # Icon circle
        icon_lbl = QLabel(status_icon)
        icon_lbl.setFixedSize(42, 42)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(f"""
            background-color: {accent_glow};
            border: 1.5px solid {accent};
            border-radius: 21px;
            font-size: 20px;
            color: {accent};
        """)
        badge_row.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        title_lbl = QLabel("Automation Review Completed")
        title_lbl.setStyleSheet(
            "font-size: 13px; font-weight: 700; color: #e8e8f0;"
        )
        title_col.addWidget(title_lbl)

        result_lbl = QLabel(result_text)
        result_lbl.setStyleSheet(
            f"font-size: 11px; font-weight: 600; color: {accent}; letter-spacing: 1.5px;"
        )
        title_col.addWidget(result_lbl)

        badge_row.addLayout(title_col)
        badge_row.addStretch()
        body_layout.addLayout(badge_row)

        body_layout.addSpacing(20)

        # ── Divider ───────────────────────────────────────────────────────
        div1 = QFrame()
        div1.setFixedHeight(1)
        div1.setStyleSheet("background-color: #1c1c24; border: none;")
        body_layout.addWidget(div1)

        body_layout.addSpacing(18)

        # ── Info grid ────────────────────────────────────────────────────
        def info_row(label_text, value_text, value_color="#c8c8d8"):
            row = QHBoxLayout()
            row.setSpacing(0)
            lbl = QLabel(label_text)
            lbl.setFixedWidth(128)
            lbl.setStyleSheet(
                "font-size: 11px; color: #50505e; font-weight: 500;"
            )
            val = QLabel(value_text)
            val.setWordWrap(True)
            val.setStyleSheet(
                f"font-size: 11px; color: {value_color}; font-weight: 500;"
            )
            row.addWidget(lbl)
            row.addWidget(val, 1)
            return row

        report_name     = os.path.basename(report_path) if report_path else "N/A"
        screenshot_name = os.path.basename(screenshot_path) if screenshot_path else "N/A"

        body_layout.addLayout(info_row("Project", project_name, "#a0a0b8"))
        body_layout.addSpacing(10)
        body_layout.addLayout(info_row("Issue Key", issue_key, "#4cc2ff"))
        body_layout.addSpacing(10)
        body_layout.addLayout(info_row("Result", result_text, accent))
        body_layout.addSpacing(16)

        div2 = QFrame()
        div2.setFixedHeight(1)
        div2.setStyleSheet("background-color: #1c1c24; border: none;")
        body_layout.addWidget(div2)
        body_layout.addSpacing(16)

        # Status transition pill row
        trans_row = QHBoxLayout()
        trans_row.setSpacing(10)

        def status_pill(text, bg, fg):
            lbl = QLabel(text)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFixedHeight(22)
            lbl.setStyleSheet(f"""
                background-color: {bg};
                color: {fg};
                border-radius: 11px;
                padding: 0 10px;
                font-size: 11px;
                font-weight: 600;
            """)
            return lbl

        trans_row.addWidget(status_pill(previous_status or "Unknown", "#1e1e2a", "#7070a0"))
        arrow = QLabel("→")
        arrow.setStyleSheet("color: #40404e; font-size: 13px;")
        trans_row.addWidget(arrow)
        trans_row.addWidget(status_pill(current_status or "Unknown", accent_dim, accent))
        trans_row.addStretch()
        body_layout.addLayout(trans_row)

        body_layout.addSpacing(16)

        div3 = QFrame()
        div3.setFixedHeight(1)
        div3.setStyleSheet("background-color: #1c1c24; border: none;")
        body_layout.addWidget(div3)

        body_layout.addSpacing(14)

        # Report row
        body_layout.addLayout(info_row("Report", report_name, "#60a0d8"))
        if status != 0 and screenshot_path:
            body_layout.addSpacing(8)
            body_layout.addLayout(info_row("Screenshot", screenshot_name, "#60a0d8"))

        body_layout.addSpacing(24)

        # ── Button row ────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        def make_btn(label, primary=False):
            btn = QPushButton(label)
            btn.setFixedHeight(34)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if primary:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {accent};
                        border: none;
                        border-radius: 7px;
                        padding: 0 18px;
                        font-size: 12px;
                        font-weight: 600;
                        font-family: 'Segoe UI', sans-serif;
                        color: #0a0a0a;
                    }}
                    QPushButton:hover {{ background-color: {'#4ade80' if passed else '#f87171'}; }}
                    QPushButton:pressed {{ background-color: {'#16a34a' if passed else '#dc2626'}; }}
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #141418;
                        border: 1px solid #2a2a34;
                        border-radius: 7px;
                        padding: 0 18px;
                        font-size: 12px;
                        font-weight: 500;
                        font-family: 'Segoe UI', sans-serif;
                        color: #7070a0;
                    }
                    QPushButton:hover {
                        background-color: #1e1e28;
                        border-color: #3a3a50;
                        color: #a0a0c8;
                    }
                    QPushButton:pressed { background-color: #0e0e14; }
                """)
            return btn

        self.ok_btn = make_btn("OK", primary=True)
        self.report_btn = make_btn("Open Reports Folder")

        btn_row.addWidget(self.report_btn)
        btn_row.addStretch()

        if status != 0 and screenshot_path:
            self.screenshot_btn = make_btn("⊞  Open Screenshots")
            btn_row.addWidget(self.screenshot_btn)
            self.screenshot_btn.clicked.connect(self._open_screenshots)

        btn_row.addWidget(self.ok_btn)

        body_layout.addLayout(btn_row)

        root.addWidget(body)

        self.adjustSize()
        self.setFixedSize(self.width(), self.height())

        # Connections
        self.ok_btn.clicked.connect(self.accept)
        self.report_btn.clicked.connect(self._open_reports)

    def _open_reports(self):
        os.startfile(os.path.abspath("reports"))

    def _open_screenshots(self):
        os.startfile(os.path.abspath("reports/screenshots"))


# ==========================================================
# Dialog
# ==========================================================
class RunScriptDialog(QDialog):

    def __init__(self, project_key, parent=None):
        super().__init__(parent)

        self.project_key = project_key
        self.worker = None

        self.setWindowTitle("Run Bug Script")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedSize(360, 340)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setStyleSheet("QDialog { background-color: #0e0e10; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(0)

        # ── Header ─────────────────────────────────────────────────────────
        title = QLabel(f"Project: {project_key}")
        title.setStyleSheet(
            "font-size: 14px; font-weight: 700; color: #4cc2ff; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(title)

        layout.addSpacing(3)

        subtitle = QLabel("Select a Bug ID to run its Automated Verification Script.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(
            "font-size: 11px; color: #44444e; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(subtitle)

        layout.addSpacing(12)

        # ── Search box ─────────────────────────────────────────────────────
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search bug key...")
        self.search_box.setFixedHeight(30)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background-color: #141416;
                border: 1px solid #222226;
                border-radius: 6px;
                padding: 0px 10px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                color: #d0d0d8;
            }
            QLineEdit:focus { border: 1px solid #3a8ef6; }
        """)
        layout.addWidget(self.search_box)

        layout.addSpacing(8)

        # ── Scrollable list ────────────────────────────────────────────────
        self.script_list = QListWidget()
        self.script_list.setStyleSheet("""
            QListWidget {
                background-color: #141416;
                border: 1px solid #222226;
                border-radius: 7px;
                color: #d0d0d8;
                font-size: 12px;
                font-family: 'Consolas', 'Courier New', monospace;
                outline: none;
            }
            QListWidget::item {
                padding: 6px 12px;
                border-radius: 4px;
            }
            QListWidget::item:selected {
                background-color: #1a3a60;
                color: #7cb8ff;
            }
            QListWidget::item:hover:!selected {
                background-color: #1a1a1e;
                color: #e0e0e8;
            }
            QScrollBar:vertical {
                background: #0f0f11;
                width: 5px;
                border-radius: 2px;
            }
            QScrollBar::handle:vertical {
                background: #2a2a32;
                border-radius: 2px;
                min-height: 16px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0px; }
        """)
        layout.addWidget(self.script_list)

        layout.addSpacing(12)

        # ── Divider ────────────────────────────────────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("QFrame { background-color: #1e1e24; border: none; }")
        layout.addWidget(div)

        layout.addSpacing(12)

        # ── Run button ─────────────────────────────────────────────────────
        self.run_button = QPushButton("Run Selected Script")
        self.run_button.setFixedHeight(34)
        self.run_button.setEnabled(False)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setStyleSheet("""
            QPushButton {
                background-color: #0d2a45;
                border: 1px solid #3a8ef6;
                border-radius: 7px;
                padding: 0px 22px;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
                color: #7cb8ff;
            }
            QPushButton:hover {
                background-color: #4cc2ff;
                border: 1px solid #4cc2ff;
                color: #0a0a0a;
            }
            QPushButton:pressed { background-color: #2aa8e8; }
            QPushButton:disabled {
                background-color: #111113;
                border-color: #1e1e24;
                color: #333338;
            }
        """)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self.run_button)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # ── Wire up ────────────────────────────────────────────────────────
        self.load_scripts()
        self.search_box.textChanged.connect(self.filter_scripts)
        self.script_list.itemSelectionChanged.connect(self.toggle_run_button)
        self.script_list.itemDoubleClicked.connect(self.run_selected_script)
        self.run_button.clicked.connect(self.run_selected_script)

    # ==========================================================

    def load_scripts(self):
        self.script_list.clear()

        project_folder = os.path.join("bug_scripts", self.project_key)

        if not os.path.exists(project_folder):
            return

        for file in sorted(os.listdir(project_folder)):
            if file.startswith("test_") and file.endswith(".py"):
                issue_key = file.replace("test_", "").replace(".py", "")
                display_key = issue_key.replace("_", "-")
                self.script_list.addItem(display_key)
            
    def filter_scripts(self, text):
        for i in range(self.script_list.count()):
            item = self.script_list.item(i)
            item.setHidden(text.lower() not in item.text().lower())

    def toggle_run_button(self):
        self.run_button.setEnabled(self.script_list.currentItem() is not None)

    def run_selected_script(self):
        selected_item = self.script_list.currentItem()
        if not selected_item:
            return

        issue_key = selected_item.text()
        safe_key = issue_key.replace("-", "_")
        script_path = os.path.join(
            "bug_scripts",
            self.project_key,
            f"test_{safe_key}.py"
        )

        if not os.path.exists(script_path):
            QMessageBox.critical(self, "Error", f"Script not found:\n{script_path}")
            return

        self.run_button.setEnabled(False)
        self.loading = LoadingDialog("Running script...", self, show_cancel=False)
        self.loading.show()

        self.worker = ScriptRunnerWorker(script_path, issue_key)
        self.worker.finished.connect(self.handle_result)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.start()

    def handle_result(self, issue_key, status, report_path, screenshot_path):
        if hasattr(self, "loading"):
            self.loading.close()

        self.run_button.setEnabled(True)

        # ==========================
        # Review Mode Selection
        # ==========================
        review_dialog = ReviewModeDialog(issue_key, status, self)
        if not review_dialog.exec():
            return

        review_choice = review_dialog.review_choice

        # ==========================
        # MANUAL REVIEW
        # ==========================
        if review_choice == "manual":
            manual_dialog = ManualReviewDialog(
                issue_key, status, report_path, screenshot_path, self
            )
            manual_dialog.exec()
            return

        # ==========================
        # AUTOMATIC REVIEW
        # ==========================
        
        config = load_config()
        if not config:
            QMessageBox.critical(self, "Configuration Error", "Jira configuration not found.")
            return

        jira = JiraService(config["base_url"])

        # Show loader
        self.review_loading = LoadingDialog(
            "Updating Jira Issue...",
            self,
            show_cancel=False
        )
        self.review_loading.setFixedSize(320, 120)
        self.review_loading.show()

        # Start worker
        self.review_worker = JiraReviewWorker(
            jira,
            issue_key,
            status,
            report_path,
            screenshot_path,
            self.project_key
        )

        self.review_worker.finished.connect(
            lambda result: self.handle_review_success(
                result,
                issue_key,
                status,
                report_path,
                screenshot_path
            )
        )

        self.review_worker.error.connect(self.handle_review_error)

        self.review_worker.start()
        
    def handle_review_success(self, result, issue_key, status, report_path, screenshot_path):

        self.review_loading.close()

        if result.get("warning"):
            QMessageBox.warning(self, "Cannot Transition", result["message"])
            return

        previous_status = result["previous_status"]
        current_status = result["current_status"]

        result_text = "PASSED" if status == 0 else "FAILED"
        report_name = os.path.basename(report_path)
        screenshot_name = os.path.basename(screenshot_path) if screenshot_path else "N/A"

        msg = QMessageBox(self)
        msg.setWindowTitle("Automation Review Completed")
        msg.setIcon(QMessageBox.Icon.Information)

        details = (
            f"Project: {self.project_key}\n"
            f"Issue Key: {issue_key}\n"
            f"Result: {result_text}\n\n"
            f"Previous Status: {previous_status}\n"
            f"Current Status: {current_status}\n\n"
            f"Report: {report_name}\n"
        )

        if status != 0 and screenshot_path:
            details += f"Screenshot: {screenshot_name}\n"

        msg.setText(details)

        open_report_btn = msg.addButton("Open Reports Folder", QMessageBox.ButtonRole.ActionRole)

        if status != 0 and screenshot_path:
            open_screenshot_btn = msg.addButton("Open Screenshot Folder", QMessageBox.ButtonRole.ActionRole)

        msg.addButton(QMessageBox.StandardButton.Ok)
        msg.exec()

        if msg.clickedButton() == open_report_btn:
            os.startfile(os.path.abspath("reports"))

        if status != 0 and screenshot_path:
            if msg.clickedButton() == open_screenshot_btn:
                os.startfile(os.path.abspath("reports/screenshots"))


    def handle_review_error(self, error_message):
        self.review_loading.close()
        QMessageBox.critical(self, "Jira Update Failed", error_message)