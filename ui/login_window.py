from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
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

        self.setWindowTitle("JBMS")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.MSWindowsFixedSizeDialogHint
        )
        self.resize(420, 480)
        self.setFixedSize(420, 480)

        self.setStyleSheet("""
            QWidget {
                background-color: #0d0d12;
                font-family: 'Segoe UI', sans-serif;
            }
        """)

        self._setup_ui()

        config = load_config()
        if config:
            self.url_input.setText(config.get("base_url", ""))
            self.username_input.setText(config.get("username", ""))
            self.password_input.setText(config.get("password", ""))

    def _setup_ui(self):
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
        badge_bar.setFixedHeight(44)
        badge_layout = QHBoxLayout(badge_bar)
        badge_layout.setContentsMargins(28, 0, 28, 0)

        badge = QLabel("◈  JIRA BUG MANAGEMENT SYSTEM")
        badge.setStyleSheet("""
            color: #4cc2ff;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 4px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        badge_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(badge_bar)

        # ── Hero section ──────────────────────
        hero = QWidget()
        hero.setStyleSheet("background: transparent;")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(28, 6, 28, 20)
        hero_layout.setSpacing(6)

        # Icon + heading row
        icon_row = QHBoxLayout()
        icon_row.setSpacing(12)

        icon_label = QLabel()
        pixmap = QPixmap("assets/bug_image.png")
        pixmap = pixmap.scaled(
            34, 34,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(38, 38)
        icon_label.setStyleSheet("background: transparent;")

        heading = QLabel("Sign in to Jira")
        heading.setStyleSheet("""
            color: #e8e8f0;
            font-size: 22px;
            font-weight: 300;
            letter-spacing: 0.5px;
            font-family: 'Segoe UI Light', 'Segoe UI', sans-serif;
            background: transparent;
        """)

        icon_row.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        icon_row.addWidget(heading, 0, Qt.AlignmentFlag.AlignVCenter)
        icon_row.addStretch()
        hero_layout.addLayout(icon_row)

        sub = QLabel("Enter your Jira credentials to continue")
        sub.setStyleSheet("""
            color: #333355;
            font-size: 10px;
            font-weight: 500;
            letter-spacing: 0.3px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        hero_layout.addWidget(sub)
        root.addWidget(hero)

        # ── Separator ─────────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #16161e;")
        root.addWidget(sep)
        root.addSpacing(24)

        # ── Form card ─────────────────────────
        form_wrapper = QWidget()
        form_wrapper.setStyleSheet("background: transparent;")
        form_layout = QVBoxLayout(form_wrapper)
        form_layout.setContentsMargins(28, 0, 28, 0)
        form_layout.setSpacing(0)

        card = QFrame()
        card.setObjectName("formCard")
        card.setStyleSheet("""
            QFrame#formCard {
                background-color: #0a0a12;
                border: 1px solid #1a1a28;
                border-radius: 10px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(12)

        # URL field
        card_layout.addWidget(self._field_label("JIRA BASE URL"))
        self.url_input = self._make_input("https://yourcompany.atlassian.net", False)
        card_layout.addWidget(self.url_input)

        # Divider
        card_layout.addWidget(self._inner_divider())

        # Email field
        card_layout.addWidget(self._field_label("EMAIL / USERNAME"))
        self.username_input = self._make_input("your@email.com", False)
        card_layout.addWidget(self.username_input)

        # Divider
        card_layout.addWidget(self._inner_divider())

        # Password field
        card_layout.addWidget(self._field_label("API TOKEN / PASSWORD"))
        self.password_input = self._make_input("••••••••••••", True)
        card_layout.addWidget(self.password_input)

        form_layout.addWidget(card)
        root.addWidget(form_wrapper)

        root.addSpacing(20)

        # ── Divider before button ─────────────
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet("background-color: #111120;")
        root.addWidget(div)
        root.addSpacing(18)

        # ── Login button ──────────────────────
        btn_wrapper = QWidget()
        btn_wrapper.setStyleSheet("background: transparent;")
        btn_layout = QHBoxLayout(btn_wrapper)
        btn_layout.setContentsMargins(28, 0, 28, 0)
        btn_layout.addStretch()

        self.login_button = QPushButton("Sign In")
        self.login_button.setFixedHeight(36)
        self.login_button.setFixedWidth(160)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a3a5c, stop:1 #1a2a4c
                );
                border: 1px solid #2a4a7c;
                border-radius: 7px;
                font-size: 12px;
                font-family: 'Segoe UI', sans-serif;
                font-weight: 600;
                color: #4cc2ff;
                letter-spacing: 1.5px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1e4a74, stop:1 #1e3a64
                );
                border-color: #4cc2ff;
                color: #7fd8ff;
            }
            QPushButton:pressed {
                background-color: #0e1e30;
            }
        """)
        self.login_button.clicked.connect(self.handle_login)

        btn_layout.addWidget(self.login_button)
        btn_layout.addStretch()
        root.addWidget(btn_wrapper)
        root.addSpacing(24)

    # ── Helpers ───────────────────────────────

    def _field_label(self, text):
        lbl = QLabel(text)
        lbl.setStyleSheet("""
            color: #2a2a45;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 2px;
            font-family: 'Segoe UI', sans-serif;
            background: transparent;
        """)
        return lbl

    def _make_input(self, placeholder, is_password):
        inp = QLineEdit()
        inp.setPlaceholderText(placeholder)
        inp.setFixedHeight(32)
        if is_password:
            inp.setEchoMode(QLineEdit.EchoMode.Password)
        inp.setStyleSheet("""
            QLineEdit {
                background-color: #07070f;
                border: 1px solid #141428;
                border-radius: 6px;
                padding: 0 12px;
                font-size: 11px;
                font-family: 'Courier New', monospace;
                color: #7f9fff;
                letter-spacing: 0.3px;
            }
            QLineEdit:focus {
                border-color: #2a4a7c;
                color: #b0b8ff;
            }
            QLineEdit::placeholder {
                color: #1e1e30;
            }
        """)
        return inp

    def _inner_divider(self):
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background-color: #111120; border: none;")
        return line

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

        self.loading = LoadingDialog("Validating credentials...", self, show_cancel=False)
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