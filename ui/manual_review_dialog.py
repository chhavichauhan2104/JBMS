import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame, QWidget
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
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )
        self.setFixedWidth(440)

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

        badge = QLabel("◈  MANUAL REVIEW")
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

        # ── Separator ─────────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("QFrame { background-color: #16161e; border: none; }")
        root.addWidget(sep)

        # ── Body ──────────────────────────────
        body = QFrame()
        body.setStyleSheet("QFrame { background-color: #0d0d12; border: none; }")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(26, 18, 26, 20)
        body_layout.setSpacing(0)

        # Result pill
        if status == 0:
            result_text  = "✓  TEST PASSED"
            result_color = "#3de89a"
            badge_bg     = "rgba(61,232,154,0.08)"
            badge_border = "rgba(61,232,154,0.25)"
            instruction  = "Verification completed. Transition issue to DONE and add a comment."
        else:
            result_text  = "✗  TEST FAILED"
            result_color = "#ff5f72"
            badge_bg     = "rgba(255,95,114,0.08)"
            badge_border = "rgba(255,95,114,0.25)"
            instruction  = "Verification failed. Review manually and add a verification comment."

        pill_row = QHBoxLayout()
        pill_row.addStretch()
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
        pill_row.addWidget(result_pill)
        pill_row.addStretch()
        body_layout.addLayout(pill_row)

        body_layout.addSpacing(10)

        instr_label = QLabel(instruction)
        instr_label.setWordWrap(True)
        instr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        instr_label.setStyleSheet("""
            QLabel {
                color: #252540;
                font-size: 10px;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        body_layout.addWidget(instr_label)

        body_layout.addSpacing(16)

        div1 = QFrame()
        div1.setFixedHeight(1)
        div1.setStyleSheet("QFrame { background-color: #111120; border: none; }")
        body_layout.addWidget(div1)

        body_layout.addSpacing(14)

        # ── Metadata rows ─────────────────────
        body_layout.addLayout(self._value_row("BUG ID", issue_key))

        if report_path:
            body_layout.addSpacing(8)
            body_layout.addLayout(self._value_row("REPORT", os.path.basename(report_path)))

        if status != 0 and screenshot_path:
            body_layout.addSpacing(8)
            body_layout.addLayout(self._value_row("SCREENSHOT", os.path.basename(screenshot_path)))

        body_layout.addSpacing(16)

        div2 = QFrame()
        div2.setFixedHeight(1)
        div2.setStyleSheet("QFrame { background-color: #111120; border: none; }")
        body_layout.addWidget(div2)

        body_layout.addSpacing(16)

        # ── Buttons ───────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        report_btn = QPushButton("⊞   Open Reports Folder")
        report_btn.setFixedHeight(34)
        report_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        report_btn.setStyleSheet(self._ghost_btn_css())
        report_btn.clicked.connect(self.open_reports_folder)
        btn_row.addWidget(report_btn)

        if status != 0 and screenshot_path:
            ss_btn = QPushButton("⊞   Open Screenshots")
            ss_btn.setFixedHeight(34)
            ss_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            ss_btn.setStyleSheet(self._ghost_btn_css())
            ss_btn.clicked.connect(self.open_screenshots_folder)
            btn_row.addWidget(ss_btn)

        btn_row.addStretch()
        body_layout.addLayout(btn_row)

        root.addWidget(body)

    # ── Value row ─────────────────────────────
    def _value_row(self, label_text, value_text):
        row = QHBoxLayout()
        row.setSpacing(10)

        lbl = QLabel(label_text)
        lbl.setFixedWidth(80)
        lbl.setFixedHeight(28)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setStyleSheet("""
            QLabel {
                color: #2a2a45;
                font-size: 9px;
                font-weight: 700;
                letter-spacing: 2px;
                font-family: 'Segoe UI', sans-serif;
                background: transparent;
            }
        """)
        row.addWidget(lbl)

        box = QFrame()
        box.setFixedHeight(28)
        box.setStyleSheet("""
            QFrame {
                background-color: #0a0a14;
                border: 1px solid #1a1a2e;
                border-radius: 5px;
            }
        """)
        box_l = QHBoxLayout(box)
        box_l.setContentsMargins(10, 0, 10, 0)
        box_l.setSpacing(0)

        val = QLabel(value_text)
        val.setStyleSheet("""
            QLabel {
                color: #4c6aaa;
                font-size: 11px;
                border: none;
                background: transparent;
                font-family: 'Courier New', 'Consolas', monospace;
                letter-spacing: 0.3px;
            }
        """)
        val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        val.setToolTip(value_text)
        box_l.addWidget(val)

        row.addWidget(box, stretch=1)
        return row

    def _ghost_btn_css(self):
        return """
            QPushButton {
                background-color: #111118;
                border: 1px solid #1e1e30;
                border-radius: 6px;
                padding: 0px 16px;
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
        """

    def open_reports_folder(self):
        folder = os.path.abspath("reports")
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def open_screenshots_folder(self):
        folder = os.path.abspath(os.path.join("reports", "screenshots"))
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))