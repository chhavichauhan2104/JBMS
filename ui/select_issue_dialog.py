from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QListWidget, QPushButton, QHBoxLayout,
    QLineEdit, QFrame, QListWidgetItem
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon


class SelectIssueDialog(QDialog):

    def __init__(self, issue_keys, parent=None):
        super().__init__(parent)

        self.issue_keys = issue_keys

        self.setWindowTitle("JBMS")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedSize(340, 340)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )

        self.setStyleSheet("QDialog { background-color: #0e0e10; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(0)

        # ── Title ──────────────────────────────────────────────────────────
        title = QLabel("Choose Jira Issue")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "color: #e0e0e8; font-size: 14px; font-weight: 600; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(title)

        layout.addSpacing(4)

        subtitle = QLabel("Search or select a bug ID from the list")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(
            "color: #44444e; font-size: 11px; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(subtitle)

        layout.addSpacing(16)

        # ── Search box ─────────────────────────────────────────────────────
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search bug key...")
        self.search_box.setFixedHeight(32)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background-color: #141416;
                border: 1px solid #222226;
                border-radius: 7px;
                padding: 0px 10px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                color: #d0d0d8;
            }
            QLineEdit:focus {
                border: 1px solid #3a8ef6;
            }
        """)
        layout.addWidget(self.search_box)

        layout.addSpacing(8)

        # ── List widget ────────────────────────────────────────────────────
        self.issue_list = QListWidget()
        self.issue_list.setStyleSheet("""
            QListWidget {
                background-color: #141416;
                border: 1px solid #222226;
                border-radius: 7px;
                color: #d0d0d8;
                font-size: 13px;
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
                background: #111113;
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background: #2e2e36;
                border-radius: 3px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0px; }
        """)

        for key in issue_keys:
            self.issue_list.addItem(key)

        layout.addWidget(self.issue_list)

        layout.addSpacing(14)

        # ── Divider ────────────────────────────────────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: #1e1e24; border: none;")
        layout.addWidget(div)

        layout.addSpacing(14)

        # ── Buttons ────────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.ok_btn = QPushButton("OK")
        self.ok_btn.setFixedHeight(34)
        self.ok_btn.setDefault(True)
        self.ok_btn.setEnabled(False)
        self.ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ok_btn.setStyleSheet("""
            QPushButton {
                background-color: #0d2a45;
                border: 1px solid #3a8ef6;
                border-radius: 7px;
                padding: 0px 20px;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
                color: #7cb8ff;
                min-width: 70px;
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

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(34)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #17171a;
                border: 1px solid #2e2e34;
                border-radius: 7px;
                padding: 0px 20px;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
                color: #b0b0bc;
                min-width: 70px;
            }
            QPushButton:hover {
                background-color: #1e1e24;
                border: 1px solid #3a8ef6;
                color: #e0e0e8;
            }
        """)

        self.ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.ok_btn)
        btn_row.addWidget(cancel_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # ── Connections ────────────────────────────────────────────────────
        self.search_box.textChanged.connect(self.filter_list)
        self.issue_list.itemSelectionChanged.connect(self.toggle_ok)
        self.issue_list.itemDoubleClicked.connect(self.accept)

    # ── Filter list on search ──────────────────────────────────────────────
    def filter_list(self, text):
        for i in range(self.issue_list.count()):
            item = self.issue_list.item(i)
            item.setHidden(text.lower() not in item.text().lower())

    # ── Enable OK only when something is selected ──────────────────────────
    def toggle_ok(self):
        self.ok_btn.setEnabled(self.issue_list.currentItem() is not None)

    # ── Return selected issue ──────────────────────────────────────────────
    def get_selected_issue(self):
        item = self.issue_list.currentItem()
        return item.text() if item else ""