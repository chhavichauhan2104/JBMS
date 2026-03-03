from PyQt6.QtWidgets import (
    QWidget, QLabel, QComboBox,
    QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QMessageBox, QSizePolicy, QScrollArea,
    QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QIcon, QFont, QColor, QPainter, QPainterPath

from services.jira_service import JiraService
from automation.recorder_controller import PlaywrightRecorder
from ui.dialogs.run_script_dialog import RunScriptDialog
from ui.dialogs.regression_suite_dialog import RegressionSuiteDialog
from core.activity_log import get_activities, TYPE_SCRIPT, TYPE_REGRESSION, TYPE_BUG_RECORD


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
        font = QFont("Segoe UI")
        font.setPointSize(10)
        self.setFont(font)

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()

    def showPopup(self):
        self.view().setMinimumWidth(self.width())
        super().showPopup()


# ==========================================================
# Sidebar Nav Button
# ==========================================================

class NavButton(QPushButton):
    def __init__(self, icon_text: str, label: str, active: bool = False):
        super().__init__()
        self.setFixedHeight(38)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True)
        self.setChecked(active)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(10)

        icon_lbl = QLabel(icon_text)
        icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        icon_lbl.setStyleSheet("background:transparent; border:none; font-size:16px;")
        layout.addWidget(icon_lbl)

        text_lbl = QLabel(label)
        text_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_lbl.setStyleSheet("background:transparent; border:none; font-size:13px; font-weight:500;")
        layout.addWidget(text_lbl)
        layout.addStretch()

        self._update_style()
        self.toggled.connect(self._update_style)

    def _update_style(self):
        if self.isChecked():
            self.setStyleSheet("""
                QPushButton {
                    background-color: rgba(29,78,216,0.18);
                    border: none;
                    border-radius: 8px;
                    color: #1d4ed8;
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 8px;
                    color: #64748b;
                }
                QPushButton:hover {
                    background-color: rgba(51,65,85,0.5);
                    color: #e2e8f0;
                }
            """)


# ==========================================================
# Action Card Button
# ==========================================================

