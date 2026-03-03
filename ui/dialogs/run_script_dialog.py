import os
from datetime import datetime

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QListWidget, QPushButton, QMessageBox,
    QLineEdit, QHBoxLayout, QFrame, QWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt6.QtGui import QIcon, QPixmap, QDesktopServices

from ui.dialogs.review_mode_dialog import ReviewModeDialog
from ui.dialogs.manual_review_dialog import ManualReviewDialog
from ui.dialogs.loading_dialog import LoadingDialog

from services.execution_service import ExecutionService
from services.jira_service import JiraService
from core.config_manager import load_config
from core.activity_log import add_activity, TYPE_SCRIPT, STATUS_PASSED, STATUS_FAILED


# ==========================================================
# Worker Threads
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
# Automation Result Dialog
# ==========================================================
class AutomationResultDialog(QDialog):

    def __init__(self, project_name, issue_key, status, report_path,
                 screenshot_path, previous_status, current_status, parent=None):
        super().__init__(parent)

        self.report_path     = report_path
        self.screenshot_path = screenshot_path
        self.status          = status

        passed = (status == 0)
        accent = "#10b981" if passed else "#f43f5e"

        self.setWindowTitle("Automation Review Completed")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setMinimumWidth(520)

        self.setStyleSheet("""
            QDialog {
                background-color: #0a0c10;
                color: #cbd5e1;
                font-family: 'Segoe UI', sans-serif;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(0)

        # ── Card ──────────────────────────────────────────────
        card = QFrame()
        card.setObjectName("autoCard")
        card.setStyleSheet("""
            QFrame#autoCard {
                background-color: #1e293b;
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 16px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        card_layout.addWidget(self._build_header())

        # Body
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(24, 20, 24, 20)
        bl.setSpacing(0)

        # Section tag
        tag = QLabel("RESULTS SUMMARY")
        tag.setStyleSheet("""
            color:#1d4ed8; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        bl.addWidget(tag)
        bl.addSpacing(14)

        # Result pill
        result_text  = "TEST PASSED" if passed else "TEST FAILED"
        badge_bg     = "rgba(16,185,129,0.1)" if passed else "rgba(244,63,94,0.1)"
        badge_border = "rgba(16,185,129,0.3)" if passed else "rgba(244,63,94,0.3)"
        icon         = "✓" if passed else "✗"

        pill_row = QHBoxLayout()
        result_pill = QLabel(f"{icon}  {result_text}")
        result_pill.setFixedHeight(36)
        result_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_pill.setStyleSheet(f"""
            color: {accent};
            font-weight: 700; font-size: 13px;
            font-family: 'Segoe UI', sans-serif;
            letter-spacing: 2px;
            background-color: {badge_bg};
            border: 1px solid {badge_border};
            border-radius: 10px;
            padding: 0 20px;
        """)
        pill_row.addStretch()
        pill_row.addWidget(result_pill)
        pill_row.addStretch()
        bl.addLayout(pill_row)
        bl.addSpacing(20)

        # Info card
        info_card = QFrame()
        info_card.setObjectName("autoInfoCard")
        info_card.setStyleSheet("""
            QFrame#autoInfoCard {
                background-color: rgba(15,23,42,0.6);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 10px;
            }
        """)
        icl = QVBoxLayout(info_card)
        icl.setContentsMargins(18, 14, 18, 14)
        icl.setSpacing(10)

        report_name     = os.path.basename(report_path)     if report_path     else "N/A"
        screenshot_name = os.path.basename(screenshot_path) if screenshot_path else "N/A"

        icl.addLayout(self._info_row("Project",   project_name,              "#cbd5e1"))
        icl.addLayout(self._info_row("Issue Key", issue_key,                 "#93c5fd", mono=True))
        icl.addLayout(self._info_row("Result",    "Passed" if passed else "Failed", accent))

        card_div = QFrame()
        card_div.setFixedHeight(1)
        card_div.setStyleSheet("background: rgba(51,65,85,0.4); border: none;")
        icl.addWidget(card_div)

        icl.addLayout(self._info_row("Report", report_name, "#93c5fd", mono=True))
        if status != 0 and screenshot_path:
            icl.addLayout(self._info_row("Screenshot", screenshot_name, "#93c5fd", mono=True))

        bl.addWidget(info_card)
        bl.addSpacing(20)

        # Status transition
        trans_tag = QLabel("STATUS TRANSITION")
        trans_tag.setStyleSheet("""
            color:#475569; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        bl.addWidget(trans_tag)
        bl.addSpacing(8)

        trans_row = QHBoxLayout()
        trans_row.setSpacing(0)

        prev_lbl = QLabel(f"  {previous_status or 'Unknown'}  ")
        prev_lbl.setFixedHeight(28)
        prev_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prev_lbl.setStyleSheet("""
            background: rgba(15,23,42,0.6); color: #64748b;
            border: 1px solid rgba(51,65,85,0.5);
            border-top-left-radius: 8px; border-bottom-left-radius: 8px;
            border-top-right-radius: 2px; border-bottom-right-radius: 2px;
            font-size: 11px; font-weight: 600;
            font-family: 'Segoe UI', sans-serif;
        """)
        trans_row.addWidget(prev_lbl)

        arrow_lbl = QLabel("  →  ")
        arrow_lbl.setFixedHeight(28)
        arrow_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow_lbl.setStyleSheet(f"""
            color: {accent}; font-size: 13px; font-weight: 800;
            background: transparent;
            border-top: 1px solid rgba(51,65,85,0.5);
            border-bottom: 1px solid rgba(51,65,85,0.5);
        """)
        trans_row.addWidget(arrow_lbl)

        curr_bg     = "rgba(16,185,129,0.1)" if passed else "rgba(244,63,94,0.1)"
        curr_border = "rgba(16,185,129,0.3)" if passed else "rgba(244,63,94,0.3)"
        curr_lbl = QLabel(f"  {current_status or 'Unknown'}  ")
        curr_lbl.setFixedHeight(28)
        curr_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        curr_lbl.setStyleSheet(f"""
            background: {curr_bg}; color: {accent};
            border: 1px solid {curr_border};
            border-top-left-radius: 2px; border-bottom-left-radius: 2px;
            border-top-right-radius: 8px; border-bottom-right-radius: 8px;
            font-size: 11px; font-weight: 600;
            font-family: 'Segoe UI', sans-serif;
        """)
        trans_row.addWidget(curr_lbl)
        trans_row.addStretch()
        bl.addLayout(trans_row)
        bl.addSpacing(20)

        # Divider
        div2 = QFrame()
        div2.setFixedHeight(1)
        div2.setStyleSheet("background: rgba(51,65,85,0.4); border: none;")
        bl.addWidget(div2)
        bl.addSpacing(16)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        ghost_css = """
            QPushButton {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 8px;
                padding: 0 16px;
                font-size: 12px;
                color: #94a3b8;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton:hover {
                background-color: #1e293b;
                border-color: rgba(29,78,216,0.5);
                color: #e2e8f0;
            }
            QPushButton:pressed { background-color: #172033; }
        """

        self.report_btn = QPushButton("⊞   Open Reports Folder")
        self.report_btn.setFixedHeight(38)
        self.report_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.report_btn.setStyleSheet(ghost_css)
        btn_row.addWidget(self.report_btn)

        if status != 0 and screenshot_path:
            self.screenshot_btn = QPushButton("⊞   Open Screenshots")
            self.screenshot_btn.setFixedHeight(38)
            self.screenshot_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.screenshot_btn.setStyleSheet(ghost_css)
            self.screenshot_btn.clicked.connect(self._open_screenshots)
            btn_row.addWidget(self.screenshot_btn)

        btn_row.addStretch()

        self.ok_btn = QPushButton("Done")
        self.ok_btn.setFixedHeight(38)
        self.ok_btn.setMinimumWidth(100)
        self.ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ok_btn.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                border: none;
                border-radius: 8px;
                padding: 0 24px;
                font-size: 13px;
                font-weight: 700;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton:hover   { background-color: rgba(29,78,216,0.85); }
            QPushButton:pressed { background-color: rgba(29,78,216,0.7);  }
        """)
        btn_row.addWidget(self.ok_btn)

        bl.addLayout(btn_row)

        card_layout.addWidget(body)
        card_layout.addWidget(self._build_footer(passed))

        root.addWidget(card)

        self.ok_btn.clicked.connect(self.accept)
        self.report_btn.clicked.connect(self._open_reports)

    # ── Header ────────────────────────────────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("autoHeader")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#autoHeader {
                background-color: rgba(30,41,59,0.4);
                border-bottom: 1px solid rgba(51,65,85,0.5);
                border-top-left-radius: 16px;
                border-top-right-radius: 16px;
            }
        """)
        h = QHBoxLayout(header)
        h.setContentsMargins(20, 0, 20, 0)
        h.setSpacing(12)

        badge = QFrame()
        badge.setFixedSize(36, 36)
        badge.setStyleSheet("background-color:#1d4ed8; border-radius:8px;")
        bl = QVBoxLayout(badge)
        bl.setContentsMargins(0, 0, 0, 0)
        px = QPixmap("assets/bug_image.png")
        if not px.isNull():
            px = px.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
            lbl = QLabel(); lbl.setPixmap(px)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("background:transparent;")
            bl.addWidget(lbl)
        h.addWidget(badge)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t1 = QLabel("Automation Review")
        t1.setStyleSheet("color:#f1f5f9; font-size:15px; font-weight:700; background:transparent;")
        t2 = QLabel("SCRIPT EXECUTION RESULT")
        t2.setStyleSheet("color:#475569; font-size:9px; font-weight:700; letter-spacing:2px; background:transparent;")
        title_col.addWidget(t1)
        title_col.addWidget(t2)
        h.addLayout(title_col)
        h.addStretch()

        for color in ["#334155", "#334155", "#f43f5e"]:
            dot = QFrame(); dot.setFixedSize(12, 12)
            dot.setStyleSheet(f"background:{color}; border-radius:6px;")
            h.addWidget(dot)

        return header

    # ── Footer ────────────────────────────────────────────────
    def _build_footer(self, passed: bool):
        footer = QFrame()
        footer.setObjectName("autoFooter")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#autoFooter {
                background-color: rgba(30,41,59,0.4);
                border-top: 1px solid rgba(51,65,85,0.5);
                border-bottom-left-radius: 16px;
                border-bottom-right-radius: 16px;
            }
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 0, 20, 0)
        fl.setSpacing(6)

        status_color = "#10b981" if passed else "#f43f5e"
        status_text  = "Test Passed"  if passed else "Test Failed"

        dot = QFrame(); dot.setFixedSize(7, 7)
        dot.setStyleSheet(f"background:{status_color}; border-radius:3px;")
        fl.addWidget(dot)

        svc = QLabel(status_text)
        svc.setStyleSheet("color:#475569; font-size:11px; background:transparent;")
        fl.addWidget(svc)
        fl.addStretch()

        ver = QLabel("V2.4.1")
        ver.setStyleSheet("color:#334155; font-size:10px; letter-spacing:1px; background:transparent;")
        fl.addWidget(ver)

        return footer

    # ── Info row helper ───────────────────────────────────────
    def _info_row(self, label_text, value_text, value_color="#cbd5e1", mono=False):
        row = QHBoxLayout()
        row.setSpacing(0)
        lbl = QLabel(label_text)
        lbl.setFixedWidth(100)
        lbl.setStyleSheet("font-size:11px; color:#475569; font-weight:600; background:transparent;")
        ff = "'Courier New',monospace" if mono else "'Segoe UI',sans-serif"
        val = QLabel(value_text)
        val.setWordWrap(True)
        val.setStyleSheet(
            f"font-size:11px; color:{value_color}; font-weight:600; "
            f"font-family:{ff}; background:transparent;"
        )
        row.addWidget(lbl)
        row.addWidget(val, 1)
        return row

    def _open_reports(self):
        folder = os.path.abspath("reports")
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def _open_screenshots(self):
        folder = os.path.abspath(os.path.join("reports", "screenshots"))
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))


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
            Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setFixedWidth(500)

        self._setup_ui()
        self.load_scripts()

        self.search_box.textChanged.connect(self.filter_scripts)
        self.script_list.itemSelectionChanged.connect(self.toggle_run_button)
        self.script_list.itemDoubleClicked.connect(self.run_selected_script)
        self.run_button.clicked.connect(self.run_selected_script)

    # ── UI ────────────────────────────────────────────────────
    def _setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0a0c10;
                color: #cbd5e1;
                font-family: 'Segoe UI', sans-serif;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(0)

        # ── Card ──────────────────────────────────────────────
        card = QFrame()
        card.setObjectName("runnerCard")
        card.setStyleSheet("""
            QFrame#runnerCard {
                background-color: #1e293b;
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 16px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        card_layout.addWidget(self._build_header())

        # Body
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 18, 20, 0)
        bl.setSpacing(0)

        # Subtitle
        subtitle = QLabel(
            "Select a Bug ID to run its automated verification script."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("""
            color:#64748b; font-size:11px;
            font-family:'Segoe UI', sans-serif; background:transparent;
        """)
        bl.addWidget(subtitle)
        bl.addSpacing(16)

        # Scripts label row
        scripts_tag = QLabel("AVAILABLE SCRIPTS")
        scripts_tag.setStyleSheet("""
            color:#475569; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        bl.addWidget(scripts_tag)
        bl.addSpacing(8)

        # Search box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("⌕  Search bug key...")
        self.search_box.setFixedHeight(34)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background-color: rgba(15,23,42,0.6);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 8px;
                padding: 0 12px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                color: #cbd5e1;
            }
            QLineEdit:focus {
                border-color: rgba(29,78,216,0.6);
                color: #e2e8f0;
            }
            QLineEdit::placeholder { color: #475569; }
        """)
        bl.addWidget(self.search_box)
        bl.addSpacing(8)

        # Script list
        self.script_list = QListWidget()
        self.script_list.setMinimumHeight(180)
        self.script_list.setMaximumHeight(260)
        self.script_list.setStyleSheet("""
            QListWidget {
                background-color: rgba(15,23,42,0.6);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 10px;
                color: #cbd5e1;
                font-size: 13px;
                font-family: 'Courier New', 'Consolas', monospace;
                outline: none;
                padding: 4px 0;
            }
            QListWidget::item {
                padding: 10px 16px;
                border-bottom: 1px solid rgba(51,65,85,0.3);
                color: #e2e8f0;
                letter-spacing: 0.5px;
            }
            QListWidget::item:last-child { border-bottom: none; }
            QListWidget::item:selected {
                background-color: rgba(29,78,216,0.15);
                color: #93c5fd;
                border-left: 2px solid #1d4ed8;
            }
            QListWidget::item:hover:!selected {
                background-color: rgba(29,78,216,0.08);
                color: #93c5fd;
            }
            QScrollBar:vertical {
                background: transparent; width: 5px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #334155; border-radius: 2px; min-height: 16px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0; }
        """)
        bl.addWidget(self.script_list)
        bl.addSpacing(16)

        # Divider
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: rgba(51,65,85,0.4); border:none;")
        bl.addWidget(div)
        bl.addSpacing(14)

        # Run button
        self.run_button = QPushButton("▶   Run Selected Script")
        self.run_button.setFixedHeight(46)
        self.run_button.setEnabled(False)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                border: none;
                border-radius: 10px;
                color: #f8fafc;
                font-size: 13px;
                font-weight: 700;
                font-family: 'Segoe UI', sans-serif;
                letter-spacing: 0.5px;
            }
            QPushButton:hover   { background-color: rgba(29,78,216,0.85); }
            QPushButton:pressed { background-color: rgba(29,78,216,0.7);  }
            QPushButton:disabled {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.4);
                color: #334155;
            }
        """)
        bl.addWidget(self.run_button)
        bl.addSpacing(4)

        card_layout.addWidget(body)
        card_layout.addWidget(self._build_footer())

        root.addWidget(card)

    # ── Header ────────────────────────────────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("runnerHeader")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#runnerHeader {
                background-color: rgba(30,41,59,0.4);
                border-bottom: 1px solid rgba(51,65,85,0.5);
                border-top-left-radius: 16px;
                border-top-right-radius: 16px;
            }
        """)
        h = QHBoxLayout(header)
        h.setContentsMargins(20, 0, 20, 0)
        h.setSpacing(12)

        badge = QFrame()
        badge.setFixedSize(36, 36)
        badge.setStyleSheet("background-color:#1d4ed8; border-radius:8px;")
        bl = QVBoxLayout(badge)
        bl.setContentsMargins(0, 0, 0, 0)
        px = QPixmap("assets/bug_image.png")
        if not px.isNull():
            px = px.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
            lbl = QLabel(); lbl.setPixmap(px)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("background:transparent;")
            bl.addWidget(lbl)
        h.addWidget(badge)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t1 = QLabel(f"Project  {self.project_key}")
        t1.setStyleSheet("color:#f1f5f9; font-size:15px; font-weight:700; background:transparent;")
        t2 = QLabel("BUG SCRIPT RUNNER")
        t2.setStyleSheet("color:#475569; font-size:9px; font-weight:700; letter-spacing:2px; background:transparent;")
        title_col.addWidget(t1)
        title_col.addWidget(t2)
        h.addLayout(title_col)
        h.addStretch()

        for color in ["#334155", "#334155", "#f43f5e"]:
            dot = QFrame(); dot.setFixedSize(12, 12)
            dot.setStyleSheet(f"background:{color}; border-radius:6px;")
            h.addWidget(dot)

        return header

    # ── Footer ────────────────────────────────────────────────
    def _build_footer(self):
        footer = QFrame()
        footer.setObjectName("runnerFooter")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#runnerFooter {
                background-color: rgba(30,41,59,0.4);
                border-top: 1px solid rgba(51,65,85,0.5);
                border-bottom-left-radius: 16px;
                border-bottom-right-radius: 16px;
            }
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 0, 20, 0)
        fl.setSpacing(6)

        dot = QFrame(); dot.setFixedSize(7, 7)
        dot.setStyleSheet("background:#10b981; border-radius:3px;")
        fl.addWidget(dot)

        svc = QLabel("Script Runner Online")
        svc.setStyleSheet("color:#475569; font-size:11px; background:transparent;")
        fl.addWidget(svc)
        fl.addStretch()

        ver = QLabel("V2.4.1")
        ver.setStyleSheet("color:#334155; font-size:10px; letter-spacing:1px; background:transparent;")
        fl.addWidget(ver)

        return footer

    # ==========================================================
    # Load Scripts
    # ==========================================================
    def load_scripts(self):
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
        issue_key  = selected_item.text()
        safe_key   = issue_key.replace("-", "_")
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

        act_status = STATUS_PASSED if status == 0 else STATUS_FAILED
        details = f"{'Passed' if status == 0 else 'Failed'} — {issue_key}"
        add_activity(
            activity_type=TYPE_SCRIPT,
            status=act_status,
            project_key=self.project_key,
            issue_key=issue_key,
            details=details,
            report_path=report_path or "",
        )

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
