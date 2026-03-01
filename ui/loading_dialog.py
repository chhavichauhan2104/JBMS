from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QFrame, QWidget
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QPalette, QColor


class LoadingDialog(QDialog):

    def __init__(self, message="Please wait...", parent=None, show_cancel=False):
        super().__init__(parent)

        self.setWindowTitle("")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Dialog
        )

        base_height = 155 if not show_cancel else 200
        self.setFixedSize(340, base_height)

        # Force solid background via palette so frameless window renders correctly
        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, QColor("#0d0d12"))
        self.setPalette(pal)

        # Global stylesheet — explicit on every widget type
        self.setStyleSheet("""
            QDialog {
                background-color: #0d0d12;
                border: 1px solid #252535;
            }
            QWidget {
                background-color: #0d0d12;
                color: #9090b8;
            }
            QLabel {
                background-color: transparent;
                color: #9090b8;
            }
            QFrame {
                background-color: #0d0d12;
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
        badge_bar.setFixedHeight(36)
        badge_bar.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        badge_layout = QHBoxLayout(badge_bar)
        badge_layout.setContentsMargins(20, 0, 20, 0)

        badge = QLabel("◈  PLEASE WAIT")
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
        body_layout.setContentsMargins(24, 18, 24, 18)
        body_layout.setSpacing(6)

        # Main message label
        self.label = QLabel(message)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setWordWrap(True)
        self.label.setStyleSheet("""
            QLabel {
                color: #a0a0c8;
                font-size: 12px;
                font-weight: 500;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
                letter-spacing: 0.3px;
            }
        """)
        body_layout.addWidget(self.label)

        # Animated sub-label
        self.sub_label = QLabel("PROCESSING")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_label.setStyleSheet("""
            QLabel {
                color: #2a2a48;
                font-size: 8px;
                letter-spacing: 2.5px;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        body_layout.addWidget(self.sub_label)

        body_layout.addSpacing(6)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(3)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 2px;
                background-color: #111120;
            }
            QProgressBar::chunk {
                border-radius: 2px;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0   #1a3a5c,
                    stop:0.5 #4cc2ff,
                    stop:1   #1a3a5c
                );
            }
        """)
        body_layout.addWidget(self.progress)

        # Optional cancel button
        if show_cancel:
            body_layout.addSpacing(10)

            div = QFrame()
            div.setFixedHeight(1)
            div.setStyleSheet("QFrame { background-color: #111120; border: none; }")
            body_layout.addWidget(div)

            body_layout.addSpacing(10)

            btn_row = QHBoxLayout()
            btn_row.addStretch()

            cancel_btn = QPushButton("Cancel")
            cancel_btn.setFixedHeight(30)
            cancel_btn.setFixedWidth(100)
            cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            cancel_btn.setStyleSheet("""
                QPushButton {
                    background-color: #111118;
                    border: 1px solid #1e1e30;
                    border-radius: 6px;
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
                QPushButton:pressed {
                    background-color: #0e0e1c;
                }
            """)
            cancel_btn.clicked.connect(self.reject)
            btn_row.addWidget(cancel_btn)
            btn_row.addStretch()
            body_layout.addLayout(btn_row)

        root.addWidget(body)

        # ── Dot animation ─────────────────────
        self._dot_count = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(550)

    def _tick(self):
        dots = "." * (self._dot_count % 4)
        self.sub_label.setText(f"PROCESSING{dots}")
        self._dot_count += 1

    def set_message(self, text: str):
        self.label.setText(text)