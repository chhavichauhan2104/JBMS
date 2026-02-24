import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QIcon, QDesktopServices


class ManualReviewDialog(QDialog):

    def __init__(self, issue_key, status, report_path, screenshot_path=None, parent=None):
        super().__init__(parent)

        self.issue_key = issue_key
        self.report_path = report_path
        self.screenshot_path = screenshot_path

        self.setWindowTitle("Manual Review")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedWidth(400)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setStyleSheet("QDialog { background-color: #0e0e10; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(0)

        # ── Status ─────────────────────────────────────────────────────────
        if status == 0:
            result_text  = "TEST PASSED"
            result_color = "#3ecf74"
            instruction  = "Verification completed. Transition issue to DONE and add a comment."
        else:
            result_text  = "TEST FAILED"
            result_color = "#f05c5c"
            instruction  = "Verification failed. Review manually and add a verification comment."

        result_label = QLabel(result_text)
        result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_label.setStyleSheet(
            f"color: {result_color}; font-size: 17px; font-weight: 700; "
            f"font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(result_label)

        layout.addSpacing(4)

        instr_label = QLabel(instruction)
        instr_label.setWordWrap(True)
        instr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        instr_label.setStyleSheet(
            "color: #44444e; font-size: 11px; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(instr_label)

        layout.addSpacing(14)
        layout.addWidget(self._divider())
        layout.addSpacing(12)

        # ── Metadata rows ──────────────────────────────────────────────────
        layout.addLayout(self._value_row("BUG ID", issue_key))

        if report_path:
            layout.addSpacing(6)
            layout.addLayout(self._value_row("REPORT", os.path.basename(report_path)))

        if status != 0 and screenshot_path:
            layout.addSpacing(6)
            layout.addLayout(self._value_row("SCREENSHOT", os.path.basename(screenshot_path)))

        layout.addSpacing(14)
        layout.addWidget(self._divider())
        layout.addSpacing(14)

        # ── Buttons ────────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        report_btn = QPushButton("Open Reports Folder")
        report_btn.setFixedHeight(32)
        report_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        report_btn.setStyleSheet(self._btn_css())
        report_btn.clicked.connect(self.open_reports_folder)
        btn_row.addWidget(report_btn)

        if status != 0 and screenshot_path:
            ss_btn = QPushButton("Open Screenshots Folder")
            ss_btn.setFixedHeight(32)
            ss_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            ss_btn.setStyleSheet(self._btn_css())
            ss_btn.clicked.connect(self.open_screenshots_folder)
            btn_row.addWidget(ss_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

    # ── Value row ──────────────────────────────────────────────────────────
    def _value_row(self, label_text, value_text):
        row = QHBoxLayout()
        row.setSpacing(8)
        row.setContentsMargins(0, 0, 0, 0)

        lbl = QLabel(label_text)
        lbl.setFixedWidth(76)
        lbl.setFixedHeight(26)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setStyleSheet(
            "color: #44444e; font-size: 10px; letter-spacing: 1.1px; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        row.addWidget(lbl)

        box = QFrame()
        box.setFixedHeight(26)
        box.setStyleSheet(
            "QFrame { background-color: #141416; border: 1px solid #222226; border-radius: 5px; }"
        )
        box_l = QHBoxLayout(box)
        box_l.setContentsMargins(10, 0, 10, 0)
        box_l.setSpacing(0)

        val = QLabel(value_text)
        val.setStyleSheet(
            "color: #5a9cf8; font-size: 12px; border: none; background: transparent; "
            "font-family: 'Consolas', 'Courier New', monospace;"
        )
        val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box_l.addWidget(val)

        row.addWidget(box, stretch=1)
        return row

    def _divider(self):
        f = QFrame()
        f.setFixedHeight(1)
        f.setStyleSheet("QFrame { background-color: #1e1e24; border: none; }")
        return f

    def _btn_css(self):
        return """
            QPushButton {
                background-color: #17171a;
                border: 1px solid #2e2e34;
                border-radius: 7px;
                padding: 0px 14px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                color: #b0b0bc;
            }
            QPushButton:hover {
                background-color: #1e1e24;
                border: 1px solid #3a8ef6;
                color: #e0e0e8;
            }
        """

    def open_reports_folder(self):
        folder = os.path.abspath("reports")
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def open_screenshots_folder(self):
        folder = os.path.abspath(os.path.join("reports", "screenshots"))
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))