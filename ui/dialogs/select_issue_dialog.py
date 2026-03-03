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

        self.setWindowTitle("Select Issue")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )
        self.setFixedSize(400, 420)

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
        bb_layout.setContentsMargins(20, 0, 20, 0)

        badge = QLabel("◈  CHOOSE JIRA ISSUE")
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
        heading_layout.setContentsMargins(28, 0, 28, 14)
        heading_layout.setSpacing(4)

        title = QLabel("Select a Bug ID")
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

        subtitle = QLabel("Search or select a bug ID from the list")
        subtitle.setStyleSheet("""
            QLabel {
                color: #333355;
                font-size: 10px;
                font-weight: 500;
                letter-spacing: 0.3px;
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
        root.addSpacing(16)

        # ── Search box ────────────────────────
        search_wrapper = QFrame()
        search_wrapper.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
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
        """)
        search_layout.addWidget(self.search_box)
        root.addWidget(search_wrapper)
        root.addSpacing(10)

        # ── List widget ───────────────────────
        list_wrapper = QFrame()
        list_wrapper.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        list_layout = QHBoxLayout(list_wrapper)
        list_layout.setContentsMargins(24, 0, 24, 0)

        self.issue_list = QListWidget()
        self.issue_list.setStyleSheet("""
            QListWidget {
                background-color: #0a0a12;
                border: 1px solid #1a1a28;
                border-radius: 8px;
                color: #7f9fff;
                font-size: 12px;
                font-family: 'Courier New', 'Consolas', monospace;
                outline: none;
                padding: 6px 0;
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

        for key in issue_keys:
            self.issue_list.addItem(key)

        list_layout.addWidget(self.issue_list)
        root.addWidget(list_wrapper)
        root.addSpacing(16)

        # ── Divider ───────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("QFrame { background-color: #111120; border: none; }")
        root.addWidget(div)
        root.addSpacing(16)

        # ── Buttons ───────────────────────────
        btn_frame = QFrame()
        btn_frame.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        btn_row = QHBoxLayout(btn_frame)
        btn_row.setContentsMargins(24, 0, 24, 0)
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.ok_btn = QPushButton("Confirm")
        self.ok_btn.setFixedHeight(34)
        self.ok_btn.setDefault(True)
        self.ok_btn.setEnabled(False)
        self.ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ok_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a3a5c, stop:1 #1a2a4c
                );
                border: 1px solid #2a4a7c;
                border-radius: 7px;
                padding: 0px 24px;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                color: #4cc2ff;
                letter-spacing: 1px;
                min-width: 90px;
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

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(34)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #111118;
                border: 1px solid #1e1e30;
                border-radius: 7px;
                padding: 0px 24px;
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

        self.ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.ok_btn)
        btn_row.addWidget(cancel_btn)
        btn_row.addStretch()
        root.addWidget(btn_frame)
        root.addSpacing(20)

        # ── Connections ───────────────────────
        self.search_box.textChanged.connect(self.filter_list)
        self.issue_list.itemSelectionChanged.connect(self.toggle_ok)
        self.issue_list.itemDoubleClicked.connect(self.accept)

    # ── Filter list on search ─────────────────
    def filter_list(self, text):
        for i in range(self.issue_list.count()):
            item = self.issue_list.item(i)
            item.setHidden(text.lower() not in item.text().lower())

    # ── Enable OK only when something selected ─
    def toggle_ok(self):
        self.ok_btn.setEnabled(self.issue_list.currentItem() is not None)

    # ── Return selected issue ─────────────────
    def get_selected_issue(self):
        item = self.issue_list.currentItem()
        return item.text() if item else ""