import os
from datetime import datetime

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QListWidget, QPushButton, QMessageBox,
    QLineEdit, QHBoxLayout, QFrame, QWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon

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
                comment = "❌ Test Case FAILED\n\n" + f"🕒 Executed at: {execution_time}\n"
                self.jira.add_comment(self.issue_key, comment)
                if self.screenshot_path and os.path.exists(self.screenshot_path):
                    self.jira.add_attachment(self.issue_key, self.screenshot_path)
                if current_state == "IN REVIEW":
                    self.jira.transition_issue(self.issue_key, "IN PROGRESS")
                elif current_state == "DONE":
                    self.jira.transition_issue(self.issue_key, "REOPENED")
            else:
                if current_state in ["IN PROGRESS", "TO DO"]:
                    self.finished.emit({"warning": True,
                        "message": "Bug must be moved to 'In Review' before automated review."})
                    return
                comment = "✅ Automation verification PASSED\n\n" + f"🕒 Executed at: {execution_time}\n"
                self.jira.add_comment(self.issue_key, comment)
                if current_state == "IN REVIEW":
                    self.jira.transition_issue(self.issue_key, "DONE")

            current_status = self.jira.get_issue_status(self.issue_key)
            self.finished.emit({"warning": False, "previous_status": previous_status,
                                "current_status": current_status})
        except Exception as e:
            self.error.emit(str(e))


