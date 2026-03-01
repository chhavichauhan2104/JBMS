import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QListWidget, QPushButton, QHBoxLayout,
    QMessageBox, QFrame, QWidget, QListWidgetItem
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
            print("Regression completed")
        except Exception as e:
            print("WORKER ERROR:", e)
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
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )
        self.setFixedSize(420, 460)

        self._setup_ui()
        self.load_scripts()

    # ── UI ────────────────────────────────────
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

        # ── Project heading ───────────────────
        heading_widget = QWidget()
        heading_widget.setStyleSheet("background: transparent;")
        heading_layout = QVBoxLayout(heading_widget)
        heading_layout.setContentsMargins(28, 0, 28, 14)
        heading_layout.setSpacing(5)

        self.project_label = QLabel(f"Project: {self.project_key}")
        self.project_label.setStyleSheet("""
            color: #e8e8f0;
            font-size: 22px;
            font-weight: 300;
            letter-spacing: 0.5px;
            font-family: 'Segoe UI Light', 'Segoe UI', sans-serif;
        """)

        subtitle = QLabel("All bug scripts listed below will be executed as part of the suite.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("""
            color: #333355;
            font-size: 10px;
            font-weight: 500;
            letter-spacing: 0.3px;
            font-family: 'Segoe UI', sans-serif;
        """)

        heading_layout.addWidget(self.project_label)
        heading_layout.addWidget(subtitle)
        root.addWidget(heading_widget)

        # ── Thin separator ────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #16161e;")
        root.addWidget(sep)
        root.addSpacing(16)

        # ── Script list ───────────────────────
        list_wrapper = QWidget()
        list_wrapper.setStyleSheet("background: transparent;")
        list_layout = QVBoxLayout(list_wrapper)
        list_layout.setContentsMargins(24, 0, 24, 0)
        list_layout.setSpacing(0)

        self.script_list = QListWidget()
        self.script_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.script_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.script_list.setStyleSheet("""
            QListWidget {
                background-color: #0a0a12;
                border: 1px solid #1a1a28;
                border-radius: 8px;
                color: #7f9fff;
                font-size: 12px;
                font-family: 'Courier New', 'Consolas', monospace;
                outline: none;
                padding: 6px 0px;
            }
            QListWidget::item {
                padding: 8px 16px;
                border-bottom: 1px solid #111120;
                color: #7f9fff;
                letter-spacing: 0.5px;
            }
            QListWidget::item:last-child {
                border-bottom: none;
            }
            QListWidget::item:hover {
                background-color: #111120;
                color: #4cc2ff;
            }
            QScrollBar:vertical {
                background: #0a0a12;
                width: 5px;
                border-radius: 2px;
            }
            QScrollBar::handle:vertical {
                background: #1e1e30;
                border-radius: 2px;
                min-height: 16px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0px; }
        """)
        list_layout.addWidget(self.script_list)
        root.addWidget(list_wrapper)

        root.addSpacing(16)

        # ── Divider ───────────────────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: #111120;")
        root.addWidget(div)
        root.addSpacing(18)

        # ── Execution Mode Toggle ─────────────
        mode_widget = QWidget()
        mode_widget.setStyleSheet("background: transparent;")
        mode_layout = QHBoxLayout(mode_widget)
        mode_layout.setContentsMargins(24, 0, 24, 0)
        mode_layout.setSpacing(10)

        mode_label = QLabel("Execution Mode:")
        mode_label.setStyleSheet("""
            color: #8888aa;
            font-size: 11px;
            font-family: 'Segoe UI', sans-serif;
        """)

        self.mode_toggle = QPushButton("HEADED")
        self.mode_toggle.setCheckable(True)
        self.mode_toggle.setChecked(False)
        self.mode_toggle.setFixedHeight(28)
        self.mode_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_toggle.setStyleSheet("""
            QPushButton {
                background-color: #1a2a4c;
                border: 1px solid #2a4a7c;
                border-radius: 6px;
                color: #4cc2ff;
                font-size: 10px;
                padding: 0px 18px;
                font-weight: 600;
                letter-spacing: 1px;
            }
            QPushButton:checked {
                background-color: #2a1a3c;
                border: 1px solid #7f5fff;
                color: #caa6ff;
            }
        """)
        self.mode_toggle.clicked.connect(self.toggle_mode)

        mode_layout.addWidget(mode_label)
        mode_layout.addStretch()
        mode_layout.addWidget(self.mode_toggle)
        root.addWidget(mode_widget)
        root.addSpacing(16)

        # ── Run button ────────────────────────
        btn_widget = QWidget()
        btn_widget.setStyleSheet("background: transparent;")
        btn_row = QHBoxLayout(btn_widget)
        btn_row.setContentsMargins(24, 0, 24, 0)
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.run_button = QPushButton("▶   Run Regression Suite")
        self.run_button.setFixedHeight(36)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a3a5c, stop:1 #1a2a4c
                );
                border: 1px solid #2a4a7c;
                border-radius: 7px;
                padding: 0px 28px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                color: #4cc2ff;
                letter-spacing: 1px;
                min-width: 200px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1e4a74, stop:1 #1e3a64
                );
                border-color: #4cc2ff;
                color: #7fd8ff;
            }
            QPushButton:pressed { background-color: #0e1e30; }
            QPushButton:disabled {
                background: #0e0e16;
                border-color: #1a1a28;
                color: #2a2a40;
            }
        """)
        self.run_button.clicked.connect(self.run_regression)

        btn_row.addWidget(self.run_button)
        btn_row.addStretch()
        root.addWidget(btn_widget)
        root.addSpacing(24)

    # ==========================================================
    # Load Scripts
    # ==========================================================
    def load_scripts(self):
        self.project_label.setText(f"Project: {self.project_key}")
        self.script_list.clear()

        project_folder = os.path.join("bug_scripts", self.project_key)

        if not os.path.exists(project_folder):
            item = QListWidgetItem("No regression scripts found.")
            item.setForeground(Qt.GlobalColor.darkGray)
            self.script_list.addItem(item)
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
            item = QListWidgetItem("No regression scripts found.")
            item.setForeground(Qt.GlobalColor.darkGray)
            self.script_list.addItem(item)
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

        is_headless = self.mode_toggle.isChecked()

        self.worker = RegressionWorker(
            self.project_key,
            scripts,
            headless=is_headless
        )
        self.worker.finished.connect(self.handle_result)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.start()

    # ==========================================================
    # Handle Result
    # ==========================================================
    def handle_result(self, result):
        if hasattr(self, "progress_dialog"):
            print("HANDLE RESULT CALLED")
            print(result)
            self.progress_dialog.close()

        self.run_button.setEnabled(True)

        if not result:
            QMessageBox.critical(
                self,
                "Regression Error",
                "Regression execution failed unexpectedly."
            )
            return

        dialog = RegressionResultDialog(result, self)
        dialog.exec()

    def toggle_mode(self):
        if self.mode_toggle.isChecked():
            self.mode_toggle.setText("HEADLESS")
        else:
            self.mode_toggle.setText("HEADED")