class ActionCard(QPushButton):
    def __init__(self, icon_char: str, icon_color: str,
                 title: str, description: str, handler):
        super().__init__()
        self.setFixedHeight(76)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(16, 0, 16, 0)
        outer.setSpacing(16)

        # Icon box
        icon_box = QFrame()
        icon_box.setFixedSize(48, 48)
        icon_box.setObjectName("iconBox")
        icon_box.setStyleSheet(f"""
            QFrame#iconBox {{
                background-color: rgba(51,65,85,0.5);
                border: 1px solid #334155;
                border-radius: 10px;
            }}
        """)
        icon_box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        icon_inner = QVBoxLayout(icon_box)
        icon_inner.setContentsMargins(0, 0, 0, 0)
        icon_lbl = QLabel(icon_char)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        icon_lbl.setStyleSheet(f"color:{icon_color}; font-size:22px; background:transparent; border:none;")
        icon_inner.addWidget(icon_lbl)
        outer.addWidget(icon_box)

        # Text
        text_col = QVBoxLayout()
        text_col.setSpacing(3)
        text_col.setContentsMargins(0, 0, 0, 0)

        title_lbl = QLabel(title)
        title_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        title_lbl.setStyleSheet("""
            color: #f1f5f9; font-size: 14px; font-weight: 700;
            font-family: 'Segoe UI', sans-serif; background: transparent; border:none;
        """)
        title_lbl.setObjectName("cardTitle")

        desc_lbl = QLabel(description)
        desc_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        desc_lbl.setStyleSheet("""
            color: #64748b; font-size: 11px;
            font-family: 'Segoe UI', sans-serif; background: transparent; border:none;
        """)

        text_col.addWidget(title_lbl)
        text_col.addWidget(desc_lbl)
        outer.addLayout(text_col)
        outer.addStretch()

        # Arrow
        arrow = QLabel("›")
        arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        arrow.setStyleSheet("color: #334155; font-size: 20px; background:transparent; border:none;")
        arrow.setObjectName("arrow")
        outer.addWidget(arrow)

        self.setStyleSheet("""
            QPushButton {
                background-color: rgba(30,41,59,0.4);
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 14px;
            }
            QPushButton:hover {
                background-color: #1e293b;
                border-color: rgba(29,78,216,0.5);
            }
            QPushButton:pressed {
                background-color: #172033;
            }
            QPushButton:disabled {
                background-color: rgba(15,23,42,0.4);
                border-color: rgba(30,41,59,0.3);
            }
        """)

        self.clicked.connect(handler)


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
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinimizeButtonHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setMinimumSize(900, 600)

        # Dark base
        self.setStyleSheet("""
            QWidget {
                background-color: #0a0c10;
                color: #cbd5e1;
                font-family: 'Segoe UI', sans-serif;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #334155;
                border-radius: 3px;
                min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

        self.init_ui()
        self.refresh_activity()
        self.load_projects_async()
        self.showMaximized()

    # ======================================================
    # UI Setup
    # ======================================================

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Outer card container centered
        outer = QHBoxLayout()
        outer.setContentsMargins(32, 24, 32, 24)

        card = QFrame()
        card.setObjectName("mainCard")
        card.setStyleSheet("""
            QFrame#mainCard {
                background-color: #1e293b;
                border: 1px solid rgba(51,65,85,0.5);
                border-radius: 16px;
            }
        """)
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(50)
        shadow.setOffset(0, 20)
        shadow.setColor(QColor(0, 0, 0, 128))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # ── Top header bar ────────────────────
        card_layout.addWidget(self._build_header())

        # ── Body (sidebar + main) ─────────────
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        body.addWidget(self._build_sidebar())

        divider = QFrame()
        divider.setFixedWidth(1)
        divider.setStyleSheet("background-color: rgba(51,65,85,0.5);")
        body.addWidget(divider)

        body.addWidget(self._build_main_content(), 1)

        body_widget = QWidget()
        body_widget.setLayout(body)
        body_widget.setStyleSheet("background:transparent;")
        card_layout.addWidget(body_widget, 1)

        # ── Footer ────────────────────────────
        card_layout.addWidget(self._build_footer())

        outer.addWidget(card)
        root.addLayout(outer)

    # ── Header ────────────────────────────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(60)
        header.setStyleSheet("""
            QFrame#header {
                background-color: rgba(30,41,59,0.4);
                border-bottom: 1px solid rgba(51,65,85,0.5);
                border-top-left-radius: 16px;
                border-top-right-radius: 16px;
            }
        """)

        h = QHBoxLayout(header)
        h.setContentsMargins(20, 0, 20, 0)
        h.setSpacing(12)

        # Bug icon badge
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
            lbl = QLabel()
            lbl.setPixmap(px)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("background:transparent;")
            badge_layout.addWidget(lbl)

        h.addWidget(icon_badge)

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

        # Window control dots
        for color in ["#334155", "#334155", "#f43f5e"]:
            dot = QFrame()
            dot.setFixedSize(12, 12)
            dot.setStyleSheet(f"background:{color}; border-radius:6px;")
            h.addWidget(dot)

        return header

    # ── Sidebar ───────────────────────────────────────────
    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(260)
        sidebar.setStyleSheet("""
            QFrame#sidebar {
                background-color: rgba(15,23,42,0.4);
                border-bottom-left-radius: 16px;
            }
        """)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setSpacing(0)

        # Section label
        ws_lbl = QLabel("PROJECT WORKSPACE")
        ws_lbl.setStyleSheet("""
            color:#475569; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        layout.addWidget(ws_lbl)
        layout.addSpacing(12)

        # Project dropdown
        self.project_dropdown = CleanComboBox()
        self.project_dropdown.setFixedHeight(40)
        self.project_dropdown.addItem("Loading projects...")
        self.project_dropdown.setEnabled(False)
        self.project_dropdown.setStyleSheet("""
            QComboBox {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
                padding-left: 12px;
                color: #e2e8f0;
                font-size: 13px;
                font-family: 'Segoe UI', sans-serif;
            }
            QComboBox:hover { border-color: #475569; }
            QComboBox:focus { border-color: #1d4ed8; }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 28px;
                border: none;
                background: transparent;
            }
            QComboBox::down-arrow {
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid #64748b;
                width: 0; height: 0;
            }
            QComboBox QAbstractItemView {
                background-color: #1e293b;
                color: #e2e8f0;
                font-size: 13px;
                border: 1px solid #334155;
                selection-background-color: #2d3f5e;
                selection-color: #93c5fd;
                outline: none;
                padding: 4px 0;
            }
            QComboBox QAbstractItemView::item {
                padding: 8px 12px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #263550;
                color: #93c5fd;
            }
        """)
        layout.addWidget(self.project_dropdown)
        layout.addSpacing(24)

        # Nav items
        self.nav_dashboard = NavButton("⊞", "Dashboard", active=True)

        layout.addWidget(self.nav_dashboard)
        layout.addSpacing(2)

        layout.addStretch()

        # Status card
        status_card = QFrame()
        status_card.setObjectName("statusCard")
        status_card.setStyleSheet("""
            QFrame#statusCard {
                background-color: rgba(30,58,138,0.2);
                border: 1px solid rgba(29,78,216,0.2);
                border-radius: 10px;
                padding: 4px;
            }
        """)
        sc_layout = QVBoxLayout(status_card)
        sc_layout.setContentsMargins(12, 12, 12, 12)
        sc_layout.setSpacing(6)

        status_top = QHBoxLayout()
        dot_lbl = QLabel("ℹ")
        dot_lbl.setStyleSheet("color:#1d4ed8; font-size:14px; background:transparent;")
        st_lbl = QLabel("STATUS")
        st_lbl.setStyleSheet("""
            color:#1d4ed8; font-size:9px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        status_top.addWidget(dot_lbl)
        status_top.addWidget(st_lbl)
        status_top.addStretch()
        sc_layout.addLayout(status_top)

        self.status_text = QLabel("Select a project to get started.")
        self.status_text.setWordWrap(True)
        self.status_text.setStyleSheet("""
            color: rgba(191,219,254,0.8); font-size:11px;
            line-height: 1.5; background:transparent;
        """)
        sc_layout.addWidget(self.status_text)
        layout.addWidget(status_card)

        return sidebar

    # ── Main Content ──────────────────────────────────────
    def _build_main_content(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(content)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(0)

        # Header
        tools_row = QHBoxLayout()
        wrench = QLabel("🔧")
        wrench.setStyleSheet("font-size:13px; background:transparent;")
        tools_tag = QLabel("AUTOMATION TOOLS")
        tools_tag.setStyleSheet("""
            color:#1d4ed8; font-size:11px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        tools_row.addWidget(wrench)
        tools_row.addWidget(tools_tag)
        tools_row.addStretch()
        layout.addLayout(tools_row)
        layout.addSpacing(8)

        h2 = QLabel("Manage Bug Scripts")
        h2.setStyleSheet("""
            color:#f8fafc; font-size:28px; font-weight:700;
            font-family:'Segoe UI', sans-serif; background:transparent;
        """)
        layout.addWidget(h2)
        layout.addSpacing(6)

        desc = QLabel("Record, execute and manage automated bug verification\nand regression suites for your selected project workspace.")
        desc.setStyleSheet("""
            color:#64748b; font-size:12px; line-height:1.6;
            font-family:'Segoe UI', sans-serif; background:transparent;
        """)
        layout.addWidget(desc)
        layout.addSpacing(28)

        # Available Actions label
        actions_lbl = QLabel("AVAILABLE ACTIONS")
        actions_lbl.setStyleSheet("""
            color:#475569; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        layout.addWidget(actions_lbl)
        layout.addSpacing(12)

        # Action cards
        self.record_button = ActionCard(
            "⏺", "#f43f5e",
            "Record Bug",
            "Start recording a new bug verification script for an open ticket.",
            self.record_bug
        )
        self.run_specific_button = ActionCard(
            "▶", "#10b981",
            "Run Specific Bug Script",
            "Execute a single bug verification script manually from the library.",
            self.open_run_script_dialog
        )
        self.run_regression_button = ActionCard(
            "◫", "#1d4ed8",
            "Run Regression Suite",
            "Run all bug scripts as a full automated regression suite.",
            self.open_regression_suite_dialog
        )

        for btn in [self.record_button, self.run_specific_button, self.run_regression_button]:
            btn.setEnabled(False)
            layout.addWidget(btn)
            layout.addSpacing(8)

        layout.addSpacing(16)

        # ── Recent Activity section ────────────────────────────
        act_label = QLabel("RECENT ACTIVITY")
        act_label.setStyleSheet("""
            color:#475569; font-size:10px; font-weight:700;
            letter-spacing:2px; background:transparent;
        """)
        layout.addWidget(act_label)
        layout.addSpacing(10)

        # Container widget — rebuilt by refresh_activity()
        self._activity_container = QWidget()
        self._activity_container.setStyleSheet("background:transparent;")
        self._activity_layout = QVBoxLayout(self._activity_container)
        self._activity_layout.setContentsMargins(0, 0, 0, 0)
        self._activity_layout.setSpacing(6)
        layout.addWidget(self._activity_container)

        layout.addStretch()

        scroll.setWidget(content)
        return scroll

    # ── Footer ────────────────────────────────────────────
    def _build_footer(self):
        footer = QFrame()
        footer.setObjectName("footer")
        footer.setFixedHeight(36)
        footer.setStyleSheet("""
            QFrame#footer {
                background-color: rgba(30,41,59,0.4);
                border-top: 1px solid rgba(51,65,85,0.5);
                border-bottom-left-radius: 16px;
                border-bottom-right-radius: 16px;
            }
        """)

        f = QHBoxLayout(footer)
        f.setContentsMargins(20, 0, 20, 0)
        f.setSpacing(20)

        for dot_color, text in [("#10b981", "API Connection Active"), ("#10b981", "Runner Service Online")]:
            row = QHBoxLayout()
            row.setSpacing(6)
            dot = QFrame()
            dot.setFixedSize(7, 7)
            dot.setStyleSheet(f"background:{dot_color}; border-radius:3px;")
            lbl = QLabel(text)
            lbl.setStyleSheet("color:#475569; font-size:11px; background:transparent;")
            row.addWidget(dot)
            row.addWidget(lbl)
            w = QWidget()
            w.setLayout(row)
            w.setStyleSheet("background:transparent;")
            f.addWidget(w)

        f.addStretch()

        ver = QLabel("")
        ver.setStyleSheet("color:#334155; font-size:10px; letter-spacing:1px; background:transparent;")
        f.addWidget(ver)

        return footer

    # ======================================================
    # Recent Activity
    # ======================================================

    def refresh_activity(self):
        """Clear and rebuild the Recent Activity panel from the log."""
        # Remove all existing rows
        while self._activity_layout.count():
            item = self._activity_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        activities = get_activities(limit=5)

        if not activities:
            empty = QLabel("No activity yet. Run a script or record a bug to get started.")
            empty.setWordWrap(True)
            empty.setStyleSheet("""
                color:#334155; font-size:12px; font-style:italic;
                background:transparent;
            """)
            self._activity_layout.addWidget(empty)
            return

        for entry in activities:
            self._activity_layout.addWidget(self._make_activity_row(entry))

    def _make_activity_row(self, entry: dict) -> QFrame:
        """Build one activity row card matching the main window design language."""
        act_type  = entry.get("type", "")
        status    = entry.get("status", "")
        proj      = entry.get("project_key", "")
        issue     = entry.get("issue_key", "")
        details   = entry.get("details", "")
        timestamp = entry.get("timestamp", "")

        # ── Type icon + color ─────────────────────────────────
        if act_type == TYPE_SCRIPT:
            icon, icon_color, type_label = "▶", "#10b981", "Script"
        elif act_type == TYPE_REGRESSION:
            icon, icon_color, type_label = "◫", "#1d4ed8", "Regression"
        else:  # bug_record
            icon, icon_color, type_label = "⏺", "#f43f5e", "Bug Record"

        # ── Status badge style ────────────────────────────────
        if status == "passed" or status == "created":
            badge_fg = "#10b981"
            badge_bg = "rgba(16,185,129,0.12)"
            badge_bd = "rgba(16,185,129,0.25)"
        else:
            badge_fg = "#f43f5e"
            badge_bg = "rgba(244,63,94,0.12)"
            badge_bd = "rgba(244,63,94,0.25)"

        badge_text = status.upper()

        # ── Row frame ─────────────────────────────────────────
        row = QFrame()
        row.setObjectName("actRow")
        row.setStyleSheet("""
            QFrame#actRow {
                background-color: rgba(30,41,59,0.3);
                border: 1px solid rgba(51,65,85,0.4);
                border-radius: 10px;
            }
        """)

        hl = QHBoxLayout(row)
        hl.setContentsMargins(14, 10, 14, 10)
        hl.setSpacing(12)

        # Icon box
        icon_box = QFrame()
        icon_box.setFixedSize(36, 36)
        icon_box.setObjectName("actIcon")
        icon_box.setStyleSheet(f"""
            QFrame#actIcon {{
                background-color: rgba(51,65,85,0.5);
                border: 1px solid #334155;
                border-radius: 8px;
            }}
        """)
        icon_box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        ib_layout = QVBoxLayout(icon_box)
        ib_layout.setContentsMargins(0, 0, 0, 0)
        icon_lbl = QLabel(icon)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            f"color:{icon_color}; font-size:16px; background:transparent; border:none;"
        )
        icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        ib_layout.addWidget(icon_lbl)
        hl.addWidget(icon_box)

        # Text column
        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        text_col.setContentsMargins(0, 0, 0, 0)

        # Primary line: type + project/issue
        primary = issue if issue else proj
        title_text = f"{type_label}  {primary}" if primary else type_label
        title_lbl = QLabel(title_text)
        title_lbl.setStyleSheet("""
            color:#e2e8f0; font-size:13px; font-weight:600;
            background:transparent; border:none;
        """)
        title_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        # Secondary line: details
        detail_lbl = QLabel(details)
        detail_lbl.setStyleSheet("""
            color:#475569; font-size:11px;
            background:transparent; border:none;
        """)
        detail_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        text_col.addWidget(title_lbl)
        text_col.addWidget(detail_lbl)
        hl.addLayout(text_col)
        hl.addStretch()

        # Right side: badge + timestamp (stacked)
        right_col = QVBoxLayout()
        right_col.setSpacing(4)
        right_col.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        badge = QLabel(badge_text)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(f"""
            color:{badge_fg};
            background:{badge_bg};
            border:1px solid {badge_bd};
            border-radius:8px;
            padding:2px 10px;
            font-size:10px;
            font-weight:700;
        """)
        badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        time_lbl = QLabel(timestamp[11:16] if len(timestamp) > 16 else timestamp)
        time_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        time_lbl.setStyleSheet("""
            color:#334155; font-size:10px;
            background:transparent; border:none;
        """)
        time_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        right_col.addWidget(badge)
        right_col.addWidget(time_lbl)
        hl.addLayout(right_col)

        return row

    # ======================================================
    # Async Project Loading
    # ======================================================

    def load_projects_async(self):
        self.project_worker = ProjectLoadWorker(self.jira)
        self.project_worker.finished.connect(self.populate_projects)
        self.project_worker.finished.connect(self.project_worker.quit)
        self.project_worker.finished.connect(self.project_worker.deleteLater)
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

        if enabled:
            project_name = self.project_dropdown.currentText()
            self.status_text.setText(
                f"Project <b>{project_name}</b> is currently active and ready for automation scripts."
            )
        else:
            self.status_text.setText("Select a project to get started.")

    # ======================================================
    # Actions
    # ======================================================

    def record_bug(self):
        project_key = self.project_dropdown.currentData()
        recorder = PlaywrightRecorder(project_key, self.base_url)
        recorder._on_complete = self.refresh_activity   # refresh panel after bug created
        recorder.start(self)

    def open_run_script_dialog(self):
        project_key = self.project_dropdown.currentData()
        dialog = RunScriptDialog(project_key, self)
        dialog.exec()
        self.refresh_activity()

    def open_regression_suite_dialog(self):
        project_key = self.project_dropdown.currentData()

        if not project_key:
            QMessageBox.warning(self, "No Project", "Please select a project first.")
            return

        dialog = RegressionSuiteDialog(project_key, self)
        dialog.exec()
        self.refresh_activity()