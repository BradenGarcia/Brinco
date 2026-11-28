"""Física de saltos y rebotes de Brinco.

No depende de Qt: recibe rectángulos y números, devuelve la nueva posición
y los eventos ocurridos. Eso la hace fácil de entender y de testear.
"""
import random
from dataclasses import dataclass, field
from typing import List, NamedTuple, Optional

from brinco import config
from brinco.behavior.mood import clamp


class Rect(NamedTuple):
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height


@dataclass
class StepResult:
    x: float
    y: float
    events: List[str] = field(default_factory=list)   # "crouch", "jump", "land"
    impact: float = 0.0


def nearest_area(px: float, py: float, areas: List[Rect]) -> Rect:
    """Área de trabajo (pantalla) que contiene el punto, o la más cercana."""
    def distance(a: Rect):
        dx = max(a.x - px, 0, px - a.right)
        dy = max(a.y - py, 0, py - a.bottom)
        return dx * dx + dy * dy
    return min(areas, key=distance)


def _sign(value: float) -> int:
    return 1 if value >= 0 else -1


class Physics:
    """Estado de movimiento de la esfera (velocidad y contadores de salto)."""

    def __init__(self):
        self.vx = 3.0
        self.vy = 0.0
        self.frames_on_floor = 0
        self.crouch_frames = 0
        self.follow_probability = 0.7

    # --- Acciones externas ---------------------------------------------------
    def impulse(self, vx: float, vy: float):
        """Velocidad que le da el usuario al soltarla después de arrastrar."""
        self.vx = clamp(vx, -config.MAX_SPEED, config.MAX_SPEED)
        self.vy = clamp(vy, -config.MAX_SPEED, config.MAX_SPEED)
        self.frames_on_floor = 0
        self.crouch_frames = 0

    def summon(self, direction: int, energy: float):
        """Doble clic: salto fuerte hacia el cursor."""
        self.vy = -(20 + random.random() * 6) * energy
        self.vx = direction * (8 + random.random() * 6) * energy
        self.frames_on_floor = 0
        self.crouch_frames = 0

    def drift_follow_probability(self):
        """Cada tanto cambia un poco las ganas de seguir al cursor."""
        self.follow_probability = clamp(
            self.follow_probability + (random.random() - 0.5) * 0.3,
            config.FOLLOW_MIN, config.FOLLOW_MAX)

    # --- Un cuadro de simulación --------------------------------------------
    def step(self, window: Rect, areas: List[Rect], cursor_x: float,
             energy: float = 1.0, evil: bool = False,
             home_x: Optional[float] = None) -> StepResult:
        """Avanza un cuadro.

        window:   posición y tamaño actual de la ventana.
        areas:    áreas de trabajo de todas las pantallas.
        cursor_x: posición horizontal del mouse.
        home_x:   si no es None, Brinco está volviendo a su casita.
        """
        result = StepResult(window.x, window.y)
        x, y, w, h = window
        min_x = min(a.x for a in areas)
        max_x = max(a.right for a in areas)

        area = nearest_area(x + w / 2, y + h / 2, areas)
        floor = area.bottom - h
        on_floor = y >= floor - 1 and abs(self.vy) < 3

        if on_floor:
            self.vy = 0
            self.vx *= config.FLOOR_FRICTION
            if self.crouch_frames > 0:
                self.crouch_frames -= 1
                if self.crouch_frames == 0:
                    self._jump(x + w / 2, cursor_x, energy, evil, home_x)
                    result.events.append("jump")
            else:
                self.frames_on_floor += 1
                wait = 6 if home_x is not None else (config.IDLE_FRAMES + random.random() * 90) / energy
                if self.frames_on_floor > wait:
                    self.crouch_frames = config.CROUCH_FRAMES
                    result.events.append("crouch")
        else:
            self.frames_on_floor = 0
            self.vy += config.GRAVITY
            self.vx *= config.AIR_FRICTION

        self.vx = clamp(self.vx, -config.MAX_SPEED, config.MAX_SPEED)
        self.vy = clamp(self.vy, -config.MAX_SPEED, config.MAX_SPEED)
        new_x = x + self.vx
        new_y = y + self.vy

        # Piso y techo se recalculan en la nueva posición (puede haber cambiado de monitor).
        area = nearest_area(new_x + w / 2, new_y + h / 2, areas)
        floor, ceiling = area.bottom - h, area.y

        if new_x <= min_x:
            new_x, self.vx = min_x, -self.vx * config.BOUNCE
        if new_x + w >= max_x:
            new_x, self.vx = max_x - w, -self.vx * config.BOUNCE
        if new_y <= ceiling:
            new_y, self.vy = ceiling, -self.vy * config.BOUNCE
        if new_y >= floor:
            impact = abs(self.vy)
            new_y, self.vy = floor, -self.vy * config.BOUNCE
            if impact > 5:
                result.events.append("land")
                result.impact = impact

        result.x, result.y = new_x, new_y
        return result

    def _jump(self, center_x, cursor_x, energy, evil, home_x):
        if home_x is not None:
            direction, roll = _sign(home_x - center_x), 0.0      # saltitos suaves a casa
        elif evil or random.random() < self.follow_probability:
            direction, roll = _sign(cursor_x - center_x), random.random()
        else:
            direction, roll = random.choice((-1, 1)), random.random()

        if roll < 0.45:      # salto chico
            self.vy = -(9 + random.random() * 4) * energy
            self.vx = direction * random.random() * 3.5 * energy
        elif roll < 0.85:    # salto mediano
            self.vy = -(16 + random.random() * 6) * energy
            self.vx = direction * random.random() * 7.5 * energy
        else:                # salto grande
            self.vy = -(25 + random.random() * 8) * energy
            self.vx = direction * random.random() * 13 * energy
        self.frames_on_floor = 0
