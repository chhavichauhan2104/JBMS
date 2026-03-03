import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame, QWidget
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QIcon, QDesktopServices, QPixmap


class ManualReviewDialog(QDialog):

    def __init__(self, issue_key, status, report_path, screenshot_path=None, parent=None):
        super().__init__(parent)

        self.issue_key       = issue_key
        self.report_path     = report_path
        self.screenshot_path = screenshot_path

        self.setWindowTitle("Manual Review")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setFixedWidth(480)

        self.setStyleSheet("""
            QDialog {
                background-color: #0a0c10;
                color: #cbd5e1;
                font-family: 'Segoe UI', sans-serif;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(0)

        # ── Card ──────────────────────────────────────────────
        card = QFrame()
        card.setObjectName("manualCard")
        card.setStyleSheet("""
            QFrame#manualCard {
                background-color: #1e293b;
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 16px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        card_layout.addWidget(self._build_header())

        # Body
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(24, 20, 24, 20)
        bl.setSpacing(0)

        # Section tag
        tag = QLabel("REVIEW SUMMARY")
        tag.setStyleSheet("""
            color:#1d4ed8; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        bl.addWidget(tag)
        bl.addSpacing(12)

        # Result pill
        if status == 0:
            result_text  = "✓  TEST PASSED"
            result_color = "#10b981"
            badge_bg     = "rgba(16,185,129,0.1)"
            badge_border = "rgba(16,185,129,0.3)"
            instruction  = "Verification completed. Transition issue to DONE and add a comment."
        else:
            result_text  = "✗  TEST FAILED"
            result_color = "#f43f5e"
            badge_bg     = "rgba(244,63,94,0.1)"
            badge_border = "rgba(244,63,94,0.3)"
            instruction  = "Verification failed. Review manually and add a verification comment."

        pill_row = QHBoxLayout()
        pill_row.addStretch()
        result_pill = QLabel(result_text)
        result_pill.setFixedHeight(34)
        result_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_pill.setStyleSheet(f"""
            color: {result_color};
            font-weight: 700; font-size: 13px;
            font-family: 'Segoe UI', sans-serif;
            letter-spacing: 2px;
            background-color: {badge_bg};
            border: 1px solid {badge_border};
            border-radius: 10px;
            padding: 0 20px;
        """)
        pill_row.addWidget(result_pill)
        pill_row.addStretch()
        bl.addLayout(pill_row)
        bl.addSpacing(10)

        instr_label = QLabel(instruction)
        instr_label.setWordWrap(True)
        instr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        instr_label.setStyleSheet("""
            color: #64748b; font-size: 11px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        bl.addWidget(instr_label)
        bl.addSpacing(16)

        # Divider
        div1 = QFrame()
        div1.setFixedHeight(1)
        div1.setStyleSheet("background: rgba(51,65,85,0.4); border: none;")
        bl.addWidget(div1)
        bl.addSpacing(14)

        # Details section tag
        meta_tag = QLabel("DETAILS")
        meta_tag.setStyleSheet("""
            color:#475569; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        bl.addWidget(meta_tag)
        bl.addSpacing(8)

        # Info card
        info_card = QFrame()
        info_card.setObjectName("manualInfoCard")
        info_card.setStyleSheet("""
            QFrame#manualInfoCard {
                background-color: rgba(15,23,42,0.6);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 10px;
            }
        """)
        icl = QVBoxLayout(info_card)
        icl.setContentsMargins(16, 12, 16, 12)
        icl.setSpacing(8)

        icl.addLayout(self._value_row("BUG ID", issue_key))
        if report_path:
            icl.addLayout(self._value_row("REPORT", os.path.basename(report_path)))
        if status != 0 and screenshot_path:
            icl.addLayout(self._value_row("SCREENSHOT", os.path.basename(screenshot_path)))

        bl.addWidget(info_card)
        bl.addSpacing(16)

        # Divider
        div2 = QFrame()
        div2.setFixedHeight(1)
        div2.setStyleSheet("background: rgba(51,65,85,0.4); border: none;")
        bl.addWidget(div2)
        bl.addSpacing(14)

        # Buttons
        ghost_css = """
            QPushButton {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 8px;
                padding: 0 16px;
                font-size: 12px;
                color: #94a3b8;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton:hover {
                background-color: #1e293b;
                border-color: rgba(29,78,216,0.5);
                color: #e2e8f0;
            }
            QPushButton:pressed { background-color: #172033; }
        """

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        report_btn = QPushButton("⊞   Open Reports Folder")
        report_btn.setFixedHeight(38)
        report_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        report_btn.setStyleSheet(ghost_css)
        report_btn.clicked.connect(self.open_reports_folder)
        btn_row.addWidget(report_btn)

        if status != 0 and screenshot_path:
            ss_btn = QPushButton("⊞   Open Screenshots")
            ss_btn.setFixedHeight(38)
            ss_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            ss_btn.setStyleSheet(ghost_css)
            ss_btn.clicked.connect(self.open_screenshots_folder)
            btn_row.addWidget(ss_btn)

        btn_row.addStretch()

        done_btn = QPushButton("Done")
        done_btn.setFixedHeight(38)
        done_btn.setMinimumWidth(90)
        done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        done_btn.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                border: none;
                border-radius: 8px;
                padding: 0 20px;
                font-size: 13px;
                font-weight: 700;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton:hover   { background-color: rgba(29,78,216,0.85); }
            QPushButton:pressed { background-color: rgba(29,78,216,0.7);  }
        """)
        done_btn.clicked.connect(self.accept)
        btn_row.addWidget(done_btn)

        bl.addLayout(btn_row)

        card_layout.addWidget(body)
        card_layout.addWidget(self._build_footer(status))

        root.addWidget(card)

    # ── Header ────────────────────────────────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("manualHeader")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#manualHeader {
                background-color: rgba(30,41,59,0.4);
                border-bottom: 1px solid rgba(51,65,85,0.5);
                border-top-left-radius: 16px;
                border-top-right-radius: 16px;
            }
        """)
        h = QHBoxLayout(header)
        h.setContentsMargins(20, 0, 20, 0)
        h.setSpacing(12)

        badge = QFrame()
        badge.setFixedSize(36, 36)
        badge.setStyleSheet("background-color:#1d4ed8; border-radius:8px;")
        bl = QVBoxLayout(badge)
        bl.setContentsMargins(0, 0, 0, 0)
        px = QPixmap("assets/bug_image.png")
        if not px.isNull():
            px = px.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
            lbl = QLabel(); lbl.setPixmap(px)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("background:transparent;")
            bl.addWidget(lbl)
        h.addWidget(badge)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t1 = QLabel("Manual Review")
        t1.setStyleSheet("color:#f1f5f9; font-size:15px; font-weight:700; background:transparent;")
        t2 = QLabel("SCRIPT EXECUTION RESULT")
        t2.setStyleSheet("color:#475569; font-size:9px; font-weight:700; letter-spacing:2px; background:transparent;")
        title_col.addWidget(t1)
        title_col.addWidget(t2)
        h.addLayout(title_col)
        h.addStretch()

        for color in ["#334155", "#334155", "#f43f5e"]:
            dot = QFrame(); dot.setFixedSize(12, 12)
            dot.setStyleSheet(f"background:{color}; border-radius:6px;")
            h.addWidget(dot)

        return header

    # ── Footer ────────────────────────────────────────────────
    def _build_footer(self, status: int):
        footer = QFrame()
        footer.setObjectName("manualFooter")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#manualFooter {
                background-color: rgba(30,41,59,0.4);
                border-top: 1px solid rgba(51,65,85,0.5);
                border-bottom-left-radius: 16px;
                border-bottom-right-radius: 16px;
            }
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 0, 20, 0)
        fl.setSpacing(6)

        status_color = "#10b981" if status == 0 else "#f43f5e"
        status_text  = "Test Passed" if status == 0 else "Test Failed"

        dot = QFrame(); dot.setFixedSize(7, 7)
        dot.setStyleSheet(f"background:{status_color}; border-radius:3px;")
        fl.addWidget(dot)

        svc = QLabel(status_text)
        svc.setStyleSheet("color:#475569; font-size:11px; background:transparent;")
        fl.addWidget(svc)
        fl.addStretch()

        ver = QLabel("V2.4.1")
        ver.setStyleSheet("color:#334155; font-size:10px; letter-spacing:1px; background:transparent;")
        fl.addWidget(ver)

        return footer

    # ── Value row ─────────────────────────────────────────────
    def _value_row(self, label_text, value_text):
        row = QHBoxLayout()
        row.setSpacing(10)

        lbl = QLabel(label_text)
        lbl.setFixedWidth(90)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setStyleSheet("""
            color: #475569; font-size: 9px; font-weight: 700;
            letter-spacing: 2px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        row.addWidget(lbl)

        val = QLabel(value_text)
        val.setStyleSheet("""
            color: #93c5fd; font-size: 12px;
            font-family: 'Courier New', 'Consolas', monospace;
            background: transparent;
        """)
        val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        val.setToolTip(value_text)
        row.addWidget(val, 1)

        return row

    def open_reports_folder(self):
        folder = os.path.abspath("reports")
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def open_screenshots_folder(self):
        folder = os.path.abspath(os.path.join("reports", "screenshots"))
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
