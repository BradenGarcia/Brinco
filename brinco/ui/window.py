"""Ventana flotante de Brinco: transparente, sin bordes y siempre encima.

Contiene el personaje, el globo de mensaje y la caja de chat. Interpreta el
mouse (clic, doble clic, cosquillas, arrastre y lanzamiento) y avisa a
pet.py con señales de alto nivel; no decide cómo reacciona el personaje.
"""
import time

from PySide6.QtCore import QPoint, QPointF, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QLabel, QLayout, QLineEdit, QMenu, QVBoxLayout, QWidget

from brinco import config
from brinco.system import hotkey
from brinco.ui.avatar import AvatarWidget

STYLE = """
QLabel#message {
    background: rgba(16, 15, 8, 242);
    border: 1px solid rgba(245, 196, 0, 140);
    border-radius: 6px;
    color: #f5c400;
    padding: 9px 13px;
    font: 12px "Courier New";
}
QLabel#message[sinister="true"] {
    color: #ff6b6b;
    border-color: rgba(255, 60, 60, 153);
    background: rgba(14, 6, 6, 245);
}
QLineEdit#input {
    background: rgba(10, 9, 5, 242);
    border: 1px solid rgba(245, 196, 0, 102);
    border-radius: 4px;
    color: #f5c400;
    padding: 7px 10px;
    font: 12px "Courier New";
}
QLineEdit#input:focus { border-color: rgba(245, 196, 0, 230); }
"""

MOVE_THRESHOLD = 5   # píxeles: menos que esto cuenta como clic, no como arrastre


