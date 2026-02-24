from PyQt6.QtWidgets import (
    QWidget, QLabel, QComboBox,
    QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtGui import QFont

from services.jira_service import JiraService
from automation.recorder_controller import PlaywrightRecorder
from ui.run_script_dialog import RunScriptDialog
from ui.regression_suite_dialog import RegressionSuiteDialog


# ==========================================================
# Worker Thread - Load Projects
# ==========================================================

class ProjectLoadWorker(QThread):
    finished = pyqtSignal(list)

    def __init__(self, jira):
        super().__init__()
        self.jira = jira

    def run(self):
        try:
            projects = self.jira.get_user_projects()
            self.finished.emit(projects or [])
        except Exception:
            self.finished.emit([])


# ==========================================================
# Custom ComboBox (No accidental scroll)
# ==========================================================

class CleanComboBox(QComboBox):

    def __init__(self):
        super().__init__()

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # 🔥 Force valid font to prevent -1 size bug
        font = QFont()
        font.setPointSize(13)
        self.setFont(font)
        self.view().setFont(font)

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()

    def showPopup(self):
        self.view().setMinimumWidth(self.width())
        super().showPopup()


# ==========================================================
# Main Window
# ==========================================================

class MainWindow(QWidget):

    def __init__(self, base_url):
        super().__init__()

        self.base_url = base_url
        self.jira = JiraService(base_url)

        self.setWindowTitle("JBMS")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.resize(620, 420)
        self.setMinimumSize(580, 380)

        self.setStyleSheet("""
            QWidget {
                background-color: #111111;
                color: #cccccc;
            }

            QLabel, QPushButton {
                font-size: 13px;
            }

            QComboBox {
                font-size: 13px;
                background-color: #1a1a1a;
                border: 1px solid #252525;
                border-radius: 6px;
                padding-left: 8px;
            }

            QComboBox QAbstractItemView {
                background-color: #1a1a1a;
                color: #cccccc;
                font-size: 13px;
                selection-background-color: #4cc2ff;
                selection-color: #0a0a0a;
            }
        """)

        self.init_ui()
        self.load_projects_async()

    # ======================================================
    # UI Setup
    # ======================================================

    def init_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(0)

        # ---------------- HEADER ----------------

        header_layout = QHBoxLayout()
        header_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.setSpacing(10)

        icon_label = QLabel()
        pixmap = QPixmap("assets/bug_image.png")
        pixmap = pixmap.scaled(
            34, 34,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        icon_label.setPixmap(pixmap)

        title = QLabel("Jira Bug Management System")
        title.setStyleSheet("""
            font-size: 22px;
            font-weight: 700;
            color: #4cc2ff;
        """)

        header_layout.addWidget(icon_label)
        header_layout.addWidget(title)
        main_layout.addLayout(header_layout)

        main_layout.addSpacing(6)

        subtitle = QLabel(
            "Record, Execute and Manage Automated Bug Verification and Regression"
        )
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("font-size: 12px; color: #555555;")
        main_layout.addWidget(subtitle)

        main_layout.addSpacing(16)

        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: #1e1e1e;")
        main_layout.addWidget(divider)

        main_layout.addSpacing(16)

        # ---------------- CONTENT ----------------

        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        content_layout.addLayout(self.build_left_column())
        content_layout.addLayout(self.build_right_column())

        main_layout.addLayout(content_layout)

    # ======================================================
    # Left Column (Projects)
    # ======================================================

    def build_left_column(self):

        left_col = QVBoxLayout()
        left_col.setSpacing(6)

        section_label = QLabel("Jira Projects")
        section_label.setStyleSheet("""
            font-size: 13px;
            color: #888888;
            font-weight: 600;
        """)
        left_col.addWidget(section_label)

        left_panel = QFrame()
        left_panel.setFixedWidth(240)
        left_panel.setStyleSheet("""
            QFrame {
                background-color: #161616;
                border-radius: 10px;
                border: 1px solid #1e1e1e;
            }
        """)

        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(12, 12, 12, 12)

        self.project_dropdown = CleanComboBox()
        self.project_dropdown.setFixedHeight(34)
        self.project_dropdown.addItem("Loading projects...")
        self.project_dropdown.setEnabled(False)

        left_layout.addWidget(self.project_dropdown)

        left_col.addWidget(left_panel)

        hint = QLabel("Select a project to unlock actions →")
        hint.setWordWrap(True)
        hint.setStyleSheet("font-size: 12px; color: #444444;")
        left_col.addWidget(hint)

        left_col.addStretch()

        return left_col

    # ======================================================
    # Right Column (Actions)
    # ======================================================

    def build_right_column(self):

        right_col = QVBoxLayout()
        right_col.setSpacing(6)

        actions_label = QLabel("Actions")
        actions_label.setStyleSheet("""
            font-size: 13px;
            color: #888888;
            font-weight: 600;
        """)
        right_col.addWidget(actions_label)

        right_panel = QFrame()
        right_panel.setStyleSheet("""
            QFrame {
                background-color: #161616;
                border-radius: 10px;
                border: 1px solid #1e1e1e;
            }
        """)

        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(12, 12, 12, 12)
        right_layout.setSpacing(7)

        self.record_button = self.create_button("Record Bug", self.record_bug)
        self.run_specific_button = self.create_button(
            "Run Specific Bug Script", self.open_run_script_dialog
        )
        self.run_regression_button = self.create_button(
            "Run Regression Suite", self.open_regression_suite_dialog
        )

        for btn in [
            self.record_button,
            self.run_specific_button,
            self.run_regression_button
        ]:
            btn.setEnabled(False)
            right_layout.addWidget(btn)

        right_col.addWidget(right_panel)
        right_col.addStretch()

        return right_col

    # ======================================================
    # Button Factory
    # ======================================================

    def create_button(self, text, handler):
        btn = QPushButton(text)
        btn.setFixedHeight(34)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #1a1a1a;
                border: 1px solid #252525;
                border-radius: 7px;
                color: #cccccc;
                text-align: left;
                padding-left: 14px;
            }
            QPushButton:hover {
                background-color: #1e1e1e;
                border: 1px solid #4cc2ff;
                color: #4cc2ff;
            }
            QPushButton:disabled {
                background-color: #161616;
                border: 1px solid #1e1e1e;
                color: #333333;
            }
        """)
        btn.clicked.connect(handler)
        return btn

    # ======================================================
    # Async Project Loading
    # ======================================================

    def load_projects_async(self):

        self.project_worker = ProjectLoadWorker(self.jira)
        self.project_worker.finished.connect(self.populate_projects)
        self.project_worker.start()

    def populate_projects(self, projects):

        self.project_dropdown.clear()

        if not projects:
            self.project_dropdown.addItem("No projects found")
            self.project_dropdown.setEnabled(False)
            return

        for project in projects:
            self.project_dropdown.addItem(
                project["name"],
                project["key"]
            )

        self.project_dropdown.setEnabled(True)
        self.project_dropdown.setCurrentIndex(-1)
        self.project_dropdown.currentIndexChanged.connect(self.toggle_buttons)

    # ======================================================
    # Toggle Buttons
    # ======================================================

    def toggle_buttons(self):
        enabled = self.project_dropdown.currentIndex() != -1

        for btn in [
            self.record_button,
            self.run_specific_button,
            self.run_regression_button
        ]:
            btn.setEnabled(enabled)

    # ======================================================
    # Actions
    # ======================================================

    def record_bug(self):
        project_key = self.project_dropdown.currentData()
        recorder = PlaywrightRecorder(project_key, self.base_url)
        recorder.start(self)

    def open_run_script_dialog(self):
        project_key = self.project_dropdown.currentData()
        dialog = RunScriptDialog(project_key, self)
        dialog.exec()

    def open_regression_suite_dialog(self):
        project_key = self.project_dropdown.currentData()

        if not project_key:
            QMessageBox.warning(self, "No Project", "Please select a project first.")
            return

        dialog = RegressionSuiteDialog(project_key, self)
        dialog.exec()