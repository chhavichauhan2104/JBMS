import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QListWidget, QPushButton, QHBoxLayout,
    QMessageBox, QFrame, QWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QColor, QPixmap

from services.execution_service import ExecutionService
from ui.dialogs.regression_result_dialog import RegressionResultDialog
from ui.dialogs.regression_progress_dialog import RegressionProgressDialog
from core.activity_log import add_activity, TYPE_REGRESSION, STATUS_PASSED, STATUS_FAILED


# ===========================================================
# Worker Thread
# ===========================================================
class RegressionWorker(QThread):
    finished = pyqtSignal(dict)

    def __init__(self, project_key, scripts, headless=False):
        super().__init__()
        self.project_key = project_key
        self.scripts = scripts
        self.headless = headless

    def run(self):
        try:
            result = ExecutionService.run_regression_suite(
                self.project_key,
                self.scripts,
                headless=self.headless
            )
        except Exception as e:
            print("WORKER ERROR:", e)
            result = {
                "total": 0, "passed": 0, "failed": 0,
                "failed_tests": [], "report": None, "screenshot": None
            }
        self.finished.emit(result)


# ===========================================================
# Regression Suite Dialog
# ===========================================================
class RegressionSuiteDialog(QDialog):

    def __init__(self, project_key, parent=None):
        super().__init__(parent)

        self.project_key = project_key
        self.worker = None

        self.setWindowTitle("Regression Suite")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setFixedWidth(500)

        self._setup_ui()
        self.load_scripts()

    # ── UI ─────────────────────────────────────────────────────
    def _setup_ui(self):
        # Base dark background — matches main window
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

        # ── Card ───────────────────────────────────────────────
        card = QFrame()
        card.setObjectName("suiteCard")
        card.setStyleSheet("""
            QFrame#suiteCard {
                background-color: #1e293b;
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 16px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # ── Card header ────────────────────────────────────────
        card_layout.addWidget(self._build_header())

        # ── Card body ──────────────────────────────────────────
        body = QWidget()
        body.setStyleSheet("background:transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 18, 20, 0)
        bl.setSpacing(0)

        # Subtitle
        subtitle = QLabel(
            "All bug scripts listed below will be executed as part of the suite."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("""
            color:#64748b; font-size:11px;
            font-family:'Segoe UI', sans-serif; background:transparent;
        """)
        bl.addWidget(subtitle)
        bl.addSpacing(16)

        # Script list section label
        scripts_tag_row = QHBoxLayout()
        scripts_tag = QLabel("AVAILABLE SCRIPTS")
        scripts_tag.setStyleSheet("""
            color:#475569; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        self._count_badge = QLabel("0")
        self._count_badge.setStyleSheet("""
            color:#1d4ed8; background:rgba(29,78,216,0.12);
            border:1px solid rgba(29,78,216,0.25); border-radius:8px;
            padding:1px 8px; font-size:10px; font-weight:700;
        """)
        scripts_tag_row.addWidget(scripts_tag)
        scripts_tag_row.addWidget(self._count_badge)
        scripts_tag_row.addStretch()
        bl.addLayout(scripts_tag_row)
        bl.addSpacing(8)

        # Script list
        self.script_list = QListWidget()
        self.script_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.script_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.script_list.setMinimumHeight(180)
        self.script_list.setMaximumHeight(280)
        self.script_list.setStyleSheet("""
            QListWidget {
                background-color: rgba(15,23,42,0.6);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 10px;
                color: #cbd5e1;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
                outline: none;
                padding: 4px 0;
            }
            QListWidget::item {
                padding: 10px 16px;
                border-bottom: 1px solid rgba(51,65,85,0.3);
                color: #e2e8f0;
            }
            QListWidget::item:last-child { border-bottom: none; }
            QListWidget::item:hover {
                background-color: rgba(29,78,216,0.1);
                color: #93c5fd;
            }
            QScrollBar:vertical {
                background: transparent; width: 5px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #334155; border-radius: 2px; min-height: 16px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0; }
        """)
        bl.addWidget(self.script_list)
        bl.addSpacing(16)

        # Divider
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: rgba(51,65,85,0.4); border:none;")
        bl.addWidget(div)
        bl.addSpacing(14)

        # Execution mode row — matches main window's muted label style
        mode_row = QHBoxLayout()
        mode_label = QLabel("Execution Mode")
        mode_label.setStyleSheet("""
            color:#64748b; font-size:12px;
            font-family:'Segoe UI', sans-serif; background:transparent;
        """)
        self.mode_toggle = QPushButton("HEADED")
        self.mode_toggle.setCheckable(True)
        self.mode_toggle.setChecked(False)
        self.mode_toggle.setFixedSize(100, 32)
        self.mode_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_toggle.setStyleSheet("""
            QPushButton {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 8px;
                color: #93c5fd;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.5px;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton:hover {
                border-color: rgba(29,78,216,0.5);
                background-color: #1e293b;
                color: #bfdbfe;
            }
            QPushButton:checked {
                background-color: rgba(79,70,229,0.15);
                border-color: rgba(79,70,229,0.5);
                color: #c4b5fd;
            }
        """)
        self.mode_toggle.clicked.connect(self._toggle_mode)
        mode_row.addWidget(mode_label)
        mode_row.addStretch()
        mode_row.addWidget(self.mode_toggle)
        bl.addLayout(mode_row)
        bl.addSpacing(16)

        # Run button — ActionCard-style blue button
        self.run_button = QPushButton("▶   Run Regression Suite")
        self.run_button.setFixedHeight(46)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                border: none;
                border-radius: 10px;
                color: #f8fafc;
                font-size: 13px;
                font-weight: 700;
                font-family: 'Segoe UI', sans-serif;
                letter-spacing: 0.5px;
            }
            QPushButton:hover   { background-color: rgba(29,78,216,0.85); }
            QPushButton:pressed { background-color: rgba(29,78,216,0.7);  }
            QPushButton:disabled {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.4);
                color: #334155;
            }
        """)
        self.run_button.clicked.connect(self.run_regression)
        bl.addWidget(self.run_button)
        bl.addSpacing(4)

        card_layout.addWidget(body)
        card_layout.addWidget(self._build_footer())

        root.addWidget(card)

    # ── Header — mirrors main window header ────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("sHeader")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#sHeader {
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
        t1 = QLabel(f"Project  {self.project_key}")
        t1.setStyleSheet("color:#f1f5f9; font-size:15px; font-weight:700; background:transparent;")
        t2 = QLabel("REGRESSION SUITE")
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

    # ── Footer — mirrors main window footer ────────────────────
    def _build_footer(self):
        footer = QFrame()
        footer.setObjectName("sFooter")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#sFooter {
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

    # ===========================================================
    # Load Scripts
    # ===========================================================
    def load_scripts(self):
        self.script_list.clear()

        project_folder = os.path.join("bug_scripts", self.project_key)

        if not os.path.exists(project_folder):
            item = QListWidgetItem("  No regression scripts found.")
            item.setForeground(QColor("#334155"))
            self.script_list.addItem(item)
            self.run_button.setEnabled(False)
            self._count_badge.setText("0")
            return

        count = 0
        for file in sorted(os.listdir(project_folder)):
            if file.startswith("test_") and file.endswith(".py"):
                issue_key   = file.replace("test_", "").replace(".py", "")
                display_key = issue_key.replace("_", "-")
                item = QListWidgetItem(f"  ▸  {display_key}")
                self.script_list.addItem(item)
                count += 1

        if count == 0:
            item = QListWidgetItem("  No regression scripts found.")
            item.setForeground(QColor("#334155"))
            self.script_list.addItem(item)
            self.run_button.setEnabled(False)

        self._count_badge.setText(str(count))

    # ===========================================================
    # Run Regression
    # ===========================================================
    def run_regression(self):
        # Collect display_key values that don't represent the empty-state message
        scripts = [
            self.script_list.item(i).text().strip().lstrip("▸").strip()
            for i in range(self.script_list.count())
            if not self.script_list.item(i).text().strip().startswith("No ")
        ]

        if not scripts:
            QMessageBox.warning(self, "No Scripts", "No bug scripts found.")
            return

        self.run_button.setEnabled(False)

        self.progress_dialog = RegressionProgressDialog(self)
        self.progress_dialog.show()

        is_headless = self.mode_toggle.isChecked()

        self.worker = RegressionWorker(
            self.project_key,
            scripts,
            headless=is_headless
        )
        self.worker.finished.connect(self.handle_result)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.start()

    # ===========================================================
    # Handle Result
    # ===========================================================
    def handle_result(self, result):
        if hasattr(self, "progress_dialog"):
            self.progress_dialog.close()

        self.run_button.setEnabled(True)

        if not result:
            QMessageBox.critical(
                self, "Regression Error",
                "Regression execution failed unexpectedly."
            )
            return

        # Record activity
        passed = result.get("passed", 0)
        failed = result.get("failed", 0)
        act_status = STATUS_PASSED if failed == 0 else STATUS_FAILED
        details = f"{passed} passed, {failed} failed — {result.get('total', 0)} total"
        add_activity(
            activity_type=TYPE_REGRESSION,
            status=act_status,
            project_key=self.project_key,
            details=details,
            report_path=result.get("report", ""),
        )

        RegressionResultDialog(result, self).exec()

    # ===========================================================
    # Toggle headless / headed
    # ===========================================================
    def _toggle_mode(self):
        self.mode_toggle.setText(
            "HEADLESS" if self.mode_toggle.isChecked() else "HEADED"
        )
