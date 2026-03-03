import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QWidget, QScrollArea
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QIcon, QColor, QPixmap, QDesktopServices


class RegressionResultDialog(QDialog):

    def __init__(self, result_data, parent=None):
        super().__init__(parent)

        self.result = result_data or {}

        self.setWindowTitle("Regression Results")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setMinimumWidth(560)

        self._setup_ui()

    # ─────────────────────────────────────────────────────────
    def _setup_ui(self):
        total   = self.result.get("total",  0)
        passed  = self.result.get("passed", 0)
        failed  = self.result.get("failed", 0)
        failed_tests = self.result.get("failed_tests", [])
        report_path  = self.result.get("report", "")

        # ── Window base ───────────────────────────────────────
        self.setStyleSheet("""
            QDialog {
                background-color: #0a0c10;
                color: #cbd5e1;
                font-family: 'Segoe UI', sans-serif;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 20)
        root.setSpacing(0)

        # ── Card ──────────────────────────────────────────────
        card = QFrame()
        card.setObjectName("mainCard")
        card.setStyleSheet("""
            QFrame#mainCard {
                background-color: #1e293b;
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 16px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # ── Card header ───────────────────────────────────────
        card_layout.addWidget(self._build_header())

        # ── Card body ─────────────────────────────────────────
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(24, 20, 24, 20)
        bl.setSpacing(0)

        # Section tag
        tag = QLabel("RESULTS SUMMARY")
        tag.setStyleSheet("""
            color:#1d4ed8; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        bl.addWidget(tag)
        bl.addSpacing(10)

        # Stat cards
        bl.addWidget(self._build_stat_row(total, passed, failed))
        bl.addSpacing(20)

        # ── Failed tests list (only when there are failures) ──
        if failed > 0 and failed_tests:
            bl.addWidget(self._build_failed_section(failed_tests))
            bl.addSpacing(20)

        # ── HTML report row ───────────────────────────────────
        if report_path:
            bl.addWidget(self._build_report_row(report_path))
            bl.addSpacing(20)

        # ── Action buttons ────────────────────────────────────
        bl.addWidget(self._build_buttons(report_path))

        card_layout.addWidget(body)
        card_layout.addWidget(self._build_footer(passed, failed))

        root.addWidget(card)

    # ── Header — mirrors main window header ───────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("rHeader")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#rHeader {
                background-color: rgba(30,41,59,0.4);
                border-bottom: 1px solid rgba(51,65,85,0.5);
                border-top-left-radius: 16px;
                border-top-right-radius: 16px;
            }
        """)
        h = QHBoxLayout(header)
        h.setContentsMargins(20, 0, 20, 0)
        h.setSpacing(12)

        # Blue bug-icon badge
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
        t1 = QLabel("Regression Complete")
        t1.setStyleSheet("color:#f1f5f9; font-size:15px; font-weight:700; background:transparent;")
        t2 = QLabel("REGRESSION SUITE RESULTS")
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

    # ── Three stat cards ──────────────────────────────────────
    def _build_stat_row(self, total, passed, failed):
        row_w = QWidget()
        row_w.setStyleSheet("background:transparent;")
        hl = QHBoxLayout(row_w)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(10)

        failed_color = "#f43f5e" if int(failed) > 0 else "#334155"

        for label, value, accent in [
            ("TOTAL TESTS", str(total),  "#1d4ed8"),
            ("PASSED",      str(passed), "#10b981"),
            ("FAILED",      str(failed), failed_color),
        ]:
            card = QFrame()
            card.setObjectName("statCard")
            card.setFixedHeight(72)
            card.setStyleSheet("""
                QFrame#statCard {
                    background-color: rgba(15,23,42,0.6);
                    border: 1px solid rgba(51,65,85,0.5);
                    border-radius: 10px;
                }
            """)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 12, 16, 12)
            cl.setSpacing(4)

            val_lbl = QLabel(value)
            val_lbl.setStyleSheet(f"""
                color:{accent}; font-size:26px; font-weight:700;
                font-family:'Segoe UI', sans-serif; background:transparent;
            """)
            lbl_lbl = QLabel(label)
            lbl_lbl.setStyleSheet("""
                color:#475569; font-size:9px; font-weight:700;
                letter-spacing:2px; background:transparent;
            """)
            cl.addWidget(val_lbl)
            cl.addWidget(lbl_lbl)
            hl.addWidget(card)

        return row_w

    # ── Failed tests section (shown only when failures exist) ─
    def _build_failed_section(self, failed_tests: list):
        section = QWidget()
        section.setStyleSheet("background:transparent;")
        sl = QVBoxLayout(section)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(8)

        lbl_row = QHBoxLayout()
        header_lbl = QLabel("FAILED TESTS")
        header_lbl.setStyleSheet("""
            color:#f43f5e; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        count_badge = QLabel(str(len(failed_tests)))
        count_badge.setStyleSheet("""
            color:#f43f5e; background:rgba(244,63,94,0.12);
            border:1px solid rgba(244,63,94,0.25); border-radius:8px;
            padding:1px 8px; font-size:10px; font-weight:700;
        """)
        lbl_row.addWidget(header_lbl)
        lbl_row.addWidget(count_badge)
        lbl_row.addStretch()
        sl.addLayout(lbl_row)

        # Scrollable list of failed test names
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setFixedHeight(min(44 + len(failed_tests) * 36, 180))
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: transparent; width: 5px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #334155; border-radius: 2px; min-height: 16px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

        inner = QWidget()
        inner.setStyleSheet("background:transparent;")
        inner_l = QVBoxLayout(inner)
        inner_l.setContentsMargins(0, 0, 0, 0)
        inner_l.setSpacing(4)

        for test_name in failed_tests:
            # Strip leading path noise; show just the meaningful test id
            display = test_name.strip()
            if "::" in display:
                display = display.split("::")[-1].replace(" FAILED", "").strip()

            row = QFrame()
            row.setObjectName("failRow")
            row.setFixedHeight(32)
            row.setStyleSheet("""
                QFrame#failRow {
                    background-color: rgba(244,63,94,0.08);
                    border: 1px solid rgba(244,63,94,0.2);
                    border-radius: 6px;
                }
            """)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 0, 12, 0)

            dot = QLabel("✕")
            dot.setStyleSheet("color:#f43f5e; font-size:10px; background:transparent;")
            dot.setFixedWidth(16)

            name_lbl = QLabel(display)
            name_lbl.setStyleSheet("""
                color:#fca5a5; font-size:12px;
                font-family:'Segoe UI', sans-serif; background:transparent;
            """)
            name_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

            rl.addWidget(dot)
            rl.addWidget(name_lbl)
            rl.addStretch()
            inner_l.addWidget(row)

        inner_l.addStretch()
        scroll.setWidget(inner)
        sl.addWidget(scroll)

        return section

    # ── Report path row ───────────────────────────────────────
    def _build_report_row(self, report_path: str):
        row_w = QFrame()
        row_w.setObjectName("reportRow")
        row_w.setFixedHeight(44)
        row_w.setStyleSheet("""
            QFrame#reportRow {
                background-color: rgba(15,23,42,0.6);
                border: 1px solid rgba(51,65,85,0.4);
                border-radius: 8px;
            }
        """)
        rl = QHBoxLayout(row_w)
        rl.setContentsMargins(14, 0, 14, 0)
        rl.setSpacing(10)

        icon_lbl = QLabel("📄")
        icon_lbl.setStyleSheet("font-size:13px; background:transparent;")

        tag = QLabel("HTML REPORT")
        tag.setFixedWidth(88)
        tag.setStyleSheet("""
            color:#475569; font-size:9px; font-weight:700;
            letter-spacing:1.5px; background:transparent;
        """)

        file_lbl = QLabel(os.path.basename(report_path))
        file_lbl.setStyleSheet("""
            color:#93c5fd; font-size:12px;
            font-family:'Courier New', monospace; background:transparent;
        """)
        file_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        file_lbl.setToolTip(report_path)

        rl.addWidget(icon_lbl)
        rl.addWidget(tag)
        rl.addWidget(file_lbl)
        rl.addStretch()

        return row_w

    # ── Action buttons ────────────────────────────────────────
    def _build_buttons(self, report_path: str):
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        hl = QHBoxLayout(w)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(10)

        open_btn = QPushButton("⊞   Open Reports Folder")
        open_btn.setFixedHeight(40)
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(self._open_report_folder)
        open_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 8px;
                padding: 0 20px;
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
        """)

        close_btn = QPushButton("Done")
        close_btn.setFixedHeight(40)
        close_btn.setMinimumWidth(100)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                border: none;
                border-radius: 8px;
                padding: 0 24px;
                font-size: 13px;
                font-weight: 700;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton:hover   { background-color: rgba(29,78,216,0.85); }
            QPushButton:pressed { background-color: rgba(29,78,216,0.7);  }
        """)

        hl.addWidget(open_btn)
        hl.addStretch()
        hl.addWidget(close_btn)

        return w

    # ── Footer — mirrors main window footer ───────────────────
    def _build_footer(self, passed: int, failed: int):
        footer = QFrame()
        footer.setObjectName("rFooter")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#rFooter {
                background-color: rgba(30,41,59,0.4);
                border-top: 1px solid rgba(51,65,85,0.5);
                border-bottom-left-radius: 16px;
                border-bottom-right-radius: 16px;
            }
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 0, 20, 0)
        fl.setSpacing(6)

        status_color = "#10b981" if failed == 0 else "#f43f5e"
        status_text  = "All Tests Passed" if failed == 0 else f"{failed} Test(s) Failed"

        dot = QFrame(); dot.setFixedSize(7, 7)
        dot.setStyleSheet(f"background:{status_color}; border-radius:3px;")
        fl.addWidget(dot)

        status_lbl = QLabel(status_text)
        status_lbl.setStyleSheet("color:#475569; font-size:11px; background:transparent;")
        fl.addWidget(status_lbl)
        fl.addStretch()

        ver = QLabel("V2.4.1")
        ver.setStyleSheet("color:#334155; font-size:10px; letter-spacing:1px; background:transparent;")
        fl.addWidget(ver)

        return footer

    # ── Open reports folder ───────────────────────────────────
    def _open_report_folder(self):
        folder = os.path.abspath("reports")
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