# ==========================================================
# Premium Result Dialog
# ==========================================================
class AutomationResultDialog(QDialog):

    def __init__(self, project_name, issue_key, status, report_path,
                 screenshot_path, previous_status, current_status, parent=None):
        super().__init__(parent)

        self.report_path     = report_path
        self.screenshot_path = screenshot_path
        self.status          = status

        passed       = (status == 0)
        result_text  = "PASSED" if passed else "FAILED"
        accent       = "#22c55e" if passed else "#ef4444"
        accent_dim   = "#14532d" if passed else "#450a0a"
        accent_mid   = "#166534" if passed else "#7f1d1d"
        accent_glow  = "rgba(34,197,94,0.13)" if passed else "rgba(239,68,68,0.13)"
        status_icon  = "✓" if passed else "✗"
        hover_accent = "#4ade80" if passed else "#f87171"
        press_accent = "#16a34a" if passed else "#dc2626"

        self.setWindowTitle("Automation Review Completed")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setMinimumWidth(470)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setStyleSheet("QDialog { background-color: #0b0b0e; font-family: 'Segoe UI', sans-serif; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Accent top stripe
        top_bar = QWidget()
        top_bar.setFixedHeight(3)
        top_bar.setStyleSheet(
            f"background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            f"stop:0 {accent}, stop:0.55 {accent_mid}, stop:1 transparent);"
        )
        root.addWidget(top_bar)

        # Hero header with gradient fade
        hero = QWidget()
        hero.setStyleSheet(
            f"background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            f"stop:0 {accent_dim}, stop:1 #0b0b0e);"
        )
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(26, 20, 26, 20)
        hero_layout.setSpacing(16)

        icon_lbl = QLabel(status_icon)
        icon_lbl.setFixedSize(50, 50)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            f"background-color: {accent_glow}; border: 2px solid {accent}; border-radius: 25px; "
            f"font-size: 23px; font-weight: 800; color: {accent};"
        )
        hero_layout.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(6)
        title_lbl = QLabel("Automation Review Completed")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #eaeaf4; background: transparent;")
        title_col.addWidget(title_lbl)

        badge_wrap = QHBoxLayout()
        badge_wrap.setSpacing(0)
        result_badge = QLabel(f"  {result_text}  ")
        result_badge.setFixedHeight(20)
        result_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_badge.setStyleSheet(
            f"background-color: {accent}; color: #050505; border-radius: 10px; "
            f"font-size: 10px; font-weight: 800; letter-spacing: 1.8px; font-family: 'Segoe UI', sans-serif;"
        )
        badge_wrap.addWidget(result_badge)
        badge_wrap.addStretch()
        title_col.addLayout(badge_wrap)
        hero_layout.addLayout(title_col)
        hero_layout.addStretch()
        root.addWidget(hero)

        # Hero separator
        hero_sep = QFrame()
        hero_sep.setFixedHeight(1)
        hero_sep.setStyleSheet(
            f"background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            f"stop:0 {accent_mid}, stop:0.4 #1e1e2a, stop:1 #0b0b0e); border:none;"
        )
        root.addWidget(hero_sep)

        # Body
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(26, 20, 26, 20)
        body_layout.setSpacing(0)

        # Info card
        card = QWidget()
        card.setStyleSheet(
            "background-color: #0f0f14; border: 1px solid #1c1c26; border-radius: 10px;"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(12)

        report_name     = os.path.basename(report_path)     if report_path     else "N/A"
        screenshot_name = os.path.basename(screenshot_path) if screenshot_path else "N/A"

        def info_row(label_text, value_text, value_color="#b0b0c8", mono=False):
            row = QHBoxLayout()
            row.setSpacing(0)
            lbl = QLabel(label_text)
            lbl.setFixedWidth(118)
            lbl.setStyleSheet("font-size: 11px; color: #3c3c50; font-weight: 500; background: transparent;")
            ff = "'Consolas','Courier New',monospace" if mono else "'Segoe UI',sans-serif"
            val = QLabel(value_text)
            val.setWordWrap(True)
            val.setStyleSheet(
                f"font-size: 11px; color: {value_color}; font-weight: 600; "
                f"font-family: {ff}; background: transparent;"
            )
            row.addWidget(lbl)
            row.addWidget(val, 1)
            return row

        card_layout.addLayout(info_row("Project",   project_name, "#8888a8"))
        card_layout.addLayout(info_row("Issue Key", issue_key,    "#4cc2ff"))
        card_layout.addLayout(info_row("Result",    result_text,  accent))

        card_div = QFrame()
        card_div.setFixedHeight(1)
        card_div.setStyleSheet("background-color: #181824; border: none;")
        card_layout.addWidget(card_div)

        card_layout.addLayout(info_row("Report", report_name, "#4880b8", mono=True))
        if status != 0 and screenshot_path:
            card_layout.addLayout(info_row("Screenshot", screenshot_name, "#4880b8", mono=True))

        body_layout.addWidget(card)
        body_layout.addSpacing(18)

        # Status transition section
        section_lbl = QLabel("STATUS TRANSITION")
        section_lbl.setStyleSheet(
            "font-size: 9px; font-weight: 700; color: #28283a; letter-spacing: 2px; background: transparent;"
        )
        body_layout.addWidget(section_lbl)
        body_layout.addSpacing(8)

        trans_row = QHBoxLayout()
        trans_row.setSpacing(0)

        def pill(text, bg, border_c, fg, r_left=True, r_right=True):
            lbl = QLabel(f"  {text}  ")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFixedHeight(28)
            tl = "8px" if r_left  else "2px"
            bl = "8px" if r_left  else "2px"
            tr = "8px" if r_right else "2px"
            br = "8px" if r_right else "2px"
            lbl.setStyleSheet(
                f"background-color: {bg}; color: {fg}; border: 1px solid {border_c}; "
                f"border-top-left-radius: {tl}; border-bottom-left-radius: {bl}; "
                f"border-top-right-radius: {tr}; border-bottom-right-radius: {br}; "
                f"font-size: 11px; font-weight: 600; font-family: 'Segoe UI', sans-serif;"
            )
            return lbl

        trans_row.addWidget(pill(previous_status or "Unknown",
                                 "#111120", "#222234", "#505070",
                                 r_left=True, r_right=False))

        arrow = QLabel("  →  ")
        arrow.setFixedHeight(28)
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow.setStyleSheet(
            f"color: {accent}; font-size: 13px; font-weight: 800; background: transparent; "
            f"border-top: 1px solid #222234; border-bottom: 1px solid #222234;"
        )
        trans_row.addWidget(arrow)

        trans_row.addWidget(pill(current_status or "Unknown",
                                 accent_dim, accent_mid, accent,
                                 r_left=False, r_right=True))
        trans_row.addStretch()
        body_layout.addLayout(trans_row)
        body_layout.addSpacing(22)

        # Divider before buttons
        btn_sep = QFrame()
        btn_sep.setFixedHeight(1)
        btn_sep.setStyleSheet("background-color: #141420; border: none;")
        body_layout.addWidget(btn_sep)
        body_layout.addSpacing(16)

        # Button row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        def ghost_btn(label):
            b = QPushButton(label)
            b.setFixedHeight(32)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                "QPushButton { background-color: transparent; border: 1px solid #20202e; border-radius: 7px; "
                "padding: 0 14px; font-size: 11px; font-weight: 500; font-family: 'Segoe UI', sans-serif; color: #44445a; } "
                "QPushButton:hover { border-color: #34344a; color: #7070a0; background-color: #0e0e18; } "
                "QPushButton:pressed { background-color: #08080f; }"
            )
            return b

        def primary_btn(label):
            b = QPushButton(label)
            b.setFixedHeight(32)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton {{ background-color: {accent}; border: none; border-radius: 7px; "
                f"padding: 0 22px; font-size: 12px; font-weight: 700; font-family: 'Segoe UI', sans-serif; "
                f"color: #050505; letter-spacing: 0.3px; }} "
                f"QPushButton:hover {{ background-color: {hover_accent}; }} "
                f"QPushButton:pressed {{ background-color: {press_accent}; }}"
            )
            return b

        self.report_btn = ghost_btn("⊞  Open Reports")
        btn_row.addWidget(self.report_btn)

        if status != 0 and screenshot_path:
            self.screenshot_btn = ghost_btn("⊞  Open Screenshots")
            btn_row.addWidget(self.screenshot_btn)
            self.screenshot_btn.clicked.connect(self._open_screenshots)

        btn_row.addStretch()
        self.ok_btn = primary_btn("Done")
        btn_row.addWidget(self.ok_btn)

        body_layout.addLayout(btn_row)
        root.addWidget(body)

        self.adjustSize()
        self.setFixedSize(self.width(), self.height())

        self.ok_btn.clicked.connect(self.accept)
        self.report_btn.clicked.connect(self._open_reports)

    def _open_reports(self):
        os.startfile(os.path.abspath("reports"))

    def _open_screenshots(self):
        os.startfile(os.path.abspath("reports/screenshots"))


# ==========================================================
# Main Dialog — RunScriptDialog
# ==========================================================
class RunScriptDialog(QDialog):

    def __init__(self, project_key, parent=None):
        super().__init__(parent)

        self.project_key = project_key
        self.worker = None

        self.setWindowTitle("Bug Script Runner")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )
        self.setFixedSize(440, 480)

        self._setup_ui()
        self.load_scripts()

        self.search_box.textChanged.connect(self.filter_scripts)
        self.script_list.itemSelectionChanged.connect(self.toggle_run_button)
        self.script_list.itemDoubleClicked.connect(self.run_selected_script)
        self.run_button.clicked.connect(self.run_selected_script)

    # ── UI ────────────────────────────────────
    def _setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0d0d12;
                border: 1px solid #252535;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Top gradient accent bar ───────────
        accent_bar = QFrame()
        accent_bar.setFixedHeight(3)
        accent_bar.setStyleSheet("""
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0   #0d0d12,
                stop:0.2 #4cc2ff,
                stop:0.5 #7f9fff,
                stop:0.8 #4cc2ff,
                stop:1   #0d0d12
            );
        """)
        root.addWidget(accent_bar)

        # ── Badge bar ─────────────────────────
        badge_bar = QWidget()
        badge_bar.setStyleSheet("background: transparent;")
        badge_bar.setFixedHeight(36)
        bb_layout = QHBoxLayout(badge_bar)
        bb_layout.setContentsMargins(28, 0, 16, 0)
        bb_layout.setSpacing(0)

        badge = QLabel("◈  BUG SCRIPT RUNNER")
        badge.setStyleSheet("""
            color: #4cc2ff;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 4px;
            font-family: 'Segoe UI', sans-serif;
        """)
        bb_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        bb_layout.addStretch()
        root.addWidget(badge_bar)

        # ── Project heading ───────────────────
        heading_widget = QWidget()
        heading_widget.setStyleSheet("background: transparent;")
        heading_layout = QVBoxLayout(heading_widget)
        heading_layout.setContentsMargins(28, 0, 28, 14)
        heading_layout.setSpacing(5)

        self.project_label = QLabel(f"Project: {self.project_key}")
        self.project_label.setStyleSheet("""
            color: #e8e8f0;
            font-size: 22px;
            font-weight: 300;
            letter-spacing: 0.5px;
            font-family: 'Segoe UI Light', 'Segoe UI', sans-serif;
        """)

        subtitle = QLabel("Select a Bug ID to run its Automated Verification Script.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("""
            color: #333355;
            font-size: 10px;
            font-weight: 500;
            letter-spacing: 0.3px;
            font-family: 'Segoe UI', sans-serif;
        """)

        heading_layout.addWidget(self.project_label)
        heading_layout.addWidget(subtitle)
        root.addWidget(heading_widget)

        # ── Thin separator ────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #16161e;")
        root.addWidget(sep)
        root.addSpacing(16)

        # ── Search box ────────────────────────
        search_wrapper = QWidget()
        search_wrapper.setStyleSheet("background: transparent;")
        search_layout = QHBoxLayout(search_wrapper)
        search_layout.setContentsMargins(24, 0, 24, 0)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("⌕  Search bug key...")
        self.search_box.setFixedHeight(32)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background-color: #0a0a12;
                border: 1px solid #1a1a28;
                border-radius: 7px;
                padding: 0px 12px;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                color: #8888aa;
                letter-spacing: 0.3px;
            }
            QLineEdit:focus {
                border: 1px solid #2a4a7c;
                color: #b0b0cc;
            }
            QLineEdit::placeholder {
                color: #2a2a40;
            }
        """)
        search_layout.addWidget(self.search_box)
        root.addWidget(search_wrapper)
        root.addSpacing(10)

        # ── Script list ───────────────────────
        list_wrapper = QWidget()
        list_wrapper.setStyleSheet("background: transparent;")
        list_layout = QVBoxLayout(list_wrapper)
        list_layout.setContentsMargins(24, 0, 24, 0)

        self.script_list = QListWidget()
        self.script_list.setStyleSheet("""
            QListWidget {
                background-color: #0a0a12;
                border: 1px solid #1a1a28;
                border-radius: 8px;
                color: #7f9fff;
                font-size: 12px;
                font-family: 'Courier New', 'Consolas', monospace;
                outline: none;
                padding: 6px 0px;
            }
            QListWidget::item {
                padding: 8px 16px;
                border-bottom: 1px solid #111120;
                color: #7f9fff;
                letter-spacing: 0.5px;
            }
            QListWidget::item:last-child {
                border-bottom: none;
            }
            QListWidget::item:selected {
                background-color: #111a2e;
                color: #4cc2ff;
                border-left: 2px solid #4cc2ff;
            }
            QListWidget::item:hover:!selected {
                background-color: #111120;
                color: #4cc2ff;
            }
            QScrollBar:vertical {
                background: #0a0a12;
                width: 5px;
                border-radius: 2px;
            }
            QScrollBar::handle:vertical {
                background: #1e1e30;
                border-radius: 2px;
                min-height: 16px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0px; }
        """)
        list_layout.addWidget(self.script_list)
        root.addWidget(list_wrapper)

        root.addSpacing(16)

        # ── Divider ───────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: #111120;")
        root.addWidget(div)
        root.addSpacing(18)

        # ── Run button ────────────────────────
        btn_widget = QWidget()
        btn_widget.setStyleSheet("background: transparent;")
        btn_row = QHBoxLayout(btn_widget)
        btn_row.setContentsMargins(24, 0, 24, 0)
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.run_button = QPushButton("▶   Run Selected Script")
        self.run_button.setFixedHeight(36)
        self.run_button.setEnabled(False)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a3a5c, stop:1 #1a2a4c
                );
                border: 1px solid #2a4a7c;
                border-radius: 7px;
                padding: 0px 28px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                color: #4cc2ff;
                letter-spacing: 1px;
                min-width: 200px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1e4a74, stop:1 #1e3a64
                );
                border-color: #4cc2ff;
                color: #7fd8ff;
            }
            QPushButton:pressed { background-color: #0e1e30; }
            QPushButton:disabled {
                background: #0e0e16;
                border-color: #1a1a28;
                color: #2a2a40;
            }
        """)

        btn_row.addWidget(self.run_button)
        btn_row.addStretch()
        root.addWidget(btn_widget)
        root.addSpacing(24)

    # ==========================================================
    # Load Scripts
    # ==========================================================
    def load_scripts(self):
        self.project_label.setText(f"Project: {self.project_key}")
        self.script_list.clear()
        project_folder = os.path.join("bug_scripts", self.project_key)
        if not os.path.exists(project_folder):
            return
        for file in sorted(os.listdir(project_folder)):
            if file.startswith("test_") and file.endswith(".py"):
                issue_key = file.replace("test_", "").replace(".py", "")
                self.script_list.addItem(issue_key.replace("_", "-"))

    # ==========================================================
    # Filter / Toggle
    # ==========================================================
    def filter_scripts(self, text):
        for i in range(self.script_list.count()):
            item = self.script_list.item(i)
            item.setHidden(text.lower() not in item.text().lower())

    def toggle_run_button(self):
        self.run_button.setEnabled(self.script_list.currentItem() is not None)

    # ==========================================================
    # Run Selected Script
    # ==========================================================
    def run_selected_script(self):
        selected_item = self.script_list.currentItem()
        if not selected_item:
            return
        issue_key = selected_item.text()
        safe_key  = issue_key.replace("-", "_")
        script_path = os.path.join("bug_scripts", self.project_key, f"test_{safe_key}.py")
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

    # ==========================================================
    # Handle Result
    # ==========================================================
    def handle_result(self, issue_key, status, report_path, screenshot_path):
        if hasattr(self, "loading"):
            self.loading.close()
        self.run_button.setEnabled(True)

        review_dialog = ReviewModeDialog(issue_key, status, self)
        if not review_dialog.exec():
            return

        review_choice = review_dialog.review_choice

        if review_choice == "manual":
            ManualReviewDialog(issue_key, status, report_path, screenshot_path, self).exec()
            return

        config = load_config()
        if not config:
            QMessageBox.critical(self, "Configuration Error", "Jira configuration not found.")
            return

        jira = JiraService(config["base_url"])

        self.review_loading = LoadingDialog("Updating Jira Issue...", self, show_cancel=False)
        self.review_loading.setFixedSize(320, 120)
        self.review_loading.show()

        self.review_worker = JiraReviewWorker(
            jira, issue_key, status, report_path, screenshot_path, self.project_key
        )
        self.review_worker.finished.connect(
            lambda result: self.handle_review_success(
                result, issue_key, status, report_path, screenshot_path
            )
        )
        self.review_worker.error.connect(self.handle_review_error)
        self.review_worker.start()

    def handle_review_success(self, result, issue_key, status, report_path, screenshot_path):
        self.review_loading.close()

        if result.get("warning"):
            QMessageBox.warning(self, "Cannot Transition", result["message"])
            return

        AutomationResultDialog(
            project_name    = self.project_key,
            issue_key       = issue_key,
            status          = status,
            report_path     = report_path,
            screenshot_path = screenshot_path if (status != 0 and screenshot_path) else None,
            previous_status = result["previous_status"],
            current_status  = result["current_status"],
            parent          = self,
        ).exec()

    def handle_review_error(self, error_message):
        self.review_loading.close()
        QMessageBox.critical(self, "Jira Update Failed", error_message)