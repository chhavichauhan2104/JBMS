from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QTextEdit, QPushButton,
    QComboBox, QDateEdit, QMessageBox, QCompleter, QFrame, QWidget
)
from PyQt6.QtCore import QDate, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon


# ==========================================================
# Searchable ComboBox
# ==========================================================

class SearchableComboBox(QComboBox):
    def __init__(self):
        super().__init__()
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.setMaxVisibleItems(10)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        completer = QCompleter(self.model(), self)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.setCompleter(completer)
        self.lineEdit().setPlaceholderText("Search...")

    def wheelEvent(self, event):
        event.ignore()


# ==========================================================
# Worker Threads
# ==========================================================

class UserLoadWorker(QThread):
    finished = pyqtSignal(list, object)

    def __init__(self, jira, project_key, load_current=False):
        super().__init__()
        self.jira = jira
        self.project_key = project_key
        self.load_current = load_current

    def run(self):
        users = self.jira.get_project_users(self.project_key)
        current_user = self.jira.get_current_user() if self.load_current else None
        self.finished.emit(users or [], current_user)


class PriorityLoadWorker(QThread):
    finished = pyqtSignal(list)

    def __init__(self, jira):
        super().__init__()
        self.jira = jira

    def run(self):
        priorities = self.jira.get_priorities()
        self.finished.emit(priorities or [])


# ==========================================================
# Style constants
# ==========================================================

LABEL_CSS = """
    QLabel {
        color: #2a2a45;
        font-size: 9px;
        font-weight: 700;
        letter-spacing: 2px;
        font-family: 'Segoe UI', sans-serif;
        background: transparent;
    }
"""

LINE_CSS = """
    QLineEdit {
        background-color: #0a0a14;
        border: 1px solid #1a1a2e;
        border-radius: 6px;
        color: #8888bb;
        font-size: 11px;
        font-family: 'Courier New', monospace;
        padding: 0px 10px;
        letter-spacing: 0.3px;
    }
    QLineEdit:focus { border: 1px solid #2a4a7c; color: #b0b0cc; }
    QLineEdit:read-only {
        color: #2a2a42;
        background-color: #070710;
        border: 1px solid #111128;
    }
"""

