from PyQt6.QtWidgets import (
    QWidget, QLabel, QComboBox,
    QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QMessageBox, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QIcon, QFont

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
        font = QFont()
        font.setPointSize(11)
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

        # Keep native title bar but hide maximize button
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )

        self.resize(620, 400)
        self.setMinimumSize(580, 360)

        self.setStyleSheet("""
            QWidget {
                background-color: #0d0d12;
                color: #cccccc;
                font-family: 'Segoe UI', sans-serif;
            }
            QComboBox {
                font-size: 12px;
                background-color: #0a0a14;
                border: 1px solid #1a1a28;
                border-radius: 7px;
                padding-left: 12px;
                color: #7f9fff;
                font-family: 'Courier New', monospace;
                letter-spacing: 0.5px;
                selection-background-color: #0a0a14;
            }
            QComboBox:hover {
                border-color: #2a4a7c;
            }
            QComboBox:focus {
                border-color: #4cc2ff;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
                background: transparent;
            }
            QComboBox::down-arrow {
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid #333355;
                width: 0;
                height: 0;
            }
            QComboBox QAbstractItemView {
                background-color: #0a0a14;
                color: #7f9fff;
                font-size: 12px;
                font-family: 'Courier New', monospace;
                border: 1px solid #1a1a28;
                selection-background-color: #111a2e;
                selection-color: #4cc2ff;
                outline: none;
                padding: 4px 0;
            }
            QComboBox QAbstractItemView::item {
                padding: 6px 12px;
                background-color: #0a0a14;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #111a2e;
                color: #4cc2ff;
            }
        """)

        self.init_ui()
        self.load_projects_async()

    # ======================================================
    # UI Setup
    # ======================================================

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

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
        main_layout.addWidget(accent_bar)

        # ── Header section ────────────────────
        header = QWidget()
        header.setStyleSheet("background: transparent;")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(28, 14, 28, 14)
        header_layout.setSpacing(6)

        # Badge row
        badge = QLabel("◈  JIRA BUG MANAGEMENT SYSTEM")
        badge.setStyleSheet("""
            color: #4cc2ff;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 4px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        header_layout.addWidget(badge)

        # Icon + subtitle row (NO title text — window title bar already shows JBMS)
        icon_sub_row = QHBoxLayout()
        icon_sub_row.setSpacing(12)
        icon_sub_row.setContentsMargins(0, 0, 0, 0)

        icon_label = QLabel()
        pixmap = QPixmap("assets/bug_image.png")
        pixmap = pixmap.scaled(
            32, 32,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(36, 36)
        icon_label.setStyleSheet("background: transparent;")

        subtitle = QLabel("Record, Execute and Manage Automated Bug Verification and Regression")
        subtitle.setStyleSheet("""
            font-size: 11px;
            color: #333355;
            font-weight: 500;
            letter-spacing: 0.3px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)

        icon_sub_row.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        icon_sub_row.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignVCenter)
        icon_sub_row.addStretch()
        header_layout.addLayout(icon_sub_row)

        main_layout.addWidget(header)

        # ── Thin separator ────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #16161e;")
        main_layout.addWidget(sep)
        main_layout.addSpacing(18)

        # ── Content columns ───────────────────
        content_widget = QWidget()
        content_widget.setStyleSheet("background: transparent;")
        content_layout = QHBoxLayout(content_widget)
        content_layout.setContentsMargins(24, 0, 24, 0)
        content_layout.setSpacing(16)

        content_layout.addLayout(self.build_left_column())
        content_layout.addLayout(self.build_right_column())

        main_layout.addWidget(content_widget)
        main_layout.addStretch()
        main_layout.addSpacing(20)

    # ======================================================
    # Left Column (Projects)
    # ======================================================

    def build_left_column(self):
        left_col = QVBoxLayout()
        left_col.setSpacing(8)

        section_label = QLabel("JIRA PROJECTS")
        section_label.setStyleSheet("""
            font-size: 9px;
            color: #333355;
            font-weight: 700;
            letter-spacing: 2.5px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        left_col.addWidget(section_label)

        left_panel = QFrame()
        left_panel.setObjectName("leftPanel")
        left_panel.setFixedWidth(210)
        left_panel.setStyleSheet("""
            QFrame#leftPanel {
                background-color: #0a0a12;
                border-radius: 10px;
                border: 1px solid #1a1a28;
            }
        """)

        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(12, 12, 12, 12)

        self.project_dropdown = CleanComboBox()
        self.project_dropdown.setFixedHeight(36)
        self.project_dropdown.addItem("Loading projects...")
        self.project_dropdown.setEnabled(False)

        left_layout.addWidget(self.project_dropdown)
        left_col.addWidget(left_panel)

        hint = QLabel("Select a project to unlock actions →")
        hint.setWordWrap(True)
        hint.setStyleSheet("""
            font-size: 10px;
            color: #252538;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        left_col.addWidget(hint)
        left_col.addStretch()

        return left_col

    # ======================================================
    # Right Column (Actions)
    # ======================================================

    def build_right_column(self):
        right_col = QVBoxLayout()
        right_col.setSpacing(8)

        actions_label = QLabel("ACTIONS")
        actions_label.setStyleSheet("""
            font-size: 9px;
            color: #333355;
            font-weight: 700;
            letter-spacing: 2.5px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        right_col.addWidget(actions_label)

        right_panel = QFrame()
        right_panel.setObjectName("rightPanel")
        right_panel.setStyleSheet("""
            QFrame#rightPanel {
                background-color: #0a0a12;
                border-radius: 10px;
                border: 1px solid #1a1a28;
            }
        """)

        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(10, 10, 10, 10)
        right_layout.setSpacing(6)

        self.record_button = self._create_button(
            "⏺", "Record Bug", "Start recording a new bug verification script",
            self.record_bug
        )
        self.run_specific_button = self._create_button(
            "▶", "Run Specific Bug Script", "Execute a single bug script manually",
            self.open_run_script_dialog
        )
        self.run_regression_button = self._create_button(
            "◫", "Run Regression Suite", "Run all bug scripts as a full regression suite",
            self.open_regression_suite_dialog
        )

        for btn in [self.record_button, self.run_specific_button, self.run_regression_button]:
            btn.setEnabled(False)
            right_layout.addWidget(btn)

        right_col.addWidget(right_panel)
        right_col.addStretch()

        return right_col

    # ======================================================
    # Button Factory
    # ======================================================

    def _create_button(self, icon_char, label, description, handler):
        btn = QPushButton()
        btn.setFixedHeight(52)
        btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        # No tooltip — avoids the black box OS tooltip
        btn.setCursor(Qt.CursorShape.PointingHandCursor)

        btn_layout = QHBoxLayout(btn)
        btn_layout.setContentsMargins(14, 0, 14, 0)
        btn_layout.setSpacing(12)

        icon_lbl = QLabel(icon_char)
        icon_lbl.setFixedWidth(20)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        icon_lbl.setStyleSheet("""
            color: #252540;
            font-size: 13px;
            font-weight: 700;
            background: transparent;
        """)
        icon_lbl.setObjectName("btnIcon")

        divider = QFrame()
        divider.setFixedWidth(1)
        divider.setFixedHeight(28)
        divider.setStyleSheet("background-color: #14141e; border: none;")
        divider.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        text_col.setContentsMargins(0, 0, 0, 0)

        main_lbl = QLabel(label)
        main_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        main_lbl.setStyleSheet("""
            color: #7070a0;
            font-size: 12px;
            font-weight: 500;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        main_lbl.setObjectName("btnMain")

        sub_lbl = QLabel(description)
        sub_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        sub_lbl.setStyleSheet("""
            color: #1e1e30;
            font-size: 9px;
            font-family: 'Segoe UI', sans-serif;
            letter-spacing: 0.2px;
            background: transparent;
        """)
        sub_lbl.setObjectName("btnSub")

        text_col.addWidget(main_lbl)
        text_col.addWidget(sub_lbl)

        btn_layout.addWidget(icon_lbl)
        btn_layout.addWidget(divider)
        btn_layout.addLayout(text_col)
        btn_layout.addStretch()

        btn.setStyleSheet("""
            QPushButton {
                background-color: #0d0d18;
                border: 1px solid #151525;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #0e1428;
                border-color: #2a4a7c;
            }
            QPushButton:pressed {
                background-color: #080e1c;
            }
            QPushButton:disabled {
                background-color: #09090f;
                border-color: #101018;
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
            self.project_dropdown.addItem(project["name"], project["key"])

        self.project_dropdown.setEnabled(True)
        self.project_dropdown.setCurrentIndex(-1)
        self.project_dropdown.currentIndexChanged.connect(self.toggle_buttons)

    # ======================================================
    # Toggle Buttons
    # ======================================================

    def toggle_buttons(self):
        enabled = self.project_dropdown.currentIndex() != -1
        for btn in [self.record_button, self.run_specific_button, self.run_regression_button]:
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