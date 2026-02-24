from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QProgressBar, QFrame
)
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QIcon, QFont


class RegressionProgressDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Executing Regression Suite")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedSize(400, 130)  # Fixed size disables both resize AND maximize

        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
            # Omitting WindowMaximizeButtonHint disables maximize
        )

        self.setStyleSheet("""
        QDialog {
            background-color: #0e0e10;
            border: 1px solid #2a2a2e;
            border-radius: 10px;
        }

        QLabel#title_label {
            color: #e0e0e0;
            font-size: 13px;
            font-family: "Segoe UI", "SF Pro Display", sans-serif;
            font-weight: 500;
            letter-spacing: 0.3px;
        }

        QLabel#sub_label {
            color: #555560;
            font-size: 10px;
            font-family: "Segoe UI", "SF Pro Display", sans-serif;
            letter-spacing: 1.2px;
            text-transform: uppercase;
        }

        QProgressBar {
            border: none;
            border-radius: 3px;
            background-color: #1c1c20;
            height: 4px;
            text-align: center;
        }

        QProgressBar::chunk {
            border-radius: 3px;
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0   #3a8ef6,
                stop:0.5 #7c5cfc,
                stop:1   #3a8ef6
            );
        }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(10)

        # Main label
        self.label = QLabel("Running regression suite. Please wait…")
        self.label.setObjectName("title_label")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label)

        # Subtle sub-label
        self.sub_label = QLabel("ANALYZING")
        self.sub_label.setObjectName("sub_label")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.sub_label)

        layout.addSpacing(4)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)       # Indeterminate
        self.progress.setFixedHeight(4)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)

        # Animate the sub-label dots for a polished feel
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