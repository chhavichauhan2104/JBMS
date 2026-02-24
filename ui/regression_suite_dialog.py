import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QListWidget, QPushButton, QHBoxLayout,
    QMessageBox, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon

from services.execution_service import ExecutionService
from ui.regression_result_dialog import RegressionResultDialog
from ui.regression_progress_dialog import RegressionProgressDialog


# ==========================================================
# Worker Thread
# ==========================================================
class RegressionWorker(QThread):
    finished = pyqtSignal(dict)

    def __init__(self, project_key, scripts):
        super().__init__()
        self.project_key = project_key
        self.scripts = scripts

    def run(self):
        try:
            result = ExecutionService.run_regression_suite(
                self.project_key, self.scripts
            )
        except Exception:
            result = {
                "total": 0, "passed": 0, "failed": 0,
                "failed_tests": [], "report": None, "screenshot": None
            }
        self.finished.emit(result)


# ==========================================================
# Regression Suite Dialog
# ==========================================================
class RegressionSuiteDialog(QDialog):

    def __init__(self, project_key, parent=None):
        super().__init__(parent)

        self.project_key = project_key
        self.worker = None

        self.setWindowTitle("Regression Suite")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setFixedSize(360, 340)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.setStyleSheet("QDialog { background-color: #0e0e10; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(0)

        # ── Header ─────────────────────────────────────────────────────────
        title = QLabel(f"Project: {project_key}")
        title.setStyleSheet(
            "font-size: 14px; font-weight: 700; color: #4cc2ff; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(title)

        layout.addSpacing(3)

        subtitle = QLabel("All bug scripts listed below will be executed as part of the suite.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(
            "font-size: 11px; color: #44444e; "
            "font-family: 'Segoe UI', sans-serif; background: transparent;"
        )
        layout.addWidget(subtitle)

        layout.addSpacing(12)

        # ── Script list ────────────────────────────────────────────────────
        self.script_list = QListWidget()
        self.script_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.script_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.script_list.setStyleSheet("""
            QListWidget {
                background-color: #141416;
                border: 1px solid #222226;
                border-radius: 7px;
                color: #d0d0d8;
                font-size: 12px;
                font-family: 'Consolas', 'Courier New', monospace;
                outline: none;
                padding: 4px 0px;
            }
            QListWidget::item {
                padding: 6px 12px;
            }
            QListWidget::item:hover {
                background-color: transparent;
            }
            QScrollBar:vertical {
                background: #0f0f11;
                width: 5px;
                border-radius: 2px;
            }
            QScrollBar::handle:vertical {
                background: #2a2a32;
                border-radius: 2px;
                min-height: 16px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0px; }
        """)
        layout.addWidget(self.script_list)

        layout.addSpacing(12)

        # ── Divider ────────────────────────────────────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("QFrame { background-color: #1e1e24; border: none; }")
        layout.addWidget(div)

        layout.addSpacing(12)

        # ── Run button ─────────────────────────────────────────────────────
        self.run_button = QPushButton("Run Regression Suite")
        self.run_button.setFixedHeight(34)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setStyleSheet("""
            QPushButton {
                background-color: #0d2a45;
                border: 1px solid #3a8ef6;
                border-radius: 7px;
                padding: 0px 22px;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
                color: #7cb8ff;
            }
            QPushButton:hover {
                background-color: #4cc2ff;
                border: 1px solid #4cc2ff;
                color: #0a0a0a;
            }
            QPushButton:pressed { background-color: #2aa8e8; }
            QPushButton:disabled {
                background-color: #111113;
                border-color: #1e1e24;
                color: #333338;
            }
        """)
        self.run_button.clicked.connect(self.run_regression)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self.run_button)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.load_scripts()

    # ==========================================================
    # Load Scripts
    # ==========================================================
    def load_scripts(self):
        self.script_list.clear()

        project_folder = os.path.join("bug_scripts", self.project_key)

        if not os.path.exists(project_folder):
            self.script_list.addItem("No regression scripts found.")
            self.run_button.setEnabled(False)
            return

        found = False

        for file in sorted(os.listdir(project_folder)):
            if file.startswith("test_") and file.endswith(".py"):
                issue_key = file.replace("test_", "").replace(".py", "")
                display_key = issue_key.replace("_", "-")
                self.script_list.addItem(display_key)
                found = True

        if not found:
            self.script_list.addItem("No regression scripts found.")
            self.run_button.setEnabled(False)
    # ==========================================================
    # Run Regression
    # ==========================================================
    def run_regression(self):
        scripts = [
            self.script_list.item(i).text()
            for i in range(self.script_list.count())
            if not self.script_list.item(i).text().startswith("No ")
        ]

        if not scripts:
            QMessageBox.warning(self, "No Scripts", "No bug scripts found.")
            return

        self.run_button.setEnabled(False)

        self.progress_dialog = RegressionProgressDialog(self)
        self.progress_dialog.show()

        self.worker = RegressionWorker(self.project_key, scripts)
        self.worker.finished.connect(self.handle_result)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.start()

    # ==========================================================
    # Handle Result
    # ==========================================================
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

        dialog = RegressionResultDialog(result, self)
        dialog.exec()