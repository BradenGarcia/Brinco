"""El "hijito": una mini esfera decorativa que aparece, rebota y se va."""
import math
import random
import time

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPainter, QRadialGradient
from PySide6.QtWidgets import QWidget

from brinco import config

SIZE = 50
HOP = 14   # altura del saltito en píxeles


class ChildBall(QWidget):
    def __init__(self, near_x: int, near_y: int):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(SIZE, SIZE + HOP)
        self.move(int(near_x + (random.random() - 0.5) * 160), int(near_y + 20 - HOP))
        self._start = time.monotonic()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(config.TICK_MS)
        QTimer.singleShot(config.CHILD_LIFETIME_MS, self.close)

    def paintEvent(self, _event):
        phase = ((time.monotonic() - self._start) % 1.2) / 1.2      # sube 0,6 s y baja 0,6 s
        lift = HOP * (0.5 - 0.5 * math.cos(2 * math.pi * phase))
        radius = SIZE / 2
        center = QPointF(radius, HOP + radius - lift)

        gradient = QRadialGradient(QPointF(center.x() - radius * 0.34, center.y() - radius * 0.44), SIZE)
        gradient.setColorAt(0, QColor("#ffe95c"))
        gradient.setColorAt(0.55, QColor("#f5c400"))
        gradient.setColorAt(1, QColor("#b98d00"))
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(gradient))
        painter.drawEllipse(center, radius, radius)
        painter.end()
