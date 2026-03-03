from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame,
    QMessageBox, QGraphicsDropShadowEffect, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap, QColor

from core.config_manager import save_config, load_config
from ui.components.card_frame import CardFrame
from ui.components.styled_input import StyledInput
from ui.workers.login_worker import LoginWorker
from ui.dialogs.loading_dialog import LoadingDialog
from urllib.parse import urlparse


class LoginWindow(QWidget):
    """Full-screen login window styled to match the main window dark theme."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("JBMS")
        self.setWindowIcon(QIcon("assets/app_icon.png"))
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMaximizeButtonHint
        )

        # Dark base — mirrors MainWindow stylesheet
        self.setStyleSheet("""
            QWidget {
                background-color: #0a0c10;
                color: #cbd5e1;
                font-family: 'Segoe UI', sans-serif;
            }
        """)

        self._setup_ui()

        config = load_config()
        if config:
            self.url_input.setText(config.get("base_url", ""))
            self.username_input.setText(config.get("username", ""))
            self.password_input.setText(config.get("password", ""))

        self.showMaximized()

    # ──────────────────────────────────────────────────────────
    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Centre the card vertically and horizontally
        centre = QVBoxLayout()
        centre.setAlignment(Qt.AlignmentFlag.AlignCenter)
        centre.setContentsMargins(32, 32, 32, 32)

        self.card = CardFrame()
        self.card.setFixedWidth(460)
        self.card.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)

        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(50)
        shadow.setOffset(0, 20)
        shadow.setColor(QColor(0, 0, 0, 128))
        self.card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        card_layout.addWidget(self._build_card_header())
        card_layout.addWidget(self._build_card_body())
        card_layout.addWidget(self._build_card_footer())

        centre.addWidget(self.card)
        root.addLayout(centre)

    # ── Card header — mirrors main window header style ────────
    def _build_card_header(self):
        header = QFrame()
        header.setObjectName("loginHeader")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#loginHeader {
                background-color: rgba(30,41,59,0.4);
                border-bottom: 1px solid rgba(51,65,85,0.5);
                border-top-left-radius: 16px;
                border-top-right-radius: 16px;
            }
        """)

        h = QHBoxLayout(header)
        h.setContentsMargins(20, 0, 20, 0)
        h.setSpacing(12)

        # Blue bug icon badge (identical to main window)
        icon_badge = QFrame()
        icon_badge.setFixedSize(36, 36)
        icon_badge.setStyleSheet("""
            background-color: #1d4ed8;
            border-radius: 8px;
        """)
        badge_layout = QVBoxLayout(icon_badge)
        badge_layout.setContentsMargins(0, 0, 0, 0)
        px = QPixmap("assets/bug_image.png")
        if not px.isNull():
            px = px.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
            badge_lbl = QLabel()
            badge_lbl.setPixmap(px)
            badge_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge_lbl.setStyleSheet("background:transparent;")
            badge_layout.addWidget(badge_lbl)
        h.addWidget(icon_badge)

        # Title + subtitle
        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        t1 = QLabel("JBMS")
        t1.setStyleSheet("color:#f1f5f9; font-size:15px; font-weight:700; background:transparent;")
        t2 = QLabel("BUG MANAGEMENT SYSTEM")
        t2.setStyleSheet("color:#475569; font-size:9px; font-weight:700; letter-spacing:2px; background:transparent;")
        title_col.addWidget(t1)
        title_col.addWidget(t2)
        h.addLayout(title_col)
        h.addStretch()

        # Window control dots (decorative)
        for color in ["#334155", "#334155", "#f43f5e"]:
            dot = QFrame()
            dot.setFixedSize(12, 12)
            dot.setStyleSheet(f"background:{color}; border-radius:6px;")
            h.addWidget(dot)

        return header

    # ── Card body — login form ────────────────────────────────
    def _build_card_body(self):
        body = QFrame()
        body.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(body)
        layout.setContentsMargins(32, 28, 32, 24)
        layout.setSpacing(0)

        # Section tag — mirrors "AUTOMATION TOOLS" label style
        tag_row = QHBoxLayout()
        tag_lbl = QLabel("🔐  AUTHENTICATION")
        tag_lbl.setStyleSheet("""
            color:#1d4ed8; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        tag_row.addWidget(tag_lbl)
        tag_row.addStretch()
        layout.addLayout(tag_row)
        layout.addSpacing(8)

        # Main heading
        heading = QLabel("Welcome Back")
        heading.setStyleSheet("""
            color:#f8fafc; font-size:26px; font-weight:700;
            font-family:'Segoe UI', sans-serif; background:transparent;
        """)
        layout.addWidget(heading)
        layout.addSpacing(4)

        sub = QLabel("Sign in to your Jira workspace to continue.")
        sub.setStyleSheet("""
            color:#64748b; font-size:12px;
            font-family:'Segoe UI', sans-serif; background:transparent;
        """)
        layout.addWidget(sub)
        layout.addSpacing(28)

        # Fields
        layout.addWidget(self._field_label("Base URL"))
        layout.addSpacing(6)
        self.url_input = StyledInput("https://instance.atlassian.net", "link", False)
        layout.addWidget(self.url_input)
        layout.addSpacing(16)

        layout.addWidget(self._field_label("Email Address"))
        layout.addSpacing(6)
        self.username_input = StyledInput("name@company.com", "mail", False)
        layout.addWidget(self.username_input)
        layout.addSpacing(16)

        layout.addWidget(self._field_label("API Token"))
        layout.addSpacing(6)
        self.password_input = StyledInput("Enter your API token", "key", True)
        layout.addWidget(self.password_input)
        layout.addSpacing(24)

        # Sign In button — matches main window's blue accent
        self.login_button = QPushButton("Sign In  →")
        self.login_button.setFixedHeight(46)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                color: #f8fafc;
                border: none;
                border-radius: 10px;
                font-size: 14px;
                font-weight: 700;
                font-family: 'Segoe UI Semibold', 'Segoe UI', sans-serif;
                letter-spacing: 0.5px;
            }
            QPushButton:hover   { background-color: rgba(29,78,216,0.85); }
            QPushButton:pressed { background-color: rgba(29,78,216,0.7);  }
        """)
        self.login_button.clicked.connect(self.handle_login)
        layout.addWidget(self.login_button)

        return body

    # ── Card footer — mirrors main window footer ──────────────
    def _build_card_footer(self):
        footer = QFrame()
        footer.setObjectName("loginFooter")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#loginFooter {
                background-color: rgba(30,41,59,0.4);
                border-top: 1px solid rgba(51,65,85,0.5);
                border-bottom-left-radius: 16px;
                border-bottom-right-radius: 16px;
            }
        """)

        f = QHBoxLayout(footer)
        f.setContentsMargins(20, 0, 20, 0)
        f.setSpacing(6)

        dot = QFrame()
        dot.setFixedSize(7, 7)
        dot.setStyleSheet("background:#10b981; border-radius:3px;")
        f.addWidget(dot)

        conn_lbl = QLabel("Secure Connection")
        conn_lbl.setStyleSheet("color:#475569; font-size:11px; background:transparent;")
        f.addWidget(conn_lbl)
        f.addStretch()

        ver = QLabel("")
        ver.setStyleSheet("color:#334155; font-size:10px; letter-spacing:1px; background:transparent;")
        f.addWidget(ver)

        return footer

    # ── Helpers ───────────────────────────────────────────────
    @staticmethod
    def _field_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("""
            color:#94a3b8; font-size:11px; font-weight:600;
            font-family:'Segoe UI', sans-serif; background:transparent;
            letter-spacing: 0.5px;
        """)
        return lbl

    # ── Login logic ───────────────────────────────────────────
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

        self.loading = LoadingDialog("Validating credentials...",
                                     self, show_cancel=False)
        self.loading.show()

        self.worker = LoginWorker(base_url, username, password)
        self.worker.finished.connect(
            lambda ok: self.on_login_finished(ok, base_url, username, password))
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
