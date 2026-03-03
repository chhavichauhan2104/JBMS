from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QFrame
)
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QIcon, QPalette, QColor


class LoadingDialog(QDialog):

    def __init__(self, message="Please wait...", parent=None, show_cancel=False):
        super().__init__(parent)

        self.setWindowTitle("JBMS")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

        # Native title bar — minimize + close only, NO maximize
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint
        )

        self._drag_pos = QPoint()

        base_height = 130 if not show_cancel else 195
        self.setFixedSize(400, base_height)

        self.setAutoFillBackground(True)
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, QColor("#12121a"))
        self.setPalette(pal)

        self.setStyleSheet("""
            QDialog { background-color: #12121a; }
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

        # Badge — cyan label matching RegressionProgressDialog
        badge = QLabel("PLEASE WAIT")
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
        self.label = QLabel(message)
        self.label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.label.setWordWrap(True)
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

        # Animated sub-label — matches RegressionProgressDialog's "ANALYZING..."
        self.sub_label = QLabel("PROCESSING")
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

        # Progress bar — same gradient as RegressionProgressDialog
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

        # Optional cancel button
        if show_cancel:
            body_layout.addSpacing(14)

            div = QFrame()
            div.setFixedHeight(1)
            div.setStyleSheet("QFrame { background-color: #1e1e2e; border: none; }")
            body_layout.addWidget(div)

            body_layout.addSpacing(14)

            btn_row = QHBoxLayout()
            btn_row.addStretch()

            cancel_btn = QPushButton("Cancel")
            cancel_btn.setFixedSize(100, 30)
            cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            cancel_btn.setStyleSheet("""
                QPushButton {
                    background-color: #1a1a28;
                    border: 1px solid #2a2a40;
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
                QPushButton:pressed { background-color: #0e0e1c; }
            """)
            cancel_btn.clicked.connect(self.reject)
            btn_row.addWidget(cancel_btn)
            btn_row.addStretch()
            body_layout.addLayout(btn_row)

        root.addWidget(body)

        # Dot animation
        self._dot_count = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(600)

    # ── Animation ─────────────────────────────────────────────
    def _tick(self):
        dots = "." * (self._dot_count % 4)
        self.sub_label.setText(f"PROCESSING{dots}")
        self._dot_count += 1

    # ── Draggable by dialog body ───────────────────────────────
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and not self._drag_pos.isNull():
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = QPoint()

    # ── Public API ────────────────────────────────────────────
    def set_message(self, text: str):
        self.label.setText(text)
