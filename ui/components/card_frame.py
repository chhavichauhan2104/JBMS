from PyQt6.QtWidgets import QFrame
from PyQt6.QtGui import QPainter, QColor, QPainterPath, QPen
from PyQt6.QtCore import Qt


class CardFrame(QFrame):
    """Dark rounded card matching the main window design language."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        radius = 16.0
        rect_x, rect_y = 1, 1
        rect_w, rect_h = self.width() - 2, self.height() - 2

        path = QPainterPath()
        path.addRoundedRect(rect_x, rect_y, rect_w, rect_h, radius, radius)

        # Fill — dark card background
        p.fillPath(path, QColor("#1e293b"))

        # Border — subtle slate
        border_color = QColor(51, 65, 85, 128)   # rgba(51,65,85,0.5)
        pen = QPen(border_color, 1, Qt.PenStyle.SolidLine)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

        p.end()
