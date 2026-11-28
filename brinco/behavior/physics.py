"""Física de saltos y rebotes de Brinco.

No depende de Qt: recibe rectángulos y números, devuelve la nueva posición
y los eventos ocurridos. Eso la hace fácil de entender y de testear.

Conceptos:
- areas:     las pantallas. Brinco solo puede estar DENTRO de ellas. Si dos
             monitores no están alineados, el borde del más alto es una pared.
- platforms: bordes superiores de ventanas donde puede pararse (como los
             Shimeji). Se atraviesan desde abajo y se pisan desde arriba.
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


class Platform(NamedTuple):
    left: float
    right: float
    top: float


@dataclass
class StepResult:
    x: float
    y: float
    events: List[str] = field(default_factory=list)   # "crouch", "jump", "land"
    impact: float = 0.0
    on_platform: bool = False


def nearest_area(px: float, py: float, areas: List[Rect]) -> Rect:
    """Pantalla que contiene el punto, o la más cercana."""
    def distance(a: Rect):
        dx = max(a.x - px, 0, px - a.right)
        dy = max(a.y - py, 0, py - a.bottom)
        return dx * dx + dy * dy
    return min(areas, key=distance)


def _point_inside(px, py, areas) -> bool:
    return any(a.x <= px <= a.right and a.y <= py <= a.bottom for a in areas)


def fits(x, y, w, h, areas: List[Rect]) -> bool:
    """True si las cuatro esquinas de la ventana quedan dentro de alguna pantalla."""
    return all(_point_inside(px, py, areas) for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)))


def clamp_into(x, y, w, h, areas: List[Rect]):
    """Mete la ventana en la pantalla más cercana (por si quedó en un hueco)."""
    area = nearest_area(x + w / 2, y + h / 2, areas)
    return (clamp(x, area.x, max(area.x, area.right - w)),
            clamp(y, area.y, max(area.y, area.bottom - h)))


MIN_BOUNCE_SPEED = 6     # cayendo más lento que esto, se queda quieta en vez de rebotar


def _sign(value: float) -> int:
    return 1 if value >= 0 else -1


def _furthest(start, target, allowed):
    """Lo más lejos que se puede llegar de start hacia target (búsqueda binaria, al píxel)."""
    good, bad = start, target
    for _ in range(20):
        middle = (good + bad) / 2
        if allowed(middle):
            good = middle
        else:
            bad = middle
    if allowed(round(good)):
        return float(round(good))       # justo en el borde (sin quedar flotando 1 px)
    return float(int(good)) if target > start else float(-int(-good))


class Physics:
    """Estado de movimiento de la esfera (velocidad y contadores de salto)."""

    HOME_TOLERANCE = 24   # píxeles: a esta distancia de la casita ya "llegó"

    def __init__(self):
        self.vx = 3.0
        self.vy = 0.0
        self.frames_on_floor = 0
        self.crouch_frames = 0
        self.follow_probability = 0.7
        self.standing_on: Optional[Platform] = None

    # --- Acciones externas ---------------------------------------------------
    def impulse(self, vx: float, vy: float):
        """Velocidad que le da el usuario al soltarla después de arrastrar."""
        self.vx = clamp(vx, -config.MAX_SPEED, config.MAX_SPEED)
        self.vy = clamp(vy, -config.MAX_SPEED, config.MAX_SPEED)
        self.frames_on_floor = 0
        self.crouch_frames = 0
        self.standing_on = None

    def summon(self, direction: int, energy: float):
        """Doble clic: salto fuerte hacia el cursor."""
        self.impulse(direction * (8 + random.random() * 6) * energy, -(20 + random.random() * 6) * energy)

    def drift_follow_probability(self):
        """Cada tanto cambia un poco las ganas de seguir al cursor."""
        self.follow_probability = clamp(
            self.follow_probability + (random.random() - 0.5) * 0.3,
            config.FOLLOW_MIN, config.FOLLOW_MAX)

    def at_home(self, window: Rect, home_x: float) -> bool:
        return abs(window.x + window.width / 2 - home_x) <= self.HOME_TOLERANCE and self.vy == 0

    # --- Un cuadro de simulación --------------------------------------------
    def step(self, window: Rect, areas: List[Rect], cursor_x: float,
             energy: float = 1.0, chase: bool = False, home_x: Optional[float] = None,
             platforms: List[Platform] = (), can_jump: bool = True) -> StepResult:
        """Avanza un cuadro.

        cursor_x: posición horizontal del mouse.
        chase:    True = siempre salta hacia el cursor (modo maligno / pide atención).
        home_x:   si no es None, va a la casita y se queda quieta al llegar.
        can_jump: False = solo cae y se queda en el piso (por ejemplo con el chat abierto).
        """
        x, y, w, h = window
        if not fits(x, y, w, h, areas):           # quedó en un hueco entre monitores
            x, y = clamp_into(x, y, w, h, areas)
        result = StepResult(x, y)

        support = self._support(x, y, w, h, areas, platforms)
        on_ground = support is not None and abs(self.vy) < 3
        if on_ground:
            self.vy = 0
            self.vx *= config.FLOOR_FRICTION
            if abs(self.vx) < 0.05:
                self.vx = 0
            self._think_on_ground(result, x, w, cursor_x, energy, chase, home_x, can_jump)
        else:
            self.frames_on_floor = 0
            self.crouch_frames = 0
            self.vy += config.GRAVITY
            self.vx *= config.AIR_FRICTION

        self.vx = clamp(self.vx, -config.MAX_SPEED, config.MAX_SPEED)
        self.vy = clamp(self.vy, -config.MAX_SPEED, config.MAX_SPEED)

        x = self._move_x(x, y, w, h, areas)
        y = self._move_y(result, x, y, w, h, areas, platforms)
        result.x, result.y = x, y
        result.on_platform = isinstance(self.standing_on, Platform)
        return result

    # --- Partes del paso -----------------------------------------------------
    def _support(self, x, y, w, h, areas, platforms):
        """¿Hay algo justo debajo? Devuelve "floor", una Platform o None."""
        if not fits(x, y + 1, w, h, areas):
            self.standing_on = "floor"
            return "floor"
        center = x + w / 2
        for p in platforms:
            if p.left <= center <= p.right and abs((y + h) - p.top) <= 1:
                self.standing_on = p
                return p
        self.standing_on = None
        return None

    def _think_on_ground(self, result, x, w, cursor_x, energy, chase, home_x, can_jump):
        if not can_jump:
            self.crouch_frames = 0
            return
        if home_x is not None and abs(x + w / 2 - home_x) <= self.HOME_TOLERANCE:
            self.crouch_frames = 0          # llegó a la casita: se queda quieta
            self.vx = 0
            return
        if self.crouch_frames > 0:
            self.crouch_frames -= 1
            if self.crouch_frames == 0:
                self._jump(x + w / 2, cursor_x, energy, chase, home_x)
                result.events.append("jump")
            return
        self.frames_on_floor += 1
        wait = 8 if home_x is not None else (config.IDLE_FRAMES + random.random() * 90) / energy
        if self.frames_on_floor > wait:
            self.crouch_frames = config.CROUCH_FRAMES
            result.events.append("crouch")

    def _move_x(self, x, y, w, h, areas):
        new_x = x + self.vx
        if fits(new_x, y, w, h, areas):
            return new_x
        # Choca contra una pared: avanza hasta tocarla y rebota.
        new_x = _furthest(x, new_x, lambda nx: fits(nx, y, w, h, areas))
        self.vx = -self.vx * config.BOUNCE
        return new_x

    def _move_y(self, result, x, y, w, h, areas, platforms):
        new_y = y + self.vy
        if self.vy > 0:                         # cayendo: ¿pisa una plataforma?
            center = x + w / 2
            for p in sorted(platforms, key=lambda p: p.top):
                if p.left <= center <= p.right and y + h <= p.top + 0.5 <= new_y + h:
                    return self._land(result, p.top - h, p)
        if fits(x, new_y, w, h, areas):
            return new_y
        new_y = _furthest(y, new_y, lambda ny: fits(x, ny, w, h, areas))   # justo al tocar
        if self.vy > 0:
            return self._land(result, new_y, "floor")
        self.vy = -self.vy * config.BOUNCE        # golpea el techo
        return new_y

    def _land(self, result, y, support):
        impact = abs(self.vy)
        # Rebota solo si cae con fuerza; los rebotes chicos se frenan (si no, rebota para siempre).
        self.vy = -impact * config.BOUNCE if impact > MIN_BOUNCE_SPEED else 0
        self.standing_on = support
        if impact > 5:
            result.events.append("land")
            result.impact = impact
        return y

    def _jump(self, center_x, cursor_x, energy, chase, home_x):
        if home_x is not None:
            direction, roll = _sign(home_x - center_x), 0.0      # saltitos suaves a casa
        elif chase or random.random() < self.follow_probability:
            direction, roll = _sign(cursor_x - center_x), random.random()
        else:
            direction, roll = random.choice((-1, 1)), random.random()

        if roll < 0.45:      # salto chico
            self.vy = -(9 + random.random() * 4) * energy
            self.vx = direction * (1 + random.random() * 2.5) * energy
        elif roll < 0.85:    # salto mediano
            self.vy = -(16 + random.random() * 6) * energy
            self.vx = direction * (2 + random.random() * 5.5) * energy
        else:                # salto grande
            self.vy = -(25 + random.random() * 8) * energy
            self.vx = direction * (3 + random.random() * 10) * energy
        self.frames_on_floor = 0
        self.standing_on = None
