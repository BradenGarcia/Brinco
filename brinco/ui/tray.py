"""Ícono de Brinco en la bandeja del sistema (al lado del reloj de Windows)."""
from PySide6.QtCore import QObject, QPointF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from brinco import config


def make_icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    gradient = QRadialGradient(QPointF(22, 18), 60)
    gradient.setColorAt(0, QColor("#ffe95c"))
    gradient.setColorAt(0.55, QColor("#f5c400"))
    gradient.setColorAt(1, QColor("#b98d00"))
    painter.setPen(Qt.NoPen)
    painter.setBrush(gradient)
    painter.drawEllipse(4, 4, 56, 56)
    painter.setBrush(QColor("#141414"))
    painter.drawEllipse(22, 22, 6, 10)
    painter.drawEllipse(36, 22, 6, 10)
    painter.end()
    return QIcon(pixmap)


class Tray(QObject):
    talk_requested = Signal()
    quiet_toggled = Signal(bool)
    find_requested = Signal()
    quit_requested = Signal()

    def __init__(self, usage_text):
        """usage_text: función que devuelve el texto de consumo de IA del día."""
        super().__init__()
        self._usage_text = usage_text
        self.icon = QSystemTrayIcon(make_icon())
        self.icon.setToolTip(config.APP_NAME)

        menu = QMenu()
        menu.addAction("Hablar con Brinco", self.talk_requested.emit)
        menu.addAction("¿Dónde está?", self.find_requested.emit)
        self.quiet_action = QAction("No molestar (no habla sola)", menu, checkable=True)
        self.quiet_action.toggled.connect(self.quiet_toggled.emit)
        menu.addAction(self.quiet_action)
        menu.addSeparator()
        self.usage_action = menu.addAction("")
        self.usage_action.setEnabled(False)
        menu.addSeparator()
        menu.addAction(f"Salir de {config.APP_NAME}", self.quit_requested.emit)
        menu.aboutToShow.connect(lambda: self.usage_action.setText(self._usage_text()))
        self.menu = menu
        self.icon.setContextMenu(menu)
        self.icon.activated.connect(self._on_activated)

    def show(self):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.icon.show()

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:   # clic izquierdo en el ícono
            self.talk_requested.emit()
