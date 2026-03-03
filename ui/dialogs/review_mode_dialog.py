from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap


class ReviewModeDialog(QDialog):

    def __init__(self, issue_key, status, parent=None):
        super().__init__(parent)

        self.review_choice = None
        self.issue_key = issue_key
        self.status = status

        self.setWindowTitle("Review Mode")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setFixedWidth(420)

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
        card.setObjectName("reviewCard")
        card.setStyleSheet("""
            QFrame#reviewCard {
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
        tag = QLabel("EXECUTION RESULT")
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
        else:
            result_text  = "✗  TEST FAILED"
            result_color = "#f43f5e"
            badge_bg     = "rgba(244,63,94,0.1)"
            badge_border = "rgba(244,63,94,0.3)"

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

        # Issue key
        issue_label = QLabel(f"Issue:  {issue_key}")
        issue_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        issue_label.setStyleSheet("""
            color: #93c5fd; font-size: 12px;
            font-family: 'Courier New', monospace;
            letter-spacing: 0.5px; background: transparent;
        """)
        bl.addWidget(issue_label)
        bl.addSpacing(6)

        # Subtitle
        info = QLabel("Choose how you'd like to review this result.")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setStyleSheet("""
            color: #64748b; font-size: 11px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        bl.addWidget(info)
        bl.addSpacing(16)

        # Divider
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background: rgba(51,65,85,0.4); border: none;")
        bl.addWidget(div)
        bl.addSpacing(14)

        # Main buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        manual_btn = QPushButton("Manual Review")
        manual_btn.setFixedHeight(40)
        manual_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        manual_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 8px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                color: #94a3b8;
            }
            QPushButton:hover {
                background-color: #1e293b;
                border-color: rgba(29,78,216,0.5);
                color: #e2e8f0;
            }
            QPushButton:pressed { background-color: #172033; }
        """)
        manual_btn.clicked.connect(self.select_manual)

        auto_btn = QPushButton("Automated Review")
        auto_btn.setFixedHeight(40)
        auto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        auto_btn.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                border: none;
                border-radius: 8px;
                font-size: 12px;
                font-weight: 700;
                font-family: 'Segoe UI', sans-serif;
                color: #f8fafc;
            }
            QPushButton:hover   { background-color: rgba(29,78,216,0.85); }
            QPushButton:pressed { background-color: rgba(29,78,216,0.7);  }
        """)
        auto_btn.clicked.connect(self.select_auto)

        btn_row.addWidget(manual_btn)
        btn_row.addWidget(auto_btn)
        bl.addLayout(btn_row)
        bl.addSpacing(10)

        # Cancel
        cancel_row = QHBoxLayout()
        cancel_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(24)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                font-size: 11px;
                font-family: 'Segoe UI', sans-serif;
                color: #334155;
                padding: 0 8px;
            }
            QPushButton:hover { color: #64748b; }
        """)
        cancel_btn.clicked.connect(self.reject)
        cancel_row.addWidget(cancel_btn)
        cancel_row.addStretch()
        bl.addLayout(cancel_row)
        bl.addSpacing(4)

        card_layout.addWidget(body)
        card_layout.addWidget(self._build_footer())

        root.addWidget(card)

    # ── Header ────────────────────────────────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("reviewHeader")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#reviewHeader {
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
        t1 = QLabel("Execution Result")
        t1.setStyleSheet("color:#f1f5f9; font-size:15px; font-weight:700; background:transparent;")
        t2 = QLabel("TEST EXECUTION RESULT")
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
    def _build_footer(self):
        footer = QFrame()
        footer.setObjectName("reviewFooter")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#reviewFooter {
                background-color: rgba(30,41,59,0.4);
                border-top: 1px solid rgba(51,65,85,0.5);
                border-bottom-left-radius: 16px;
                border-bottom-right-radius: 16px;
            }
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 0, 20, 0)
        fl.setSpacing(6)

        dot = QFrame(); dot.setFixedSize(7, 7)
        dot.setStyleSheet("background:#10b981; border-radius:3px;")
        fl.addWidget(dot)

        svc = QLabel("Runner Service Online")
        svc.setStyleSheet("color:#475569; font-size:11px; background:transparent;")
        fl.addWidget(svc)
        fl.addStretch()

        ver = QLabel("V2.4.1")
        ver.setStyleSheet("color:#334155; font-size:10px; letter-spacing:1px; background:transparent;")
        fl.addWidget(ver)

        return footer

    # ── Slots ─────────────────────────────────────────────────
    def select_manual(self):
        self.review_choice = "manual"
        self.accept()

    def select_auto(self):
        self.review_choice = "auto"
        self.accept()
