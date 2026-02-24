import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QFrame
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QIcon, QDesktopServices


class RegressionResultDialog(QDialog):

    def __init__(self, result_data, parent=None):
        super().__init__(parent)

        self.result = result_data or {}

        self.setWindowTitle("Regression Completed")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.resize(460, 260)
        self.setMinimumSize(440, 240)

        self.setStyleSheet("""
        QDialog {
            background-color: #111111;
        }

        QLabel {
            color: #aaaaaa;
            font-size: 12px;
        }

        QLabel#fieldLabel {
            font-size: 11px;
            color: #666666;
            font-weight: 600;
            letter-spacing: 0.5px;
        }

        QFrame#valueBox {
            background-color: #161616;
            border: 1px solid #252525;
            border-radius: 4px;
        }

        QPushButton {
            background-color: #181818;
            border: 1px solid #2a2a2a;
            border-radius: 6px;
            padding: 6px 20px;
            font-size: 12px;
            color: #cccccc;
            min-width: 120px;
        }

        QPushButton:hover {
            border: 1px solid #4cc2ff;
            color: #4cc2ff;
        }

        QFrame#divider {
            background-color: #1e1e1e;
        }

        """)

        # ── Root layout ───────────────────────
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 22, 30, 22)
        root.setSpacing(0)

        # ── Title ─────────────────────────────
        title = QLabel("REGRESSION SUITE COMPLETED")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            color: #4cc2ff;
            font-size: 14px;
            font-weight: 700;
            letter-spacing: 0.5px;
        """)
        root.addWidget(title)

        root.addSpacing(20)

        # ── Field rows ────────────────────────
        LABEL_W = 100
        VALUE_W = 180

        field_rows = [
            ("TOTAL",       str(self.result.get("total", 0))),
            ("PASSED",      str(self.result.get("passed", 0))),
            ("FAILED",      str(self.result.get("failed", 0))),
        ]
        report_path = self.result.get("report")
        if report_path:
            field_rows.append(("HTML REPORT", os.path.basename(report_path)))

        for lbl_text, val_text in field_rows:
            root.addLayout(self._field_row(lbl_text, val_text, LABEL_W, VALUE_W))
            root.addSpacing(7)



        # ── Divider + Buttons ─────────────────
        root.addSpacing(16)
        root.addWidget(self._divider())
        root.addSpacing(14)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        open_btn = QPushButton("Open Reports Folder")
        open_btn.clicked.connect(self.open_report_folder)
        btn_row.addWidget(open_btn)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)

        btn_row.addStretch()
        root.addLayout(btn_row)

    # ── Helpers ───────────────────────────────

    def _field_row(self, label_text, value_text, label_w, value_w):
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addStretch()

        lbl = QLabel(label_text)
        lbl.setObjectName("fieldLabel")
        lbl.setFixedWidth(label_w)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(lbl)

        box = QFrame()
        box.setObjectName("valueBox")
        box.setFixedHeight(24)
        box.setFixedWidth(value_w)

        box_layout = QHBoxLayout(box)
        box_layout.setContentsMargins(8, 0, 8, 0)
        box_layout.setSpacing(0)

        val = QLabel(value_text)
        val.setStyleSheet("color: #4cc2ff; font-size: 12px;")
        val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        val.setToolTip(value_text)
        box_layout.addWidget(val)

        row.addWidget(box)
        row.addStretch()

        return row

    def _divider(self):
        line = QFrame()
        line.setObjectName("divider")
        line.setFixedHeight(1)
        return line

    # ── Open Reports Folder ───────────────────
    def open_report_folder(self):
        folder = os.path.abspath("reports")
        os.makedirs(folder, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))