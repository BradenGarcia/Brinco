"""Memoria persistente de Brinco: afinidad, ánimo, charla, hechos y recordatorios.

Se guarda como JSON en %APPDATA%/Brinco/memory.json.
"""
import json
import logging
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List

from brinco import config

log = logging.getLogger(__name__)


def now_ms() -> int:
    return int(time.time() * 1000)


@dataclass
class Reminder:
    text: str
    due_ms: int
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_ms: int = field(default_factory=now_ms)


@dataclass
class Memory:
    affinity: float = config.AFFINITY_DEFAULT
    summary: str = ""
    facts: List[str] = field(default_factory=list)
    reminders: List[Reminder] = field(default_factory=list)
    history: List[dict] = field(default_factory=list)       # últimos mensajes del chat
    mood: Dict[str, float] = field(default_factory=dict)    # valence, energy, boredom
    fun_facts: List[str] = field(default_factory=list)      # datos curiosos ya descargados
    used_fun_facts: List[str] = field(default_factory=list)
    budget: Dict = field(default_factory=dict)              # uso de IA del día
    last_greeting_date: str = ""

    # --- Hechos y charla -----------------------------------------------------
    def add_fact(self, fact: str):
        """Guarda un dato del usuario (sin repetir; los más viejos se olvidan)."""
        fact = fact.strip()
        if fact and fact.lower() not in (f.lower() for f in self.facts):
            self.facts = (self.facts + [fact])[-config.MAX_FACTS:]

    def add_to_history(self, role: str, content: str):
        self.history = (self.history + [{"role": role, "content": content}])[-config.CHAT_HISTORY_SIZE:]

    # --- Recordatorios -------------------------------------------------------
    def add_reminder(self, text: str, minutes: int) -> Reminder:
        reminder = Reminder(text=text, due_ms=now_ms() + minutes * 60_000)
        self.reminders.append(reminder)
        return reminder

    def pop_due_reminders(self, at_ms: int = None) -> List[Reminder]:
        """Saca y devuelve los recordatorios que ya vencieron."""
        at_ms = now_ms() if at_ms is None else at_ms
        due = [r for r in self.reminders if r.due_ms <= at_ms]
        self.reminders = [r for r in self.reminders if r.due_ms > at_ms]
        return due

    # --- Conversión a/desde JSON --------------------------------------------
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data) -> "Memory":
        """Crea una Memory tolerando datos incompletos o corruptos."""
        data = data if isinstance(data, dict) else {}
        affinity = data.get("affinity", config.AFFINITY_DEFAULT)
        if not isinstance(affinity, (int, float)):
            affinity = config.AFFINITY_DEFAULT
        reminders = []
        for r in data.get("reminders") or []:
            if isinstance(r, dict) and isinstance(r.get("text"), str) and isinstance(r.get("due_ms"), (int, float)):
                reminders.append(Reminder(text=r["text"], due_ms=int(r["due_ms"]),
                                          id=str(r.get("id") or uuid.uuid4()),
                                          created_ms=int(r.get("created_ms") or now_ms())))
        def strings(key):
            value = data.get(key)
            return [x for x in value if isinstance(x, str)] if isinstance(value, list) else []

        history = [m for m in data.get("history") or [] if isinstance(m, dict)
                   and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
        mood = data.get("mood") if isinstance(data.get("mood"), dict) else {}
        return cls(
            affinity=max(0.0, min(100.0, float(affinity))),
            summary=data.get("summary") if isinstance(data.get("summary"), str) else "",
            facts=strings("facts")[-config.MAX_FACTS:],
            reminders=reminders,
            history=history[-config.CHAT_HISTORY_SIZE:],
            mood={k: float(v) for k, v in mood.items() if isinstance(v, (int, float))},
            fun_facts=strings("fun_facts"),
            used_fun_facts=strings("used_fun_facts")[-30:],
            budget=data.get("budget") if isinstance(data.get("budget"), dict) else {},
            last_greeting_date=str(data.get("last_greeting_date") or ""),
        )

    @classmethod
    def from_legacy_dict(cls, data) -> "Memory":
        """Convierte la memoria de la versión Electron (claves en español)."""
        data = data if isinstance(data, dict) else {}
        return cls.from_dict({
            "affinity": data.get("afinidad"),
            "summary": data.get("resumen"),
            "facts": data.get("hechos"),
            "reminders": [
                {"text": r.get("texto"), "due_ms": r.get("dispararEnMs"),
                 "id": r.get("id"), "created_ms": r.get("creadoEnMs")}
                for r in data.get("recordatorios") or [] if isinstance(r, dict)
            ],
        })


class MemoryStore:
    """Lee y escribe la memoria en disco."""

    def __init__(self, path: Path = config.MEMORY_FILE, legacy_path: Path = config.LEGACY_MEMORY_FILE):
        self.path = Path(path)
        self.legacy_path = Path(legacy_path) if legacy_path else None

    def load(self) -> Memory:
        try:
            return Memory.from_dict(json.loads(self.path.read_text(encoding="utf-8")))
        except FileNotFoundError:
            return self._load_legacy()
        except (OSError, ValueError) as error:
            log.error("Memoria ilegible, se empieza de cero: %s", error)
            return Memory()

    def save(self, memory: Memory):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(memory.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)   # escritura atómica: nunca queda un archivo a medias
        except OSError as error:
            log.error("No se pudo guardar la memoria: %s", error)

    def _load_legacy(self) -> Memory:
        if self.legacy_path and self.legacy_path.exists():
            try:
                memory = Memory.from_legacy_dict(json.loads(self.legacy_path.read_text(encoding="utf-8")))
                log.info("Memoria importada de la versión anterior.")
                self.save(memory)
                return memory
            except (OSError, ValueError):
                pass
        return Memory()
