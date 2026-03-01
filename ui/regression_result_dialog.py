import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame, QWidget
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QIcon, QDesktopServices


class StatCard(QFrame):
    """A single stat card with label + value."""

    def __init__(self, label, value, accent_color="#4cc2ff", parent=None):
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setFixedHeight(74)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)

        val_label = QLabel(value)
        val_label.setStyleSheet(f"""
            color: {accent_color};
            font-family: 'Courier New', monospace;
            font-size: 24px;
            font-weight: 700;
            letter-spacing: 1px;
        """)

        lbl_label = QLabel(label)
        lbl_label.setStyleSheet("""
            color: #555566;
            font-size: 9px;
            font-weight: 600;
            letter-spacing: 2.5px;
            font-family: 'Segoe UI', sans-serif;
        """)

        layout.addWidget(val_label)
        layout.addWidget(lbl_label)


class RegressionResultDialog(QDialog):

    def __init__(self, result_data, parent=None):
        super().__init__(parent)

        self.result = result_data or {}

        self.setWindowTitle("Regression Results")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )
        self.resize(540, 420)
        self.setMinimumSize(540, 420)

        self._setup_ui()

    # ── UI Construction ────────────────────────
    def _setup_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0d0d12;
                border: 1px solid #252535;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Top gradient accent bar ───────────
        accent_bar = QFrame()
        accent_bar.setFixedHeight(3)
        accent_bar.setStyleSheet("""
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0   #0d0d12,
                stop:0.2 #4cc2ff,
                stop:0.5 #7f9fff,
                stop:0.8 #4cc2ff,
                stop:1   #0d0d12
            );
        """)
        root.addWidget(accent_bar)

        # ── Badge bar ─────────────────────────
        badge_bar = QWidget()
        badge_bar.setStyleSheet("background: transparent;")
        badge_bar.setFixedHeight(36)
        bb_layout = QHBoxLayout(badge_bar)
        bb_layout.setContentsMargins(28, 0, 16, 0)
        bb_layout.setSpacing(0)

        badge = QLabel("◈  REGRESSION SUITE")
        badge.setStyleSheet("""
            color: #4cc2ff;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 4px;
            font-family: 'Segoe UI', sans-serif;
        """)
        bb_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        bb_layout.addStretch()
        root.addWidget(badge_bar)

        # ── Main heading ──────────────────────
        heading_widget = QWidget()
        heading_widget.setStyleSheet("background: transparent;")
        heading_layout = QVBoxLayout(heading_widget)
        heading_layout.setContentsMargins(28, 0, 28, 14)
        heading_layout.setSpacing(0)

        title = QLabel("Run Complete")
        title.setStyleSheet("""
            color: #e8e8f0;
            font-size: 24px;
            font-weight: 300;
            letter-spacing: 0.5px;
            font-family: 'Segoe UI Light', 'Segoe UI', sans-serif;
        """)
        heading_layout.addWidget(title)
        root.addWidget(heading_widget)

        # ── Thin separator ────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #16161e;")
        root.addWidget(sep)
        root.addSpacing(18)

        # ── Stat cards row ────────────────────
        total  = self.result.get("total",  0)
        passed = self.result.get("passed", 0)
        failed = self.result.get("failed", 0)

        card_style = """
            QFrame#statCard {
                background-color: #111118;
                border: 1px solid #1a1a28;
                border-radius: 8px;
            }
        """

        cards_widget = QWidget()
        cards_widget.setStyleSheet("background: transparent;")
        cards_layout = QHBoxLayout(cards_widget)
        cards_layout.setContentsMargins(24, 0, 24, 0)
        cards_layout.setSpacing(10)

        for lbl, val, color in [
            ("TOTAL TESTS", str(total),  "#7f9fff"),
            ("PASSED",      str(passed), "#3de89a"),
            ("FAILED",      str(failed), "#ff5f72" if int(failed) > 0 else "#333344"),
        ]:
            card = StatCard(lbl, val, color)
            card.setStyleSheet(card_style)
            cards_layout.addWidget(card)

        root.addWidget(cards_widget)
        root.addSpacing(16)

        # ── HTML Report row ───────────────────
        report_path = self.result.get("report")
        if report_path:
            report_widget = QWidget()
            report_widget.setStyleSheet("background: transparent;")
            report_row = QHBoxLayout(report_widget)
            report_row.setContentsMargins(24, 0, 24, 0)
            report_row.setSpacing(12)

            report_lbl = QLabel("HTML REPORT")
            report_lbl.setFixedWidth(92)
            report_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            report_lbl.setStyleSheet("""
                color: #333355;
                font-size: 9px;
                font-weight: 700;
                letter-spacing: 2px;
                font-family: 'Segoe UI', sans-serif;
            """)

            report_val_box = QFrame()
            report_val_box.setObjectName("reportBox")
            report_val_box.setFixedHeight(30)
            report_val_box.setStyleSheet("""
                QFrame#reportBox {
                    background-color: #0a0a14;
                    border: 1px solid #1a1a2e;
                    border-radius: 5px;
                }
            """)
            val_layout = QHBoxLayout(report_val_box)
            val_layout.setContentsMargins(10, 0, 10, 0)

            report_filename = QLabel(os.path.basename(report_path))
            report_filename.setStyleSheet("""
                color: #4c6aaa;
                font-size: 11px;
                font-family: 'Courier New', monospace;
                letter-spacing: 0.3px;
            """)
            report_filename.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            report_filename.setToolTip(report_path)
            report_filename.setWordWrap(False)
            val_layout.addWidget(report_filename)

            report_row.addWidget(report_lbl)
            report_row.addWidget(report_val_box, 1)
            root.addWidget(report_widget)
            root.addSpacing(6)

        # ── Divider ───────────────────────────
        root.addSpacing(10)
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: #111120;")
        root.addWidget(div)
        root.addSpacing(18)

        # ── Action buttons ────────────────────
        btn_widget = QWidget()
        btn_widget.setStyleSheet("background: transparent;")
        btn_row = QHBoxLayout(btn_widget)
        btn_row.setContentsMargins(24, 0, 24, 0)
        btn_row.setSpacing(10)
        btn_row.addStretch()

        open_btn = QPushButton("⊞   Open Reports Folder")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(self.open_report_folder)
        open_btn.setStyleSheet("""
            QPushButton {
                background-color: #111118;
                border: 1px solid #1e1e30;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 11px;
                color: #8888aa;
                letter-spacing: 0.5px;
                font-family: 'Segoe UI', sans-serif;
                min-width: 170px;
            }
            QPushButton:hover {
                background-color: #141422;
                border-color: #4cc2ff;
                color: #4cc2ff;
            }
            QPushButton:pressed { background-color: #0e0e1c; }
        """)

        close_btn = QPushButton("Close")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        close_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a3a5c, stop:1 #1a2a4c
                );
                border: 1px solid #2a4a7c;
                border-radius: 6px;
                padding: 8px 28px;
                font-size: 11px;
                color: #4cc2ff;
                letter-spacing: 1px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                min-width: 90px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1e4a74, stop:1 #1e3a64
                );
                border-color: #4cc2ff;
            }
            QPushButton:pressed { background-color: #0e1e30; }
        """)

        btn_row.addWidget(open_btn)
        btn_row.addWidget(close_btn)
        btn_row.addStretch()
        root.addWidget(btn_widget)
        root.addSpacing(24)

    # ── Open Reports Folder ───────────────────
    def open_report_folder(self):
        folder = os.path.abspath("reports")
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))