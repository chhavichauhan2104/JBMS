from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPalette, QColor


class ReviewModeDialog(QDialog):

    def __init__(self, issue_key, status, parent=None):
        super().__init__(parent)

        self.review_choice = None
        self.issue_key = issue_key
        self.status = status

        self.setWindowTitle("")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Dialog
        )
        self.setFixedSize(380, 270)

        # Force solid background for frameless window
        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, QColor("#0d0d12"))
        self.setPalette(pal)

        self.setStyleSheet("""
            QDialog {
                background-color: #0d0d12;
                border: 1px solid #252535;
            }
            QFrame {
                background-color: #0d0d12;
            }
            QLabel {
                background: transparent;
            }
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
        badge_bar.setFixedHeight(40)
        badge_bar.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        badge_layout = QHBoxLayout(badge_bar)
        badge_layout.setContentsMargins(20, 0, 20, 0)

        badge = QLabel("◈  TEST EXECUTION RESULT")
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
        badge_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(badge_bar)

        # ── Separator ─────────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("QFrame { background-color: #16161e; border: none; }")
        root.addWidget(sep)

        # ── Body ──────────────────────────────
        body = QFrame()
        body.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(28, 20, 28, 20)
        body_layout.setSpacing(0)

        # Result badge
        if status == 0:
            result_text  = "✓  TEST PASSED"
            result_color = "#3de89a"
            badge_bg     = "rgba(61,232,154,0.08)"
            badge_border = "rgba(61,232,154,0.25)"
        else:
            result_text  = "✗  TEST FAILED"
            result_color = "#ff5f72"
            badge_bg     = "rgba(255,95,114,0.08)"
            badge_border = "rgba(255,95,114,0.25)"

        result_wrap = QHBoxLayout()
        result_wrap.addStretch()

        result_pill = QLabel(result_text)
        result_pill.setFixedHeight(32)
        result_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_pill.setStyleSheet(f"""
            QLabel {{
                color: {result_color};
                font-weight: 700;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
                letter-spacing: 2px;
                background-color: {badge_bg};
                border: 1px solid {badge_border};
                border-radius: 8px;
                padding: 0 18px;
            }}
        """)
        result_wrap.addWidget(result_pill)
        result_wrap.addStretch()
        body_layout.addLayout(result_wrap)

        body_layout.addSpacing(14)

        # Issue key
        issue_label = QLabel(f"Issue:  {issue_key}")
        issue_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        issue_label.setStyleSheet("""
            QLabel {
                color: #4c6aaa;
                font-size: 11px;
                font-family: 'Courier New', monospace;
                letter-spacing: 0.5px;
                background: transparent;
            }
        """)
        body_layout.addWidget(issue_label)

        body_layout.addSpacing(4)

        # Subtitle
        info = QLabel("Choose how you'd like to review this result")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setStyleSheet("""
            QLabel {
                color: #252540;
                font-size: 10px;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        body_layout.addWidget(info)

        body_layout.addSpacing(18)

        # ── Divider ───────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("QFrame { background-color: #111120; border: none; }")
        body_layout.addWidget(div)

        body_layout.addSpacing(16)

        # ── Main buttons ──────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        manual_btn = QPushButton("Manual Review")
        manual_btn.setFixedHeight(34)
        manual_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        manual_btn.setStyleSheet("""
            QPushButton {
                background-color: #111118;
                border: 1px solid #1e1e30;
                border-radius: 7px;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                color: #8888aa;
                letter-spacing: 0.5px;
            }
            QPushButton:hover {
                background-color: #141422;
                border-color: #4cc2ff;
                color: #4cc2ff;
            }
            QPushButton:pressed { background-color: #0e0e1c; }
        """)
        manual_btn.clicked.connect(self.select_manual)

        auto_btn = QPushButton("Automated Review")
        auto_btn.setFixedHeight(34)
        auto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        auto_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a3a5c, stop:1 #1a2a4c
                );
                border: 1px solid #2a4a7c;
                border-radius: 7px;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                color: #4cc2ff;
                letter-spacing: 0.5px;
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
        auto_btn.clicked.connect(self.select_auto)

        btn_row.addWidget(manual_btn)
        btn_row.addWidget(auto_btn)
        body_layout.addLayout(btn_row)

        body_layout.addSpacing(10)

        # ── Cancel ────────────────────────────
        cancel_row = QHBoxLayout()
        cancel_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(24)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                font-size: 10px;
                font-family: 'Segoe UI', sans-serif;
                color: #252540;
                padding: 0 8px;
                letter-spacing: 0.5px;
            }
            QPushButton:hover { color: #555570; }
        """)
        cancel_btn.clicked.connect(self.reject)
        cancel_row.addWidget(cancel_btn)
        cancel_row.addStretch()
        body_layout.addLayout(cancel_row)

        root.addWidget(body)

    # ── Slots ─────────────────────────────────
    def select_manual(self):
        self.review_choice = "manual"
        self.accept()

    def select_auto(self):
        self.review_choice = "auto"
        self.accept()