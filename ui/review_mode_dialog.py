from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon


class ReviewModeDialog(QDialog):

    def __init__(self, issue_key, status, parent=None):
        super().__init__(parent)

        self.review_choice = None
        self.issue_key = issue_key
        self.status = status

        self.setWindowTitle("Test Execution Result")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedSize(340, 210)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setStyleSheet("QDialog { background-color: #0e0e10; }")

        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(26, 22, 26, 20)

        # ── Result label ───────────────────────────────────────────────────
        if status == 0:
            result_text  = "TEST PASSED"
            result_color = "#3ecf74"
        else:
            result_text  = "TEST FAILED"
            result_color = "#f05c5c"

        result_label = QLabel(result_text)
        result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_label.setStyleSheet(
            f"color: {result_color}; font-weight: 700; font-size: 17px; "
            f"font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(result_label)

        layout.addSpacing(5)
        
        layout.addSpacing(4)

        issue_label = QLabel(f"Issue: {issue_key}")
        issue_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        issue_label.setStyleSheet(
            "color: #7a7a86; font-size: 10px; "
            "font-family: 'Consolas', monospace; background: transparent;"
        )
        layout.addWidget(issue_label)

        info = QLabel("Choose how you'd like to review this result")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setStyleSheet(
            "color: #44444e; font-size: 11px; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(info)

        layout.addSpacing(16)

        # ── Divider ────────────────────────────────────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("QFrame { background-color: #1e1e24; border: none; }")
        layout.addWidget(div)

        layout.addSpacing(16)

        # ── Main buttons ───────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        manual_btn = QPushButton("Manual Review")
        manual_btn.setFixedHeight(34)
        manual_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        manual_btn.setStyleSheet("""
            QPushButton {
                background-color: #17171a;
                border: 1px solid #2e2e34;
                border-radius: 7px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                color: #b0b0bc;
            }
            QPushButton:hover {
                background-color: #1e1e24;
                border: 1px solid #3a8ef6;
                color: #e0e0e8;
            }
        """)
        manual_btn.clicked.connect(self.select_manual)

        auto_btn = QPushButton("Automated Review")
        auto_btn.setFixedHeight(34)
        auto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        auto_btn.setStyleSheet("""
            QPushButton {
                background-color: #0d2a45;
                border: 1px solid #3a8ef6;
                border-radius: 7px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                color: #7cb8ff;
            }
            QPushButton:hover {
                background-color: #4cc2ff;
                border: 1px solid #4cc2ff;
                color: #0a0a0a;
            }
            QPushButton:pressed { background-color: #2aa8e8; }
        """)
        auto_btn.clicked.connect(self.select_auto)

        btn_row.addWidget(manual_btn)
        btn_row.addWidget(auto_btn)
        layout.addLayout(btn_row)

        layout.addSpacing(10)

        # ── Cancel ─────────────────────────────────────────────────────────
        cancel_row = QHBoxLayout()
        cancel_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(26)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                color: #3a3a46;
                padding: 0px 8px;
            }
            QPushButton:hover { color: #888890; }
        """)
        cancel_btn.clicked.connect(self.reject)
        cancel_row.addWidget(cancel_btn)
        cancel_row.addStretch()
        layout.addLayout(cancel_row)

    # ── Slots ──────────────────────────────────────────────────────────────
    def select_manual(self):
        self.review_choice = "manual"
        self.accept()

    def select_auto(self):
        self.review_choice = "auto"
        self.accept()