TEXT_CSS = """
    QTextEdit {
        background-color: #0a0a14;
        border: 1px solid #1a1a2e;
        border-radius: 6px;
        color: #8888bb;
        font-size: 11px;
        font-family: 'Courier New', monospace;
        padding: 6px 10px;
        letter-spacing: 0.3px;
    }
    QTextEdit:focus { border: 1px solid #2a4a7c; color: #b0b0cc; }
    QScrollBar:vertical {
        background: #07070f; width: 4px; border-radius: 2px;
    }
    QScrollBar::handle:vertical {
        background: #1e1e30; border-radius: 2px; min-height: 16px;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""

COMBO_CSS = """
    QComboBox {
        background-color: #0a0a14;
        border: 1px solid #1a1a2e;
        border-radius: 6px;
        color: #8888bb;
        font-size: 11px;
        font-family: 'Courier New', monospace;
        padding: 0px 10px;
        letter-spacing: 0.3px;
    }
    QComboBox:focus, QComboBox:hover { border: 1px solid #2a4a7c; }
    QComboBox::drop-down {
        subcontrol-origin: padding; subcontrol-position: top right;
        width: 24px; border: none; background: transparent;
    }
    QComboBox::down-arrow {
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid #333355;
        width: 0; height: 0;
    }
    QComboBox QAbstractItemView {
        background-color: #0a0a14;
        border: 1px solid #1a1a28;
        color: #7f9fff;
        font-size: 11px;
        font-family: 'Courier New', monospace;
        selection-background-color: #111a2e;
        selection-color: #4cc2ff;
        outline: none;
    }
    QComboBox QAbstractItemView::item {
        padding: 5px 10px;
        min-height: 22px;
        background-color: #0a0a14;
    }
    QComboBox QAbstractItemView::item:hover {
        background-color: #111a2e;
        color: #4cc2ff;
    }
"""

DATE_CSS = """
    QDateEdit {
        background-color: #0a0a14;
        border: 1px solid #1a1a2e;
        border-radius: 6px;
        color: #8888bb;
        font-size: 11px;
        font-family: 'Segoe UI', sans-serif;
        padding: 0px 10px;
    }
    QDateEdit:focus { border: 1px solid #2a4a7c; }
    QDateEdit::drop-down {
        subcontrol-origin: padding; subcontrol-position: top right;
        width: 24px; border: none; background: transparent;
    }
    QDateEdit::down-arrow {
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid #333355;
        width: 0; height: 0;
    }
"""


def _lbl(text):
    l = QLabel(text)
    l.setStyleSheet(LABEL_CSS)
    return l


def _divider():
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet("QFrame { background-color: #111120; border: none; }")
    return f


def _col(*widgets, spacing=5):
    vl = QVBoxLayout()
    vl.setSpacing(spacing)
    vl.setContentsMargins(0, 0, 0, 0)
    for w in widgets:
        vl.addWidget(w)
    return vl


# ==========================================================
# Bug Creation Dialog
# ==========================================================

class BugCreationDialog(QDialog):

    def __init__(self, project_key, summary, steps_text, jira_service, parent=None):
        super().__init__(parent)

        self.jira = jira_service
        self.project_key = project_key

        self.setWindowTitle("Create Bug Report")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedWidth(820)
        self.setMinimumHeight(600)
        self.setMaximumHeight(740)

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )

        self.setStyleSheet("""
            QDialog { background-color: #0d0d12; border: 1px solid #252535; }
            QFrame  { background-color: #0d0d12; }
            QLabel  { background: transparent; }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Top gradient accent bar ───────────
        accent_bar = QFrame()
        accent_bar.setFixedHeight(3)
        accent_bar.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0   #0d0d12,
                    stop:0.2 #4cc2ff,
                    stop:0.5 #7f9fff,
                    stop:0.8 #4cc2ff,
                    stop:1   #0d0d12
                );
                border: none;
            }
        """)
        root.addWidget(accent_bar)

        # ── Badge bar ─────────────────────────
        badge_bar = QFrame()
        badge_bar.setFixedHeight(36)
        badge_bar.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        bb_layout = QHBoxLayout(badge_bar)
        bb_layout.setContentsMargins(24, 0, 24, 0)

        badge = QLabel("◈  CREATE BUG REPORT")
        badge.setStyleSheet("""
            QLabel {
                color: #2a2a48;
                font-size: 8px;
                font-weight: 700;
                letter-spacing: 3px;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        bb_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        bb_layout.addStretch()
        root.addWidget(badge_bar)

        # ── Heading ───────────────────────────
        heading_frame = QFrame()
        heading_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        heading_layout = QVBoxLayout(heading_frame)
        heading_layout.setContentsMargins(24, 0, 24, 14)
        heading_layout.setSpacing(4)

        title = QLabel("Create Bug")
        title.setStyleSheet("""
            QLabel {
                color: #e8e8f0;
                font-size: 22px;
                font-weight: 300;
                letter-spacing: 0.5px;
                font-family: 'Segoe UI Light', 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        subtitle = QLabel("Fill in the details to file a new bug report")
        subtitle.setStyleSheet("""
            QLabel {
                color: #333355;
                font-size: 10px;
                font-weight: 500;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        heading_layout.addWidget(title)
        heading_layout.addWidget(subtitle)
        root.addWidget(heading_frame)

        # ── Separator ─────────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("QFrame { background-color: #16161e; border: none; }")
        root.addWidget(sep)

        # ── Scrollable form body ──────────────
        form_frame = QFrame()
        form_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        form_layout = QVBoxLayout(form_frame)
        form_layout.setContentsMargins(24, 16, 24, 8)
        form_layout.setSpacing(10)

        # Row 1: Project | Assignee | Issue Type
        self.project_display = QLineEdit(project_key)
        self.project_display.setReadOnly(True)
        self.project_display.setFixedHeight(30)
        self.project_display.setStyleSheet(LINE_CSS)

        self.assignee_dropdown = SearchableComboBox()
        self.assignee_dropdown.setFixedHeight(30)
        self.assignee_dropdown.addItem("Loading...")
        self.assignee_dropdown.setEnabled(False)
        self.assignee_dropdown.setStyleSheet(COMBO_CSS)

        self.issue_type = QLineEdit("Bug")
        self.issue_type.setReadOnly(True)
        self.issue_type.setFixedHeight(30)
        self.issue_type.setFixedWidth(80)
        self.issue_type.setStyleSheet(LINE_CSS)

        r1 = QHBoxLayout()
        r1.setSpacing(12)
        r1.addLayout(_col(_lbl("PROJECT"), self.project_display), stretch=0)
        r1.addLayout(_col(_lbl("ASSIGNEE"), self.assignee_dropdown), stretch=3)
        r1.addLayout(_col(_lbl("ISSUE TYPE"), self.issue_type), stretch=0)
        form_layout.addLayout(r1)

        # Summary
        self.summary_input = QLineEdit(summary)
        self.summary_input.setFixedHeight(30)
        self.summary_input.setFocus()
        self.summary_input.setStyleSheet(LINE_CSS)
        form_layout.addLayout(_col(_lbl("SUMMARY"), self.summary_input))

        # Description
        self.description_input = QTextEdit()
        self.description_input.setPlainText(steps_text)
        self.description_input.setFixedHeight(105)
        self.description_input.setStyleSheet(TEXT_CSS)
        form_layout.addLayout(_col(_lbl("DESCRIPTION"), self.description_input))

        # Expected | Actual
        self.expected_input = QTextEdit()
        self.expected_input.setFixedHeight(58)
        self.expected_input.setStyleSheet(TEXT_CSS)

        self.actual_input = QTextEdit()
        self.actual_input.setFixedHeight(58)
        self.actual_input.setStyleSheet(TEXT_CSS)

        ea = QHBoxLayout()
        ea.setSpacing(12)
        ea.addLayout(_col(_lbl("EXPECTED RESULT"), self.expected_input))
        ea.addLayout(_col(_lbl("ACTUAL RESULT"), self.actual_input))
        form_layout.addLayout(ea)

        # Reporter | Priority | Start Date | Due Date
        self.reporter_dropdown = SearchableComboBox()
        self.reporter_dropdown.setFixedHeight(30)
        self.reporter_dropdown.addItem("Loading...")
        self.reporter_dropdown.setEnabled(False)
        self.reporter_dropdown.setStyleSheet(COMBO_CSS)

        self.priority_dropdown = QComboBox()
        self.priority_dropdown.setFixedHeight(30)
        self.priority_dropdown.addItem("Loading...")
        self.priority_dropdown.setEnabled(False)
        self.priority_dropdown.setStyleSheet(COMBO_CSS)

        self.start_date = QDateEdit()
        self.start_date.setFixedHeight(30)
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate())
        self.start_date.setDisplayFormat("dd/MM/yyyy")
        self.start_date.setStyleSheet(DATE_CSS)

        self.end_date = QDateEdit()
        self.end_date.setFixedHeight(30)
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate().addDays(7))
        self.end_date.setDisplayFormat("dd/MM/yyyy")
        self.end_date.setStyleSheet(DATE_CSS)

        br = QHBoxLayout()
        br.setSpacing(12)
        br.addLayout(_col(_lbl("REPORTER"), self.reporter_dropdown), stretch=2)
        br.addLayout(_col(_lbl("PRIORITY"), self.priority_dropdown), stretch=1)
        br.addLayout(_col(_lbl("START DATE"), self.start_date), stretch=1)
        br.addLayout(_col(_lbl("DUE DATE"), self.end_date), stretch=1)
        form_layout.addLayout(br)

        root.addWidget(form_frame)
        root.addStretch()

        # ── Footer divider ────────────────────
        root.addSpacing(8)
        foot_div = QFrame()
        foot_div.setFixedHeight(1)
        foot_div.setStyleSheet("QFrame { background-color: #111120; border: none; }")
        root.addWidget(foot_div)
        root.addSpacing(14)

        # ── Footer buttons ────────────────────
        btn_frame = QFrame()
        btn_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        btn_row = QHBoxLayout(btn_frame)
        btn_row.setContentsMargins(24, 0, 24, 0)
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setFixedHeight(34)
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #111118;
                border: 1px solid #1e1e30;
                border-radius: 7px;
                padding: 0px 22px;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                color: #8888aa;
                letter-spacing: 0.5px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #141422;
                border-color: #4cc2ff;
                color: #4cc2ff;
            }
            QPushButton:pressed { background-color: #0e0e1c; }
        """)

        self.create_btn = QPushButton("▶   Create Bug")
        self.create_btn.setFixedHeight(34)
        self.create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.create_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a3a5c, stop:1 #1a2a4c
                );
                border: 1px solid #2a4a7c;
                border-radius: 7px;
                padding: 0px 22px;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                color: #4cc2ff;
                letter-spacing: 1px;
                min-width: 120px;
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
        """)

        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.create_btn)
        root.addWidget(btn_frame)
        root.addSpacing(16)

        self.cancel_btn.clicked.connect(self.reject)
        self.create_btn.clicked.connect(self.validate_and_accept)

        self.load_users_async()
        self.load_priorities_async()

    # ======================================================
    # Async Loading
    # ======================================================

    def load_users_async(self):
        self.assignee_worker = UserLoadWorker(self.jira, self.project_key, False)
        self.assignee_worker.finished.connect(
            lambda users, current: self.populate_dropdown(self.assignee_dropdown, users, None)
        )
        self.assignee_worker.start()

        self.reporter_worker = UserLoadWorker(self.jira, self.project_key, True)
        self.reporter_worker.finished.connect(
            lambda users, current: self.populate_dropdown(self.reporter_dropdown, users, current)
        )
        self.reporter_worker.start()

    def load_priorities_async(self):
        self.priority_worker = PriorityLoadWorker(self.jira)
        self.priority_worker.finished.connect(self.populate_priorities)
        self.priority_worker.start()

    # ======================================================
    # Populate Methods
    # ======================================================

    def populate_dropdown(self, dropdown, users, current_user):
        dropdown.clear()
        dropdown.setEnabled(True)
        if not users:
            dropdown.addItem("Unassigned", None)
            return
        current_id = current_user.get("accountId") if current_user else None
        for user in users:
            name = user.get("displayName")
            account_id = user.get("accountId")
            dropdown.addItem(name, account_id)
            if current_id and account_id == current_id:
                dropdown.setCurrentText(name)

    def populate_priorities(self, priorities):
        self.priority_dropdown.clear()
        self.priority_dropdown.setEnabled(True)
        if priorities:
            for p in priorities:
                self.priority_dropdown.addItem(p.get("name"))
        else:
            self.priority_dropdown.addItems(["Low", "Medium", "High", "Highest"])
        self.priority_dropdown.setCurrentText("Medium")

    # ======================================================
    # Validation
    # ======================================================

    def validate_and_accept(self):
        if not self.summary_input.text().strip():
            QMessageBox.warning(self, "Validation Error", "Summary cannot be empty.")
            return
        if not self.description_input.toPlainText().strip():
            QMessageBox.warning(self, "Validation Error", "Description cannot be empty.")
            return
        if self.end_date.date() < self.start_date.date():
            QMessageBox.warning(self, "Validation Error", "Due date cannot be before start date.")
            return
        self.accept()

    # ======================================================
    # Return Form Data
    # ======================================================

    def get_form_data(self):
        return {
            "summary":     self.summary_input.text().strip(),
            "description": self.description_input.toPlainText().strip(),
            "expected":    self.expected_input.toPlainText().strip(),
            "actual":      self.actual_input.toPlainText().strip(),
            "priority":    self.priority_dropdown.currentText(),
            "assignee":    self.assignee_dropdown.currentData(),
            "reporter":    self.reporter_dropdown.currentData(),
            "start_date":  self.start_date.date().toString("yyyy-MM-dd"),
            "due_date":    self.end_date.date().toString("yyyy-MM-dd"),
        }