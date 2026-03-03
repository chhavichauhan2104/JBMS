from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QProgressBar, QFrame
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QPalette, QColor


class RegressionProgressDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Regression Suite")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

        # ✅ Native Windows title bar with minimize + close
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint
        )

        self.setFixedSize(400, 130)

        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, QColor("#12121a"))
        self.setPalette(pal)

        self.setStyleSheet("""
            QDialog {
                background-color: #12121a;
            }
            QFrame  { background-color: #12121a; }
            QLabel  { background: transparent; }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        body = QFrame()
        body.setStyleSheet("QFrame { background-color: #12121a; border: none; }")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(28, 20, 28, 20)
        body_layout.setSpacing(4)

        # Badge
        badge = QLabel("REGRESSION SUITE")
        badge.setAlignment(Qt.AlignmentFlag.AlignLeft)
        badge.setStyleSheet("""
            QLabel {
                color: #4cc2ff;
                font-size: 8px;
                font-weight: 700;
                letter-spacing: 3px;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        body_layout.addWidget(badge)
        body_layout.addSpacing(6)

        # Main message
        self.label = QLabel("Running regression suite. Please wait…")
        self.label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.label.setStyleSheet("""
            QLabel {
                color: #e8e8f0;
                font-size: 14px;
                font-weight: 600;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        body_layout.addWidget(self.label)
        body_layout.addSpacing(2)

        # Animated sub-label
        self.sub_label = QLabel("ANALYZING")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.sub_label.setStyleSheet("""
            QLabel {
                color: #4cc2ff;
                font-size: 8px;
                font-weight: 600;
                letter-spacing: 2.5px;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        body_layout.addWidget(self.sub_label)
        body_layout.addSpacing(10)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 2px;
                background-color: #1e1e2e;
            }
            QProgressBar::chunk {
                border-radius: 2px;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0   #0d4a6e,
                    stop:0.4 #4cc2ff,
                    stop:0.6 #7fe0ff,
                    stop:1   #0d4a6e
                );
            }
        """)
        body_layout.addWidget(self.progress)
        root.addWidget(body)

        self._dot_count = 0
        self._dot_timer = QTimer(self)
        self._dot_timer.timeout.connect(self._tick_dots)
        self._dot_timer.start(600)

    def _tick_dots(self):
        dots = "." * (self._dot_count % 4)
        self.sub_label.setText(f"ANALYZING{dots}")
        self._dot_count += 1

    def set_message(self, text: str):
        self.label.setText(text)