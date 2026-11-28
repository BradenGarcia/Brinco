"""Widget que dibuja a Brinco y anima su cuerpo.

Solo se ocupa de *cómo se ve*. Las decisiones (qué emoción mostrar, cuándo
saltar) las toma pet.py. Los clics se reenvían como señales.
"""
import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QCursor, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from brinco import config
from brinco.behavior.mood import PetState
from brinco.ui.faces import FACES, Eye, FaceStyle, Mouth

INK = QColor("#141414")
BOTTOM_MARGIN = 2   # píxeles entre la esfera y el piso/ventana donde está parada

# Duración (segundos) de las animaciones cortas.
DURATIONS = {"jump": 0.26, "land": 0.34, "look": 0.6, "stretch": 0.6, "bite": 0.4}


def keyframes(progress, frames, ease=True):
    """Interpola entre fotogramas clave. frames = [(posición 0-1, (valores...)), ...]."""
    progress = max(0.0, min(1.0, progress))
    for (p0, v0), (p1, v1) in zip(frames, frames[1:]):
        if progress <= p1:
            f = 0.0 if p1 == p0 else (progress - p0) / (p1 - p0)
            if ease:
                f = 0.5 - 0.5 * math.cos(math.pi * f)
            return tuple(a + (b - a) * f for a, b in zip(v0, v1))
    return frames[-1][1]


def adjust_color(hex_color, saturation=1.0, brightness=1.0) -> QColor:
    color = QColor(hex_color)
    h, s, v, a = color.getHsvF()
    return QColor.fromHsvF(max(h, 0), min(1, s * saturation), min(1, v * brightness), a)


