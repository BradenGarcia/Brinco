"""Decide CUÁNDO Brinco hace algo por su cuenta.

Antes hablaba sola al azar cada 10 segundos (~50 llamadas a la IA por hora).
Ahora reacciona a cosas que pasan de verdad, con tiempos mínimos entre una
cosa y otra:

- Te vas de la PC          -> se va a dormir a su casita (sin IA).
- Volvés                   -> te saluda.
- Primer uso del día       -> buen día.
- Muy tarde a la noche     -> te manda a dormir (una vez por noche).
- Cambiás de aplicación    -> a veces comenta lo que estás haciendo.
- La ignorás mucho rato    -> pide atención.
- Cada tanto               -> un dato curioso (de una lista ya descargada).
"""
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from brinco.behavior.events import Event
from brinco.behavior.mood import Mood

AWAY_AFTER_S = 5 * 60          # sin teclado ni mouse -> está ausente
GREET_IF_AWAY_S = 10 * 60      # ausencia mínima para saludar al volver
SPEAK_GAP_S = 4 * 60           # mínimo entre dos cosas dichas por iniciativa propia
APP_DWELL_S = 45               # tiempo en una app antes de comentarla
APP_COMMENT_GAP_S = 15 * 60
BORED_GAP_S = 15 * 60
FUN_FACT_GAP_S = 30 * 60
CHILD_GAP_S = 25 * 60

# Apps que no vale la pena comentar.
BORING_APPS = {"explorer", "searchhost", "shellexperiencehost", "startmenuexperiencehost",
               "applicationframehost", "lockapp", "taskmgr", "python", "pythonw"}


@dataclass
class Decision:
    sleep: Optional[bool] = None          # True = dormir, False = despertar
    event: Optional[Event] = None         # algo que merece una reacción (IA)
    detail: str = ""                      # contexto del evento (ej. app y título)
    fun_fact: bool = False
    child: bool = False


class Autonomy:
    def __init__(self, last_greeting_date: str = ""):
        self.away = False
        self.away_since = 0.0
        self.last_spoke = -1e9
        self.last_app_comment = -1e9
        self.last_bored = -1e9
        self.last_fun_fact = 0.0
        self.last_child = -1e9
        self.current_app = ""
        self.app_since = 0.0
        self.app_commented = True
        self.last_greeting_date = last_greeting_date
        self.late_night_warned = ""

    def can_speak(self, now: float) -> bool:
        return now - self.last_spoke >= SPEAK_GAP_S

    def spoke(self, now: float):
        self.last_spoke = now

    def tick(self, now: float, idle_s: float, app: str, title: str, mood: Mood,
             when: datetime, busy: bool) -> List[Decision]:
        """Se llama cada pocos segundos. busy = chat abierto o esperando a la IA."""
        decisions: List[Decision] = []

        # 1) Presencia del usuario: dormir / despertar.
        if not self.away and idle_s >= AWAY_AFTER_S:
            self.away, self.away_since = True, now - idle_s
            decisions.append(Decision(sleep=True))
            return decisions
        if self.away:
            if idle_s >= AWAY_AFTER_S:
                return decisions
            self.away = False
            decisions.append(Decision(sleep=False))
            if now - self.away_since >= GREET_IF_AWAY_S and self.can_speak(now):
                self.spoke(now)
                decisions.append(Decision(event=Event.RETURNED,
                                          detail=f"estuvo {int((now - self.away_since) / 60)} minutos afuera"))
            return decisions

        self._track_app(now, app)
        if busy:
            return decisions

        # 2) Momentos del día (una vez por día / noche).
        today = when.strftime("%Y-%m-%d")
        if self.last_greeting_date != today and 6 <= when.hour < 23:
            self.last_greeting_date = today
            self.spoke(now)
            return decisions + [Decision(event=Event.NEW_DAY, detail=f"son las {when:%H:%M}")]
        if 0 <= when.hour < 5 and self.late_night_warned != today and self.can_speak(now):
            self.late_night_warned = today
            self.spoke(now)
            return decisions + [Decision(event=Event.LATE_NIGHT, detail=f"son las {when:%H:%M}")]

        # 3) Lo que estás haciendo.
        if (not self.app_commented and now - self.app_since >= APP_DWELL_S
                and now - self.last_app_comment >= APP_COMMENT_GAP_S and self.can_speak(now)):
            self.app_commented = True
            self.last_app_comment = now
            self.spoke(now)
            return decisions + [Decision(event=Event.APP_CHANGED, detail=f"{app}: {title[:80]}")]

        # 4) Te extraña.
        if mood.boredom >= 0.7 and now - self.last_bored >= BORED_GAP_S and self.can_speak(now):
            self.last_bored = now
            self.spoke(now)
            return decisions + [Decision(event=Event.BORED)]

        # 5) Pequeños regalos.
        if now - self.last_fun_fact >= FUN_FACT_GAP_S and self.can_speak(now):
            self.last_fun_fact = now
            self.spoke(now)
            return decisions + [Decision(fun_fact=True)]
        if mood.valence >= 0.5 and now - self.last_child >= CHILD_GAP_S:
            self.last_child = now
            decisions.append(Decision(child=True))
        return decisions

    def _track_app(self, now, app):
        if app and app != self.current_app:
            self.current_app = app
            self.app_since = now
            self.app_commented = app.lower() in BORING_APPS
