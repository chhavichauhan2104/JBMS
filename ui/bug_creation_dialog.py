from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QTextEdit, QPushButton,
    QComboBox, QDateEdit, QMessageBox, QCompleter, QFrame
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

LABEL_CSS = (
    "color: #4a4a58; font-size: 10px; letter-spacing: 1.1px; "
    "font-family: 'Segoe UI', sans-serif; background: transparent;"
)

_field_base = """
    background-color: #141416;
    border: 1px solid #202024;
    border-radius: 6px;
    color: #d0d0d8;
    font-size: 12px;
    font-family: 'Segoe UI', sans-serif;
"""

LINE_CSS = f"""
    QLineEdit {{ {_field_base} padding: 0px 10px; }}
    QLineEdit:focus {{ border: 1px solid #3a8ef6; }}
    QLineEdit:read-only {{
        color: #3a3a46;
        background-color: #0f0f11;
        border: 1px solid #191920;
    }}
"""

TEXT_CSS = f"""
    QTextEdit {{ {_field_base} padding: 6px 10px; }}
    QTextEdit:focus {{ border: 1px solid #3a8ef6; }}
    QScrollBar:vertical {{
        background: #0f0f11; width: 4px; border-radius: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: #282830; border-radius: 2px; min-height: 16px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""

_dropdown_shared = f"""
    background-color: #141416;
    border: 1px solid #202024;
    border-radius: 6px;
    color: #d0d0d8;
    font-size: 12px;
    font-family: 'Segoe UI', sans-serif;
    padding: 0px 10px;
"""

COMBO_CSS = f"""
    QComboBox {{ {_dropdown_shared} }}
    QComboBox:focus, QComboBox:hover {{ border: 1px solid #3a8ef6; }}
    QComboBox::drop-down {{
        subcontrol-origin: padding; subcontrol-position: top right;
        width: 26px; border-left: 1px solid #1e1e24;
        border-top-right-radius: 6px; border-bottom-right-radius: 6px;
        background-color: #18181c;
    }}
    QComboBox::down-arrow {{
        width: 0; height: 0;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid #50505e;
    }}
    QComboBox QAbstractItemView {{
        background-color: #141416; border: 1px solid #2a2a2e;
        color: #d0d0d8; font-size: 12px;
        selection-background-color: #1a3a60; selection-color: #7cb8ff;
        outline: none;
    }}
    QComboBox QAbstractItemView::item {{ padding: 5px 10px; min-height: 22px; }}
"""

DATE_CSS = f"""
    QDateEdit {{ {_dropdown_shared} }}
    QDateEdit:focus {{ border: 1px solid #3a8ef6; }}
    QDateEdit::drop-down {{
        subcontrol-origin: padding; subcontrol-position: top right;
        width: 26px; border-left: 1px solid #1e1e24;
        border-top-right-radius: 6px; border-bottom-right-radius: 6px;
        background-color: #18181c;
    }}
    QDateEdit::down-arrow {{
        width: 0; height: 0;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid #50505e;
    }}
"""


def _lbl(text):
    l = QLabel(text)
    l.setStyleSheet(LABEL_CSS)
    return l


def _divider():
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet("background-color: #191920; border: none;")
    return f


def _col(*widgets, spacing=4):
    """Helper: vertical layout for label + field pairs."""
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

        self.setWindowTitle("Create Bug")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedWidth(800)
        self.setMinimumHeight(580)
        self.setMaximumHeight(720)

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setStyleSheet("QDialog { background-color: #0e0e10; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 20, 26, 18)
        root.setSpacing(0)

        # ── Header ─────────────────────────────────────────────────────────
        hdr = QLabel("Create Bug")
        hdr.setStyleSheet(
            "color: #e8e8f0; font-size: 15px; font-weight: 600; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        root.addWidget(hdr)

        sub = QLabel("Fill in the details to file a new bug report")
        sub.setStyleSheet(
            "color: #40404e; font-size: 11px; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        root.addWidget(sub)

        root.addSpacing(14)
        root.addWidget(_divider())
        root.addSpacing(14)

        # ── Row 1: Project (narrow) | Assignee (wide) | Issue Type (narrow) ─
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

        root.addLayout(r1)
        root.addSpacing(11)

        # ── Summary ────────────────────────────────────────────────────────
        self.summary_input = QLineEdit(summary)
        self.summary_input.setFixedHeight(30)
        self.summary_input.setFocus()
        self.summary_input.setStyleSheet(LINE_CSS)

        root.addLayout(_col(_lbl("SUMMARY"), self.summary_input))
        root.addSpacing(11)

        # ── Description ────────────────────────────────────────────────────
        self.description_input = QTextEdit()
        self.description_input.setPlainText(steps_text)
        self.description_input.setFixedHeight(105)
        self.description_input.setStyleSheet(TEXT_CSS)

        root.addLayout(_col(_lbl("DESCRIPTION"), self.description_input))
        root.addSpacing(11)

        # ── Expected | Actual (side by side, compact) ──────────────────────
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
        root.addLayout(ea)
        root.addSpacing(11)

        # ── Reporter | Priority | Start Date | Due Date ────────────────────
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
        root.addLayout(br)

        root.addStretch()

        # ── Footer ─────────────────────────────────────────────────────────
        root.addSpacing(14)
        root.addWidget(_divider())
        root.addSpacing(14)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setFixedHeight(34)
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #17171a; border: 1px solid #2e2e34;
                border-radius: 7px; padding: 0px 22px; font-size: 13px;
                font-family: 'Segoe UI', sans-serif; color: #b0b0bc; min-width: 90px;
            }
            QPushButton:hover {
                background-color: #1e1e24; border: 1px solid #3a8ef6; color: #e0e0e8;
            }
        """)

        self.create_btn = QPushButton("Create Bug")
        self.create_btn.setFixedHeight(34)
        self.create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.create_btn.setStyleSheet("""
            QPushButton {
                background-color: #0d2a45; border: 1px solid #3a8ef6;
                border-radius: 7px; padding: 0px 22px; font-size: 13px;
                font-family: 'Segoe UI', sans-serif; color: #7cb8ff; min-width: 110px;
            }
            QPushButton:hover {
                background-color: #4cc2ff; border: 1px solid #4cc2ff; color: #0a0a0a;
            }
            QPushButton:pressed { background-color: #2aa8e8; }
        """)

        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.create_btn)
        root.addLayout(btn_row)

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