class PetWindow(QWidget):
    # Señales hacia pet.py
    chat_submitted = Signal(str)
    clicked = Signal()            # clic simple (abrir/cerrar chat)
    summoned = Signal()           # doble clic
    tickled = Signal()            # mantener apretado sin mover
    petted = Signal()             # pasar el mouse suavemente por encima (caricias)
    drag_started = Signal()
    drag_finished = Signal()
    thrown = Signal(float, float, int)   # velocidad x, velocidad y, cambios de dirección
    quit_requested = Signal()

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(config.APP_NAME)
        self.setStyleSheet(STYLE)

        self.message = QLabel(objectName="message", wordWrap=True, alignment=Qt.AlignCenter)
        self.message.hide()
        self.input = QLineEdit(objectName="input", placeholderText="escribile algo...")
        self.input.setFixedWidth(190)
        self.input.hide()
        self.input.returnPressed.connect(self._on_return)
        self.avatar = AvatarWidget(self)

        layout = QVBoxLayout(self)
        layout.setSizeConstraint(QLayout.SetNoConstraint)   # el tamaño lo decide set_expanded()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addStretch()
        layout.addWidget(self.message, alignment=Qt.AlignHCenter)
        layout.addWidget(self.input, alignment=Qt.AlignHCenter)
        layout.addWidget(self.avatar, alignment=Qt.AlignHCenter)

        self._wire_mouse()
        self.resize(*config.WINDOW_CLOSED)

    # --- Posición y tamaño ---------------------------------------------------
    def place_initially(self):
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.move(area.center().x(), area.bottom() - self.height())

    def set_expanded(self, expanded: bool):
        """Agranda/achica la ventana manteniendo al personaje en el mismo lugar."""
        width, height = config.WINDOW_OPEN if expanded else config.WINDOW_CLOSED
        if expanded:   # mensajes largos: crece lo necesario para que entre el texto
            height = max(height, self.layout().totalHeightForWidth(width))
        if (width, height) == (self.width(), self.height()):
            return
        bottom_center = QPoint(self.x() + self.width() // 2, self.y() + self.height())
        area = self._area_at(bottom_center)
        x = min(max(bottom_center.x() - width // 2, area.left()), area.right() - width + 1)
        y = min(max(bottom_center.y() - height, area.top()), area.bottom() - height + 1)
        self.setGeometry(x, y, width, height)

    def _area_at(self, point: QPoint) -> QRect:
        screen = QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    # --- Globo de mensaje y chat --------------------------------------------
    def show_message(self, text: str, sinister: bool = False):
        self.message.setText(text)
        self.message.setProperty("sinister", sinister)
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        # Ancho natural del texto (máx. 250 px) y alto según las líneas que ocupe.
        padding = 2 * 13 + 2
        width = min(250, self.message.fontMetrics().horizontalAdvance(text) + padding + 4)
        self.message.setFixedWidth(width)
        self.message.setFixedHeight(self.message.heightForWidth(width))
        self.message.show()
        self.set_expanded(True)

    def hide_message(self):
        self.message.hide()
        if not self.input.isVisible():
            self.set_expanded(False)

    def open_chat(self):
        self.input.show()
        self.set_expanded(True)
        self.activateWindow()
        self.input.setFocus()

    def close_chat(self):
        self.input.hide()
        self.message.hide()
        self.set_expanded(False)

    def chat_is_open(self) -> bool:
        return self.input.isVisible()

    def _on_return(self):
        text = self.input.text().strip()
        self.input.clear()
        if text:
            self.chat_submitted.emit(text)

    # --- Mouse: clic, doble clic, cosquillas y arrastre ----------------------
    def _wire_mouse(self):
        self._dragging = False
        self._grab_offset = QPointF()
        self._press_pos = QPointF()
        self._samples = []           # (tiempo, posición) para calcular la velocidad
        self._last_sign = 0
        self._reversals = 0
        self._tickled = False
        self._skip_next_release = False

        self._click_timer = QTimer(self, singleShot=True, interval=config.CLICK_DEBOUNCE_MS)
        self._click_timer.timeout.connect(self.clicked.emit)
        self._tickle_timer = QTimer(self, singleShot=True, interval=config.TICKLE_HOLD_MS)
        self._tickle_timer.timeout.connect(self._on_tickle)

        self.avatar.pressed.connect(self._on_press)
        self.avatar.moved.connect(self._on_move)
        self.avatar.released.connect(self._on_release)
        self.avatar.double_clicked.connect(self._on_double_click)
        self.avatar.context_menu.connect(self._show_menu)
        self.avatar.hovered.connect(self._on_hover)
        self._pet_distance = 0.0
        self._last_hover = None

    def _on_press(self, pos: QPointF):
        self._dragging = True
        self._grab_offset = pos - QPointF(self.pos())
        self._press_pos = pos
        self._samples = [(time.monotonic(), pos)]
        self._last_sign = 0
        self._reversals = 0
        self._tickled = False
        self._tickle_timer.start()
        self.drag_started.emit()

    def _on_move(self, pos: QPointF):
        if not self._dragging:
            return
        if self._distance_from_press(pos) >= MOVE_THRESHOLD:
            self._tickle_timer.stop()

        dx = pos.x() - self._samples[-1][1].x()
        if abs(dx) >= 2:            # ignora temblores mínimos del mouse
            sign = 1 if dx > 0 else -1
            if self._last_sign and sign != self._last_sign:
                self._reversals += 1
            self._last_sign = sign

        now = time.monotonic()
        self._samples = [(t, p) for t, p in self._samples if now - t < 0.08] + [(now, pos)]
        self.move((pos - self._grab_offset).toPoint())

    def _on_release(self, pos: QPointF):
        if not self._dragging:
            return
        self._dragging = False
        self._tickle_timer.stop()
        self.drag_finished.emit()

        if self._skip_next_release:        # segundo soltar de un doble clic
            self._skip_next_release = False
            return
        if self._tickled:
            return
        if self._distance_from_press(pos) < MOVE_THRESHOLD:
            self._click_timer.start()      # espera por si es un doble clic
            return
        if self.chat_is_open():
            return
        vx, vy = self._throw_velocity()
        self.thrown.emit(vx, vy, self._reversals)

    def _on_hover(self, pos: QPointF):
        """Suma el recorrido del mouse sobre Brinco; si es suficiente, cuenta como caricia."""
        now = time.monotonic()
        if self._last_hover is None or now - self._last_hover[0] > 0.6:
            self._pet_distance = 0.0          # se cortó la caricia: empieza de nuevo
        else:
            step = abs(pos.x() - self._last_hover[1].x()) + abs(pos.y() - self._last_hover[1].y())
            if step < 40:                      # movimientos suaves, no pasar de largo
                self._pet_distance += step
        self._last_hover = (now, pos)
        if self._pet_distance >= config.PET_DISTANCE:
            self._pet_distance = 0.0
            self.petted.emit()

    def _on_double_click(self):
        self._click_timer.stop()
        self._skip_next_release = True
        self.summoned.emit()

    def _on_tickle(self):
        self._tickled = True
        self.tickled.emit()

    def _distance_from_press(self, pos: QPointF) -> float:
        return abs(pos.x() - self._press_pos.x()) + abs(pos.y() - self._press_pos.y())

    def _throw_velocity(self):
        """Velocidad en píxeles por cuadro (16 ms) según los últimos ~80 ms de movimiento."""
        (t0, p0), (t1, p1) = self._samples[0], self._samples[-1]
        elapsed = max(t1 - t0, 0.001)
        frame = config.TICK_MS / 1000
        return (p1.x() - p0.x()) / elapsed * frame, (p1.y() - p0.y()) / elapsed * frame

    def is_dragging(self) -> bool:
        return self._dragging

    # --- Menú y atajo global -------------------------------------------------
    def _show_menu(self, pos: QPointF):
        menu = QMenu(self)
        menu.addAction(f"Salir de {config.APP_NAME}", self.quit_requested.emit)
        menu.exec(pos.toPoint())

    def register_hotkey(self):
        hotkey.register_quit_hotkey(int(self.winId()))

    def nativeEvent(self, event_type, message):
        if hotkey.is_quit_hotkey(event_type, message):
            self.quit_requested.emit()
            return True, 0
        return super().nativeEvent(event_type, message)

    def closeEvent(self, event):
        hotkey.unregister_quit_hotkey(int(self.winId()))
        super().closeEvent(event)
