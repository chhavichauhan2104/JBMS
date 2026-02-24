from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon
from services.jira_service import JiraService
from core.config_manager import save_config, load_config
from ui.loading_dialog import LoadingDialog
from urllib.parse import urlparse


# ==========================================================
# Login Worker
# ==========================================================

class LoginWorker(QThread):
    finished = pyqtSignal(bool)

    def __init__(self, base_url, username, password):
        super().__init__()
        self.base_url = base_url
        self.username = username
        self.password = password

    def run(self):
        jira = JiraService(self.base_url, self.username, self.password)
        success = jira.validate_login()
        self.finished.emit(success)


# ==========================================================
# Login Window
# ==========================================================

class LoginWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Jira Login")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.resize(400, 310)
        self.setMinimumSize(360, 280)

        self.setStyleSheet("QWidget { background-color: #111111; }")

        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Sign in to Jira")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 16px; font-weight: 700; color: #4cc2ff; background: transparent;"
        )
        main_layout.addWidget(title)
        main_layout.addSpacing(14)

        card = QFrame()
        card.setFixedWidth(320)
        card.setStyleSheet("""
            QFrame {
                background-color: #161616;
                border-radius: 12px;
                border: 1px solid #1e1e1e;
            }
        """)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Jira Base URL")

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Email / Username")

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("API Token / Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        layout.addWidget(self.url_input)
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)

        self.login_button = QPushButton("Login")
        self.login_button.setFixedHeight(36)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.setStyleSheet("""
            QPushButton {
                background-color: #0d2a45;
                color: #4cc2ff;
                border: 1px solid #1a5a8a;
                border-radius: 7px;
                font-size: 13px;
                font-weight: 600;
                font-family: 'Segoe UI', sans-serif;
                letter-spacing: 0.4px;
            }
            QPushButton:hover {
                background-color: #4cc2ff;
                color: #0a0a0a;
                border: 1px solid #4cc2ff;
            }
            QPushButton:pressed {
                background-color: #2aa8e8;
                color: #0a0a0a;
                border: 1px solid #2aa8e8;
            }
        """)
        self.login_button.clicked.connect(self.handle_login)

        layout.addWidget(self.login_button)

        main_layout.addWidget(card)

        config = load_config()
        if config:
            self.url_input.setText(config.get("base_url", ""))
            self.username_input.setText(config.get("username", ""))
            self.password_input.setText(config.get("password", ""))

    # ======================================================
    # Handle Login
    # ======================================================

    def handle_login(self):

        base_url = self.url_input.text().strip()
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()

        if not base_url or not username or not password:
            QMessageBox.warning(self, "JBMS", "All fields are required.")
            return

        parsed = urlparse(base_url)
        if not parsed.scheme or not parsed.netloc:
            QMessageBox.warning(self, "JBMS", "Enter a valid URL (https://...).")
            return

        # Show loading dialog
        self.loading = LoadingDialog("Validating credentials...", self, show_cancel=False)

        # Make dialog smaller only for login
        self.loading.setFixedSize(260, 110)

        self.loading.show()
    
        self.worker = LoginWorker(base_url, username, password)
        self.worker.finished.connect(
            lambda success: self.on_login_finished(success, base_url, username, password)
        )
        self.worker.start()

    def on_login_finished(self, success, base_url, username, password):

        self.loading.close()

        if success:
            save_config(base_url, username, password)

            from ui.main_window import MainWindow
            self.main_window = MainWindow(base_url)
            self.main_window.show()
            self.close()
        else:
            QMessageBox.critical(self, "JBMS", "Login Failed. Invalid credentials.")
            
    