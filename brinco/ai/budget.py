"""Presupuesto de IA: cuántas llamadas puede hacer Brinco por día.

Groq gratis da ~1000 pedidos diarios por modelo. Brinco reparte el trabajo
entre dos modelos y se pone topes propios bastante más bajos, así nunca se
queda sin poder contestarte el chat.

Tipos de llamada:
    chat      -> cuando le escribís (prioridad máxima)
    reaction  -> reacciones a eventos (la lanzás, volvés a la PC...)
    extra     -> datos curiosos, resumen de memoria
"""
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Dict

DAILY_LIMITS = {"chat": 600, "reaction": 150, "extra": 40}
HOURLY_REACTIONS = 30
COOLDOWN_AFTER_429_S = 10 * 60


@dataclass
class Budget:
    day: str = ""
    used: Dict[str, int] = field(default_factory=dict)
    tokens: int = 0
    paused_until: float = 0.0
    _recent_reactions: list = field(default_factory=list)

    def _roll_day(self):
        today = date.today().isoformat()
        if self.day != today:
            self.day, self.used, self.tokens = today, {}, 0

    def allows(self, kind: str) -> bool:
        self._roll_day()
        if kind != "chat" and time.time() < self.paused_until:
            return False
        if self.used.get(kind, 0) >= DAILY_LIMITS[kind]:
            return False
        if kind == "reaction":
            hour_ago = time.time() - 3600
            self._recent_reactions = [t for t in self._recent_reactions if t > hour_ago]
            return len(self._recent_reactions) < HOURLY_REACTIONS
        return True

    def record(self, kind: str, tokens: int = 0):
        self._roll_day()
        self.used[kind] = self.used.get(kind, 0) + 1
        self.tokens += tokens
        if kind == "reaction":
            self._recent_reactions.append(time.time())

    def rate_limited(self):
        """Groq respondió 429: se pausan las llamadas no esenciales un rato."""
        self.paused_until = time.time() + COOLDOWN_AFTER_429_S

    def summary(self) -> str:
        self._roll_day()
        total = sum(self.used.values())
        return f"IA hoy: {total} llamadas, {self.tokens:,} tokens".replace(",", ".")

    def to_dict(self) -> dict:
        return {"day": self.day, "used": dict(self.used), "tokens": self.tokens}

    @classmethod
    def from_dict(cls, data) -> "Budget":
        data = data if isinstance(data, dict) else {}
        used = data.get("used") if isinstance(data.get("used"), dict) else {}
        return cls(day=str(data.get("day") or ""),
                   used={k: int(v) for k, v in used.items() if isinstance(v, (int, float))},
                   tokens=int(data.get("tokens") or 0))