class AvatarWidget(QWidget):
    # Señales "crudas" del mouse (en coordenadas globales de pantalla).
    pressed = Signal(QPointF)
    moved = Signal(QPointF)
    released = Signal(QPointF)
    double_clicked = Signal()
    context_menu = Signal(QPointF)
    hovered = Signal(QPointF)      # el mouse pasa por encima sin apretar (caricias)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(*config.WINDOW_CLOSED)
        self.setCursor(Qt.OpenHandCursor)
        self.setMouseTracking(True)
        self.state = PetState.HAPPY
        self.gaze_enabled = True
        self._state_since = time.monotonic()
        self._animations = {}          # nombre -> momento de inicio
        self._crouch_since = None
        self._bite_direction = 1
        self._look = [0.0, 0.0]        # desvío suave de la mirada hacia el cursor
        self._start = time.monotonic()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_frame)
        self._timer.start(config.TICK_MS)

    # --- API pública ---------------------------------------------------------
    def set_state(self, state: PetState):
        if state != self.state:
            self.state = state
            self._state_since = time.monotonic()
            self.update()

    def play(self, name: str):
        """Reproduce una animación corta: crouch, jump, land, look, stretch, bite."""
        now = time.monotonic()
        if name == "crouch":
            self._crouch_since = now
            return
        if name == "jump":
            self._crouch_since = None
        if name == "bite":
            cursor = self.mapFromGlobal(QCursor.pos())
            self._bite_direction = 1 if cursor.x() >= self.width() / 2 else -1
        self._animations[name] = now

    def sphere_center(self) -> QPointF:
        radius = config.AVATAR_SIZE / 2
        return QPointF(self.width() / 2, self.height() - BOTTOM_MARGIN - radius)

    # --- Mouse ---------------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setCursor(Qt.ClosedHandCursor)
            self.pressed.emit(event.globalPosition())
        elif event.button() == Qt.RightButton:
            self.context_menu.emit(event.globalPosition())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.moved.emit(event.globalPosition())
        elif not event.buttons():
            self.hovered.emit(event.globalPosition())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setCursor(Qt.OpenHandCursor)
            self.released.emit(event.globalPosition())

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit()

    # --- Animación -----------------------------------------------------------
    def _on_frame(self):
        now = time.monotonic()
        self._animations = {n: s for n, s in self._animations.items() if now - s < DURATIONS[n]}
        self._update_gaze()
        self.update()

    def _update_gaze(self):
        target = (0.0, 0.0)
        if self.gaze_enabled:
            center = self.sphere_center()
            cursor = self.mapFromGlobal(QCursor.pos())
            dx, dy = cursor.x() - center.x(), cursor.y() - center.y()
            distance = math.hypot(dx, dy)
            if 0 < distance < 35:
                target = (dx / distance * 4, dy / distance * 4)
        self._look[0] += (target[0] - self._look[0]) * 0.18
        self._look[1] += (target[1] - self._look[1]) * 0.18

    def _progress(self, name):
        start = self._animations.get(name)
        return None if start is None else (time.monotonic() - start) / DURATIONS[name]

    def _body_transform(self, face: FaceStyle, t: float):
        """Escala (sx, sy), rotación y desplazamiento del cuerpo en este instante."""
        sx = sy = 1.0
        rotation, dx, dy = 0.0, 0.0, 0.0

        if self._crouch_since is not None:
            k = min(1.0, (time.monotonic() - self._crouch_since) / 0.19)
            sx, sy = 1 + 0.18 * k, 1 - 0.2 * k
        p = self._progress("jump")
        if p is not None:
            sx, sy = keyframes(p, [(0, (1.15, 0.82)), (0.4, (0.82, 1.24)), (1, (1, 1))])
        p = self._progress("land")
        if p is not None:
            sx, sy = keyframes(p, [(0, (1.4, 0.62)), (0.4, (0.9, 1.14)), (0.7, (1.05, 0.96)), (1, (1, 1))])
        p = self._progress("stretch")
        if p is not None:
            gx, gy = keyframes(p, [(0, (1, 1)), (0.5, (0.94, 1.12)), (1, (1, 1))])
            sx, sy = sx * gx, sy * gy

        since_state = time.monotonic() - self._state_since
        if face.shake == "angry":
            (rotation,) = keyframes((t % 0.28) / 0.28, [(0, (0,)), (0.25, (-4,)), (0.75, (4,)), (1, (0,))])
        elif face.shake == "desperate":
            rotation, dx = keyframes((t % 0.14) / 0.14,
                                     [(0, (0, 0)), (0.25, (-7, -2)), (0.75, (7, 2)), (1, (0, 0))])
        elif face.shake == "vomit" and since_state < 1.5:   # 3 arcadas de 0,5 s
            vx, vy, ty = keyframes((since_state % 0.5) / 0.5,
                                   [(0, (1, 1, 0)), (0.5, (1.1, 0.85, 4)), (1, (1, 1, 0))])
            sx, sy, dy = sx * vx, sy * vy, ty
        return sx, sy, rotation, dx, dy

    # --- Dibujo --------------------------------------------------------------
    def paintEvent(self, _event):
        face = FACES.get(self.state, FACES[PetState.HAPPY])
        t = time.monotonic() - self._start
        radius = config.AVATAR_SIZE / 2
        center = self.sphere_center()

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 1) Movimientos de todo el personaje: glitch, mordisco o respiración.
        painter.translate(center)
        bite = self._progress("bite")
        if face.shake == "glitch":
            offsets = [(-4, 2), (4, -3), (-3, -2), (2, 3)]
            painter.translate(*offsets[int(t / 0.035) % 4])
        elif bite is not None:
            (lunge,) = keyframes(bite, [(0, (0,)), (0.4, (10,)), (1, (0,))])
            painter.translate(lunge * self._bite_direction, 0)
        else:
            breath = 1 + 0.015 * (1 - math.cos(2 * math.pi * t / 3.5))
            painter.scale(breath, breath)

        # 2) Cuerpo (con origen en la base de la esfera para el squash-and-stretch).
        painter.save()
        sx, sy, rotation, dx, dy = self._body_transform(face, t)
        painter.translate(dx, radius + dy)
        painter.rotate(rotation)
        painter.scale(sx, sy)
        painter.translate(0, -radius)
        self._draw_body(painter, face, radius, t)
        painter.restore()

        if face.thinking_bubble:
            self._draw_thinking_bubble(painter, radius, t)
        painter.end()

    def _draw_body(self, painter, face: FaceStyle, radius, t):
        light, mid, dark = (adjust_color(c, face.saturation, face.brightness) for c in face.colors)
        focus = QPointF(-radius + 0.33 * 2 * radius, -radius + 0.28 * 2 * radius)
        gradient = QRadialGradient(focus, radius * 1.96)
        gradient.setColorAt(0, light)
        gradient.setColorAt(0.55, mid)
        gradient.setColorAt(1, dark)

        circle = QPainterPath()
        circle.addEllipse(QPointF(0, 0), radius, radius)
        painter.fillPath(circle, QBrush(gradient))
        painter.save()
        painter.setClipPath(circle)

        if face.glow:   # latido rojo desde el borde
            pulse = 0.5 - 0.5 * math.cos(2 * math.pi * t / 1.7)
            glow = QRadialGradient(QPointF(0, 0), radius)
            glow.setColorAt(0.55, QColor(200, 40, 40, 0))
            glow.setColorAt(1, QColor(200, 40, 40, int(140 * pulse)))
            painter.fillPath(circle, QBrush(glow))

        self._draw_face(painter, face, mid)
        painter.restore()

    def _draw_face(self, painter, face: FaceStyle, body_color):
        look_dx = 0.0
        p = self._progress("look")
        if p is not None:
            (look_dx,) = keyframes(p, [(0, (0,)), (0.5, (-4,)), (1, (0,))])

        mouth = self._current_mouth(face)
        eye = face.eye
        total_height = eye.height + face.gap + mouth.height
        cx = self._look[0] + look_dx
        top = -total_height / 2 + face.face_dy + self._look[1]

        eye_y = top + eye.height / 2
        eye_offset = 11 / 2 + eye.width / 2          # 11 px entre ojos
        blink = max(eye.lid, self._blink_amount() if face.blinks else 0.0)
        if face.blush:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 120, 120, 120))
            for side in (-1, 1):
                painter.drawEllipse(QPointF(cx + side * (eye_offset + 6), eye_y + eye.height / 2 + 4), 5, 3)
        for side in (-1, 1):
            self._draw_eye(painter, QPointF(cx + side * eye_offset, eye_y), eye,
                           tilt=eye.tilt * (1 if side < 0 else -1), blink=blink, lid_color=body_color)
        self._draw_mouth(painter, QRectF(cx - mouth.width / 2, top + eye.height + face.gap,
                                         mouth.width, mouth.height), mouth)

    def _current_mouth(self, face: FaceStyle) -> Mouth:
        bite = self._progress("bite")
        if bite is not None:
            w, h = keyframes(bite, [(0, (22, 10)), (0.4, (30, 22)), (1, (22, 10))])
            return Mouth("open", w, h)
        if face.talking:
            phase = (time.monotonic() % 0.3) / 0.3
            return Mouth("smile", 22, 10) if phase < 0.5 else Mouth("open", 17, 15)
        return face.mouth

    def _blink_amount(self) -> float:
        """0 = ojo abierto, 1 = cerrado. Parpadea cada 5 segundos."""
        phase = ((time.monotonic() - self._start) % 5) / 5
        if 0.95 <= phase < 0.97:
            return (phase - 0.95) / 0.02
        if 0.97 <= phase < 1.0:
            return 1 - (phase - 0.97) / 0.03
        return 0.0

    def _draw_eye(self, painter, center: QPointF, eye: Eye, tilt, blink, lid_color):
        painter.save()
        painter.translate(center)
        painter.rotate(tilt)
        w, h = eye.width, eye.height
        rect = QRectF(-w / 2, -h / 2, w, h)
        painter.setPen(Qt.NoPen)
        painter.setBrush(INK)

        if eye.shape == "closed":
            painter.setPen(QPen(INK, 2, Qt.SolidLine, Qt.RoundCap))
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(QRectF(-w / 2, -h, w, 2 * h), 200 * 16, 140 * 16)
        elif eye.shape == "dome":            # ojitos felices "^ ^"
            path = QPainterPath()
            path.moveTo(-w / 2, h / 2)
            path.arcTo(QRectF(-w / 2, -h / 2, w, 2 * h), 180, -180)
            path.closeSubpath()
            painter.drawPath(path)
        elif eye.shape == "rounded":
            painter.drawRoundedRect(rect, eye.radius, eye.radius)
        else:
            painter.drawEllipse(rect)

        if blink > 0:                        # el párpado baja desde arriba
            painter.setBrush(lid_color)
            painter.drawRect(QRectF(-w / 2 - 1, -h / 2 - 1, w + 2, (h + 1) * blink))
        painter.restore()

    def _draw_mouth(self, painter, rect: QRectF, mouth: Mouth):
        painter.save()
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        if mouth.kind in ("smile", "frown"):
            painter.setPen(QPen(INK, 2, Qt.SolidLine, Qt.RoundCap))
            painter.setBrush(Qt.NoBrush)
            if mouth.kind == "smile":
                painter.drawArc(QRectF(x, y - h, w, 2 * h), 180 * 16, 180 * 16)
            else:
                painter.drawArc(QRectF(x, y, w, 2 * h), 0, 180 * 16)
        elif mouth.kind == "bar":
            painter.setPen(Qt.NoPen)
            painter.setBrush(INK)
            painter.drawRoundedRect(rect, 1, 1)
        elif mouth.kind == "dot":
            painter.setPen(Qt.NoPen)
            painter.setBrush(INK)
            painter.drawEllipse(rect)
        else:   # open / fangs: arriba recta, abajo redondeada
            path = QPainterPath()
            split = y + h * 0.3
            path.moveTo(x, y)
            path.lineTo(x + w, y)
            path.lineTo(x + w, split)
            path.arcTo(QRectF(x, split - (y + h - split), w, 2 * (y + h - split)), 0, -180)
            path.closeSubpath()
            painter.fillPath(path, INK)
            painter.setClipPath(path)
            painter.setPen(Qt.NoPen)
            if mouth.tongue:
                painter.setBrush(QColor("#e8a2a2"))
                painter.drawEllipse(QRectF(x + w * 0.2, y + h * 0.72, w * 0.6, h * 0.5))
            if mouth.kind == "fangs":
                painter.setBrush(QColor("#f2f2f2"))
                painter.drawRect(QRectF(x, y, w, 5))
                painter.drawRect(QRectF(x, y + h - 4, w, 4))
                painter.setBrush(QColor("#0a0a0a"))
                tooth_x = x + 4
                while tooth_x < x + w:
                    painter.drawRect(QRectF(tooth_x, y, 1, h))
                    tooth_x += 5
        painter.restore()

    def _draw_thinking_bubble(self, painter, radius, t):
        bubble = QRectF(radius + 7 - 33, radius + 4 - 13, 33, 13)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 250, 220, 245))
        painter.drawRoundedRect(bubble, 6.5, 6.5)
        for i in range(3):
            phase = ((t - i * 0.2) % 1.2) / 1.2
            lift, alpha = keyframes(phase, [(0, (0, 0.4)), (0.3, (-2, 1)), (0.6, (0, 0.4)), (1, (0, 0.4))])
            color = QColor("#7a6100")
            color.setAlphaF(alpha)
            painter.setBrush(color)
            painter.drawEllipse(QRectF(bubble.x() + 8 + i * 7, bubble.center().y() - 1.5 + lift, 3, 3))


def random_gesture() -> str:
    return random.choice(["look", "stretch"])
