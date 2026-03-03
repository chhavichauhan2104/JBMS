from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QHBoxLayout, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen


def _icon_pixmap(kind: str, size: int = 16) -> QPixmap:
    """Render a clean vector icon pixmap for input fields (dark theme)."""
    px = QPixmap(size, size)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor("#475569"), 1.6,
               Qt.PenStyle.SolidLine,
               Qt.PenCapStyle.RoundCap,
               Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    s = size

    if kind == "link":
        p.drawRoundedRect(1, s//2 - s//5, s//2 - 1, s//5*2, s//5, s//5)
        p.drawRoundedRect(s//2, s//2 - s//5, s//2 - 1, s//5*2, s//5, s//5)
        pen2 = QPen(QColor("#1e293b"), 2)
        p.setPen(pen2)
        p.drawLine(s//2 - 1, s//2 - 2, s//2 - 1, s//2 + 2)
        p.drawLine(s//2,     s//2 - 2, s//2,     s//2 + 2)
        p.setPen(pen)
        p.drawLine(s//2 - 3, s//2, s//2 + 3, s//2)

    elif kind == "mail":
        p.drawRoundedRect(1, s//4 + 1, s - 2, s//2, 2, 2)
        p.drawLine(1, s//4 + 1, s//2, s//2 + 1)
        p.drawLine(s - 1, s//4 + 1, s//2, s//2 + 1)

    elif kind == "key":
        r = s // 4
        p.drawEllipse(1, s//2 - r, r * 2, r * 2)
        p.drawLine(1 + r * 2, s//2, s - 2, s//2)
        p.drawLine(s - 4, s//2, s - 4, s//2 + r)
        p.drawLine(s - 7, s//2, s - 7, s//2 + r - 2)

    elif kind == "eye":
        p.drawArc(1, s//4, s - 2, s//2, 0, 180 * 16)
        p.drawArc(1, s//4, s - 2, s//2, 0, -180 * 16)
        p.setBrush(QColor("#475569"))
        p.drawEllipse(s//2 - s//8, s//2 - s//8, s//4, s//4)

    elif kind == "eye_off":
        p.drawArc(1, s//4, s - 2, s//2, 0, 180 * 16)
        p.drawArc(1, s//4, s - 2, s//2, 0, -180 * 16)
        pen3 = QPen(QColor("#475569"), 1.8,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap)
        p.setPen(pen3)
        p.drawLine(2, s - 3, s - 2, 2)

    p.end()
    return px


class StyledInput(QWidget):
    """Dark-themed styled input field with icon and optional password toggle."""

    def __init__(self, placeholder: str, icon_kind: str,
                 is_password: bool = False, parent=None):
        super().__init__(parent)
        self._is_pw = is_password

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.frame = QFrame()
        self.frame.setFixedHeight(44)
        self._set_border(False)

        row = QHBoxLayout(self.frame)
        row.setContentsMargins(12, 0, 12, 0)
        row.setSpacing(10)

        self._icon_lbl = QLabel()
        self._icon_lbl.setFixedSize(18, 18)
        self._icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_lbl.setPixmap(_icon_pixmap(icon_kind, 16))
        self._icon_lbl.setStyleSheet("background:transparent; border:none;")
        row.addWidget(self._icon_lbl)

        self.input = QLineEdit()
        self.input.setPlaceholderText(placeholder)
        if is_password:
            self.input.setEchoMode(QLineEdit.EchoMode.Password)
        self.input.setStyleSheet("""
            QLineEdit {
                border: none;
                background: transparent;
                color: #e2e8f0;
                font-size: 13px;
                font-family: 'Segoe UI', 'Arial', sans-serif;
                selection-background-color: rgba(29,78,216,0.4);
            }
            QLineEdit::placeholder { color: #475569; }
        """)
        self.input.focusInEvent  = self._focus_in
        self.input.focusOutEvent = self._focus_out
        row.addWidget(self.input)

        if is_password:
            self._pw_visible = False
            self._eye_btn = QPushButton()
            self._eye_btn.setFixedSize(22, 22)
            self._eye_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._eye_btn.setStyleSheet(
                "QPushButton{border:none;background:transparent;}"
            )
            self._eye_btn.setIcon(QIcon(_icon_pixmap("eye_off", 16)))
            self._eye_btn.clicked.connect(self._toggle_pw)
            row.addWidget(self._eye_btn)

        outer.addWidget(self.frame)

    def _set_border(self, focused: bool):
        if focused:
            style = ("QFrame{border:1px solid #1d4ed8;"
                     "border-radius:10px;background:rgba(15,23,42,0.8);}")
        else:
            style = ("QFrame{border:1px solid #334155;"
                     "border-radius:10px;background:rgba(15,23,42,0.8);}")
        self.frame.setStyleSheet(style)

    def _focus_in(self, e):
        self._set_border(True)
        QLineEdit.focusInEvent(self.input, e)

    def _focus_out(self, e):
        self._set_border(False)
        QLineEdit.focusOutEvent(self.input, e)

    def _toggle_pw(self):
        self._pw_visible = not self._pw_visible
        mode = (QLineEdit.EchoMode.Normal
                if self._pw_visible else QLineEdit.EchoMode.Password)
        self.input.setEchoMode(mode)
        icon_kind = "eye" if self._pw_visible else "eye_off"
        self._eye_btn.setIcon(QIcon(_icon_pixmap(icon_kind, 16)))

    def text(self) -> str: return self.input.text()
    def setText(self, t):  self.input.setText(t)
