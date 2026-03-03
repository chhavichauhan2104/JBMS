from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QColor, QRadialGradient, QBrush


class GradientBackground(QWidget):
    """Mesh gradient background widget — pastel blue palette."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor("#aecbeb"))
        blobs = [
            (0.0, 0.0, "#c5d8f0", 0.60),
            (0.5, 0.0, "#b8d4ee", 0.55),
            (1.0, 0.0, "#93b8e0", 0.55),
            (0.0, 1.0, "#9fc3e8", 0.55),
            (0.5, 1.0, "#c2d9f2", 0.55),
            (1.0, 1.0, "#87b2dc", 0.60),
        ]
        for cx_r, cy_r, color, r_r in blobs:
            cx, cy = cx_r * w, cy_r * h
            radius = max(w, h) * r_r
            grad = QRadialGradient(cx, cy, radius)
            c = QColor(color); c.setAlphaF(0.80)
            t = QColor(color); t.setAlphaF(0.0)
            grad.setColorAt(0, c); grad.setColorAt(1, t)
            p.setBrush(QBrush(grad))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(int(cx - radius), int(cy - radius),
                          int(radius * 2), int(radius * 2))
        p.end()
