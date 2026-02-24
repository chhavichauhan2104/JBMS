from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon


class LoadingDialog(QDialog):

    def __init__(self, message="Please wait...", parent=None, show_cancel=False):
        super().__init__(parent)

        self.setWindowTitle("Please Wait")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedSize(320, 100 if not show_cancel else 140)

        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint
        )
        self.setStyleSheet("QDialog { background-color: #0e0e10; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 18, 28, 18)
        layout.setSpacing(6)

        # ── Main message ───────────────────────────────────────────────────
        self.label = QLabel(message)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet(
            "color: #e0e0e8; font-size: 13px; font-weight: 500; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(self.label)

        # ── Animated sub-label ─────────────────────────────────────────────
        self.sub_label = QLabel("LOADING")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_label.setStyleSheet(
            "color: #44444e; font-size: 10px; letter-spacing: 1.4px; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(self.sub_label)

        # ── Progress bar ───────────────────────────────────────────────────
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 2px;
                background-color: #1c1c20;
            }
            QProgressBar::chunk {
                border-radius: 2px;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0   #3a8ef6,
                    stop:0.5 #7c5cfc,
                    stop:1   #3a8ef6
                );
            }
        """)
        layout.addWidget(self.progress)

        # ── Optional cancel button ─────────────────────────────────────────
        if show_cancel:
            layout.addSpacing(8)
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            cancel_btn = QPushButton("Cancel")
            cancel_btn.setFixedHeight(30)
            cancel_btn.setStyleSheet("""
                QPushButton {
                    background-color: #17171a;
                    border: 1px solid #2e2e34;
                    border-radius: 6px;
                    padding: 0px 18px;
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
            cancel_btn.clicked.connect(self.reject)
            btn_row.addWidget(cancel_btn)
            btn_row.addStretch()
            layout.addLayout(btn_row)

        # ── Dot animation ──────────────────────────────────────────────────
        self._dot_count = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(550)

    def _tick(self):
        dots = "." * (self._dot_count % 4)
        self.sub_label.setText(f"LOADING{dots}")
        self._dot_count += 1

    def set_message(self, text: str):
        self.label.setText(text)