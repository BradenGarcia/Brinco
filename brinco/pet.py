"""El "cerebro" de Brinco: une física, ánimo, memoria, IA y ventana.

Cómo decide qué sentir:
1. Algo pasa (la lanzas, le escribes, vuelves a la PC...).
2. La cara reacciona AL INSTANTE con una regla fija (behavior/events.py).
3. La IA mira el contexto (cómo se siente, cuánto te quiere, qué pasó antes)
   y decide la emoción real, lo que dice y cuánto cambia su cariño.
4. Si la IA no está disponible, se usa la regla fija completa.
Entre eventos, su cara sale de su estado interno (behavior/mood.py), nunca al azar.
"""
import logging
import random
import time
from dataclasses import asdict
from datetime import datetime

from PySide6.QtCore import QObject, QRect, Qt, QTimer
from PySide6.QtGui import QCursor, QGuiApplication

from brinco import actions, ai, config
from brinco.background import run_in_background
from brinco.behavior.autonomy import Autonomy
from brinco.behavior.events import PHYSICAL, Event, Reaction, local_reaction
from brinco.behavior.mood import EMOTION_VALENCE, Mood, PetState, clamp, energy_from_affinity
from brinco.behavior.phrases import FALLBACK_FUN_FACTS, FUN_FACT_PREFIX, PhraseBag
from brinco.behavior.physics import Physics, Platform, Rect
from brinco.memory import MemoryStore
from brinco.services.weather import current_weather
from brinco.system import desktop
from brinco.ui.avatar import random_gesture
from brinco.ui.child import ChildBall
from brinco.ui.window import PetWindow

log = logging.getLogger(__name__)

REACTION_GAP_S = 6          # mínimo entre dos reacciones de la IA a eventos físicos
TALK_FACE_S = 1.4           # segundos con cara "hablando" antes de mostrar la emoción
AWAKE_IDLE_S = 60           # si no tocas la PC hace más de esto, no cuenta como "ignorarla"


def _timer(parent, interval_ms, callback, single_shot=False) -> QTimer:
    timer = QTimer(parent, interval=interval_ms, singleShot=single_shot)
    timer.timeout.connect(callback)
    return timer


def _to_rect(qrect: QRect) -> Rect:
    return Rect(qrect.x(), qrect.y(), qrect.width(), qrect.height())


def _ago(seconds: float) -> str:
    if seconds < 60:
        return f"hace {int(seconds)} s"
    return f"hace {int(seconds // 60)} min"


class Pet(QObject):
    def __init__(self, window: PetWindow, store: MemoryStore):
        super().__init__()
        self.window = window
        self.avatar = window.avatar
        self.store = store
        self.memory = store.load()
        self.mood = Mood(**{k: v for k, v in self.memory.mood.items() if k in ("valence", "energy", "boredom")})
        self.budget = ai.Budget.from_dict(self.memory.budget)
        self.autonomy = Autonomy(self.memory.last_greeting_date)
        self.physics = Physics()

        # Estado
        self.state = PetState.HAPPY
        self.sleeping = False         # durmiendo en la casita
        self.going_home = False
        self.desperate = False
        self.evil_until = 0.0
        self.chase_until = 0.0        # persigue el cursor (pide atención)
        self.quiet = False            # "no molestar": no habla por su cuenta
        self.hidden = False           # escondida porque hay algo en pantalla completa
        self.waiting_reply = False
        self.hold_until = 0.0         # hasta cuándo se mantiene una emoción de reacción
        self.pending_emotion = None
        self.ignored_seconds = 0.0    # tiempo usando la PC sin hacerle caso
        self.last_brain_tick = time.monotonic()
        self.last_ai_reaction = 0.0
        self.recent_events = []       # [(momento, texto)] para darle contexto a la IA
        self.pending_events = []      # eventos físicos que se juntan antes de consultar a la IA
        self.recent_throws = []
        self.exchanges_since_summary = 0
        self.allow_long_next = False
        self.children = []
        self.fallback_facts = PhraseBag(FALLBACK_FUN_FACTS)

        # Ventana activa (para plataformas y contexto)
        self.fg = None
        self._exact = None            # posición con decimales de la física
        self.platform = None
        self.platform_handle = None

        self._connect_window()
        self._create_timers()
        self.avatar.set_state(self.state)
        self._refresh_face()

    # ================================================================ setup
    def _connect_window(self):
        w = self.window
        w.chat_submitted.connect(self.on_chat_message)
        w.clicked.connect(self.toggle_chat)
        w.summoned.connect(self.on_summoned)
        w.tickled.connect(lambda: self.on_event(Event.TICKLED))
        w.petted.connect(lambda: self.on_event(Event.PETTED))
        w.drag_started.connect(self._on_drag_started)
        w.drag_finished.connect(lambda: setattr(self.avatar, "gaze_enabled", True))
        w.thrown.connect(self.on_thrown)
        w.quit_requested.connect(QGuiApplication.quit)

    def _create_timers(self):
        self.message_timer = _timer(self, 4000, self._on_message_timeout, True)
        self.talk_timer = _timer(self, 1000, self._after_talking, True)
        self.group_timer = _timer(self, config.EVENT_GROUP_MS, self._flush_events, True)
        _timer(self, config.TICK_MS, self.physics_tick).start()
        _timer(self, 250, self._refresh_face).start()
        _timer(self, config.DESKTOP_POLL_MS, self.desktop_tick).start()
        _timer(self, config.AUTONOMY_INTERVAL_MS, self.brain_tick).start()
        _timer(self, config.FOLLOW_DRIFT_MS, self.physics.drift_follow_probability).start()
        _timer(self, config.GESTURE_INTERVAL_MS, self.gesture_tick).start()
        _timer(self, 60_000, self.save).start()
        QTimer.singleShot(1500, self.brain_tick)

    def save(self):
        self.memory.mood = asdict(self.mood)
        self.memory.budget = self.budget.to_dict()
        self.memory.last_greeting_date = self.autonomy.last_greeting_date
        self.store.save(self.memory)

    # ========================================================= cara/estado
    def set_state(self, state: PetState):
        if state == self.state:
            return
        self.state = state
        self.avatar.set_state(state)
        if state == PetState.EVIL:          # al menos un mordisco por episodio maligno
            self.avatar.play("bite")

    @property
    def evil(self) -> bool:
        return time.monotonic() < self.evil_until

    def _base_state(self) -> PetState:
        if self.evil:
            return PetState.EVIL
        return self.mood.expression(self.memory.affinity, self.sleeping, self.desperate)

    def _refresh_face(self):
        """Vuelve a la cara de reposo cuando termina una reacción."""
        if self.waiting_reply or time.monotonic() < self.hold_until:
            return
        self.set_state(self._base_state())

    def show_emotion(self, emotion: PetState, seconds: float):
        self.set_state(emotion)
        self.hold_until = time.monotonic() + seconds

    def react(self, text, emotion: PetState, immediate: bool = False):
        """Muestra una emoción y, si hay texto, un globo de diálogo.

        Mientras empieza a hablar pone cara de "hablando" y después la emoción,
        salvo reacciones inmediatas (cosquillas, mareo...) que se ven de entrada.
        """
        if not text:
            self.show_emotion(emotion, config.EMOTION_DURATION_MS / 1000)
            return
        duration_ms = config.message_duration_ms(text)
        self.window.show_message(text, sinister=emotion == PetState.EVIL)
        self.message_timer.start(duration_ms)
        total = duration_ms / 1000 + config.EMOTION_DURATION_MS / 1000
        self.talk_timer.stop()
        if immediate or emotion == PetState.EVIL:
            self.show_emotion(emotion, total)
        else:
            self.pending_emotion = (emotion, total - TALK_FACE_S)
            self.show_emotion(PetState.TALKING, total)
            self.talk_timer.start(int(TALK_FACE_S * 1000))

    def _after_talking(self):
        if self.pending_emotion:
            emotion, seconds = self.pending_emotion
            self.pending_emotion = None
            self.show_emotion(emotion, seconds)

    def _on_message_timeout(self):
        if not self.window.chat_is_open():   # con el chat abierto, la respuesta queda visible
            self.window.hide_message()

    def say(self, text, emotion=PetState.HAPPY, spontaneous=True):
        """Habla. Si es por iniciativa propia, respeta "no molestar" y no interrumpe."""
        if spontaneous and (self.quiet or self.waiting_reply or self.hidden
                            or self.window.message.isVisible()):
            return
        self.react(text, emotion)

    # ============================================================= afinidad
    def change_affinity(self, delta: float):
        if delta:
            self.memory.affinity = clamp(self.memory.affinity + delta, 0, 100)

    def _touched(self):
        """El usuario interactuó con Brinco."""
        self.ignored_seconds = 0
        self.mood.on_interaction()
        self.desperate = False
        if self.sleeping or self.going_home:
            self.sleeping = self.going_home = False

    def _remember_event(self, text: str):
        now = time.monotonic()
        self.recent_events = [(t, e) for t, e in self.recent_events if now - t < 900][-6:] + [(now, text)]

    def context(self) -> ai.Context:
        now = time.monotonic()
        return ai.Context(
            affinity=self.memory.affinity, mood=self.mood.describe(), summary=self.memory.summary,
            facts=list(self.memory.facts), app=self.fg.app if self.fg else "",
            title=self.fg.title if self.fg else "",
            recent_events=[f"{_ago(now - t)}: tu humano {e}" for t, e in self.recent_events],
            now=datetime.now())

    # ============================================================== física
    def physics_tick(self):
        if self.hidden or self.window.is_dragging():
            return
        areas = [_to_rect(s.availableGeometry()) for s in QGuiApplication.screens()]
        if not areas:
            return
        home_x = None
        if self.going_home or self.sleeping:
            primary = QGuiApplication.primaryScreen().availableGeometry()
            home_x = primary.x() + primary.width() - config.HOME_INSET
        window = _to_rect(self.window.geometry())
        # Posición con decimales: si la ventana no se movió por otra causa, se usa la exacta
        # (si no, los movimientos de menos de 1 px se pierden y se traba).
        if self._exact and (round(self._exact[0]), round(self._exact[1])) == (window.x, window.y):
            window = Rect(self._exact[0], self._exact[1], window.width, window.height)
        result = self.physics.step(
            window, areas, QCursor.pos().x(),
            energy=energy_from_affinity(self.memory.affinity) * (0.6 + 0.4 * self.mood.energy),
            chase=self.evil or time.monotonic() < self.chase_until, home_x=home_x,
            platforms=[self.platform] if self.platform else [],
            can_jump=not self.window.chat_is_open() and not self.sleeping)
        for event in result.events:
            self.avatar.play(event)
        if self.going_home and self.physics.at_home(window, home_x):
            self.going_home, self.sleeping = False, True
        self._exact = (result.x, result.y)
        if (round(result.x), round(result.y)) != (self.window.x(), self.window.y()):
            self.window.move(round(result.x), round(result.y))

    def desktop_tick(self):
        """Mira la ventana activa: plataforma para pararse y pantalla completa."""
        if QGuiApplication.applicationState() == Qt.ApplicationActive:
            return       # el usuario está tocando a Brinco: se mantiene la ventana anterior
        fg = desktop.foreground_window()
        self.fg = fg
        self._update_fullscreen(fg)
        if fg is None or fg.maximized:
            self.platform, self.platform_handle = None, None
            return
        x, y, w, h = self._to_logical(fg.rect)
        new_platform = Platform(x, x + w, y)
        old, standing = self.platform, self.physics.standing_on
        if old and fg.handle == self.platform_handle and standing == old and new_platform != old:
            # La ventana se movió con Brinco encima: se la lleva con ella.
            dx, dy = new_platform.left - old.left, new_platform.top - old.top
            self.window.move(round(self.window.x() + dx), round(self.window.y() + dy))
            self.physics.standing_on = new_platform
        self.platform, self.platform_handle = new_platform, fg.handle

    def _to_logical(self, rect):
        """Píxeles físicos de Windows -> coordenadas de Qt (por si hay escalado de pantalla)."""
        x, y, w, h = rect
        for screen in QGuiApplication.screens():
            geo, ratio = screen.geometry(), screen.devicePixelRatio()
            if geo.x() <= x < geo.x() + geo.width() * ratio and geo.y() <= y < geo.y() + geo.height() * ratio:
                return (geo.x() + (x - geo.x()) / ratio, geo.y() + (y - geo.y()) / ratio, w / ratio, h / ratio)
        return rect

    def _update_fullscreen(self, fg):
        fullscreen = False
        if fg is not None:
            x, y, w, h = self._to_logical(fg.rect)
            screen = QGuiApplication.screenAt(self.window.geometry().center()) or QGuiApplication.primaryScreen()
            geo = screen.geometry()
            fullscreen = (x <= geo.x() and y <= geo.y() and x + w >= geo.right() and y + h >= geo.bottom())
        busy = self.window.chat_is_open() or self.window.is_dragging()
        if fullscreen and not self.hidden and not busy:
            self.hidden = True
            self.window.hide()
        elif not fullscreen and self.hidden:
            self.hidden = False
            self.window.show()

    # ======================================================= mouse/eventos
    def _on_drag_started(self):
        self.avatar.gaze_enabled = False
        self._touched()

    def toggle_chat(self):
        if self.window.chat_is_open():
            self.window.close_chat()
        else:
            self.window.open_chat()
            self._touched()

    def on_summoned(self):
        center = self.window.x() + self.window.width() / 2
        direction = 1 if QCursor.pos().x() >= center else -1
        self.physics.summon(direction, energy_from_affinity(self.memory.affinity))
        self.avatar.play("jump")
        self.on_event(Event.SUMMONED)

    def on_thrown(self, vx: float, vy: float, reversals: int):
        self.physics.impulse(vx, vy)
        if reversals >= config.REVERSALS_TO_VOMIT:
            self.on_event(Event.SHAKEN)
            return
        now = time.monotonic()
        window_s = config.THROW_WINDOW_MS / 1000
        self.recent_throws = [t for t in self.recent_throws if now - t < window_s] + [now]
        repeated = len(self.recent_throws) >= config.THROWS_TO_ANGER
        self.on_event(Event.THROWN_AGAIN if repeated else Event.THROWN)

    def on_event(self, event: Event, detail: str = ""):
        """Algo le pasó a Brinco. Cara instantánea + reacción pensada por la IA."""
        if event in PHYSICAL:
            self._touched()
            local = local_reaction(event, self.memory.affinity)
            # Cara inmediata (la de vómito se mantiene un poco aunque la IA elija otra).
            self.show_emotion(local.emotion, 1.6 if event == Event.SHAKEN else 0.9)
            self._remember_event(event.value)
            self.pending_events.append((event, detail))
            self.group_timer.start()               # junta eventos seguidos en una consulta
            return
        self._remember_event(event.value + (f" ({detail})" if detail else ""))
        self._ask_reaction(event, detail, spontaneous=True)

    def _flush_events(self):
        events, self.pending_events = self.pending_events, []
        if not events:
            return
        main_event, detail = events[-1]
        # Si se repite el mismo evento muy seguido, no se gasta IA: alcanza con la cara.
        if time.monotonic() - self.last_ai_reaction < REACTION_GAP_S and main_event not in (
                Event.SHAKEN, Event.THROWN_AGAIN):
            self._apply_reaction(local_reaction(main_event, self.memory.affinity), with_text=False)
            return
        if main_event == Event.SHAKEN and not config.GROQ_API_KEY:
            self._apply_reaction(local_reaction(main_event, self.memory.affinity))
            return
        self._ask_reaction(main_event, detail, spontaneous=False, also=[e for e, _ in events[:-1]])

    def _ask_reaction(self, event: Event, detail: str, spontaneous: bool, also=()):
        local = local_reaction(event, self.memory.affinity, detail)
        if spontaneous and (self.quiet or self.hidden):
            return
        if not config.GROQ_API_KEY or not self.budget.allows("reaction"):
            self._apply_reaction(local, spontaneous=spontaneous)
            return
        what = event.value + (f" ({detail})" if detail else "")
        if also:
            what = "; antes, ".join([what] + [e.value for e in also])
        self.last_ai_reaction = time.monotonic()
        ctx = self.context()

        def done(result):
            reaction, tokens, rate_limited = result or (None, 0, False)
            self.budget.record("reaction", tokens)
            if rate_limited:
                self.budget.rate_limited()
            self._apply_reaction(reaction or local, spontaneous=spontaneous,
                                 face=PetState.VOMITING if event == Event.SHAKEN else None)

        run_in_background(lambda: ai.react_to_event(what, ctx), done)

    def _apply_reaction(self, reaction: Reaction, spontaneous=False, with_text=True, face=None):
        """Aplica una reacción. face = cara a mostrar en vez de la emoción (ej. mareada)."""
        self.mood.feel(valence=reaction.valence)
        self.change_affinity(reaction.affinity)
        if reaction.emotion == PetState.EVIL:
            self.evil_until = time.monotonic() + config.EVIL_DURATION_MS / 1000
        if reaction.emotion == PetState.BORED:
            self.chase_until = time.monotonic() + 20      # se acerca al cursor a pedir atención
        text = reaction.text if with_text else None
        emotion = face or reaction.emotion
        if text and spontaneous:
            self.say(text, emotion)
        elif text:
            self.react(text, emotion, immediate=True)
        else:
            self.show_emotion(emotion, config.EMOTION_DURATION_MS / 1000)

    # ================================================================ chat
    def on_chat_message(self, text: str):
        if text.lower() in ("/cerrar", "/salir"):
            QGuiApplication.quit()
            return
        if self.waiting_reply:
            return
        self.waiting_reply = True
        self._touched()
        self.message_timer.stop()
        self.talk_timer.stop()
        self.window.message.hide()
        self.set_state(PetState.THINKING)

        allow_long, self.allow_long_next = self.allow_long_next, False
        history, ctx = list(self.memory.history), self.context()
        run_in_background(lambda: ai.converse(text, history, ctx, allow_long),
                          lambda reply: self._on_chat_reply(text, reply))

    def _on_chat_reply(self, text: str, reply):
        self.waiting_reply = False
        reply = reply or ai.Reply.error("Se me nubló la cabeza.")
        self.budget.record("chat", reply.tokens)
        if reply.rate_limited:
            self.budget.rate_limited()

        if reply.ok:
            for name in reply.actions:
                actions.run(name)
            if reply.search:
                actions.run(*reply.search)
            for name in reply.close:
                actions.close(name)
            if reply.reminder:
                self.memory.add_reminder(*reply.reminder)
            if reply.remember:
                self.memory.add_fact(reply.remember)
            if reply.emotion == PetState.EVIL:
                self.evil_until = time.monotonic() + config.EVIL_DURATION_MS / 1000
            self.change_affinity(reply.affinity)
            self.mood.feel(valence=EMOTION_VALENCE.get(reply.emotion, 0) * 0.6)
            self.memory.add_to_history("user", text)
            self.memory.add_to_history("assistant", reply.text)
            self.allow_long_next = reply.wants_to_extend
            self.exchanges_since_summary += 1
            if self.exchanges_since_summary >= config.EXCHANGES_PER_SUMMARY:
                self.exchanges_since_summary = 0
                self._update_long_term_memory()
            if reply.weather_city:
                self._tell_weather(reply.weather_city, reply.emotion)
        self.save()
        self.react(reply.text, reply.emotion)

    def _tell_weather(self, city, emotion):
        def done(text):
            if text:
                self.memory.add_to_history("assistant", text)
                self.react(text, emotion)
        run_in_background(lambda: current_weather(city), done)

    def _update_long_term_memory(self):
        if not self.budget.allows("extra"):
            return
        summary, facts, history = self.memory.summary, list(self.memory.facts), list(self.memory.history)

        def done(result):
            if result:
                self.memory.summary, self.memory.facts, tokens = result
                self.budget.record("extra", tokens)
                self.save()

        run_in_background(lambda: ai.summarize(summary, facts, history), done)

    # ============================================================ autonomía
    def brain_tick(self):
        now = time.monotonic()
        seconds, self.last_brain_tick = now - self.last_brain_tick, now
        idle = desktop.user_idle_seconds()
        user_active = idle < AWAKE_IDLE_S
        self.mood.tick(seconds, self.memory.affinity, self.sleeping, user_active, datetime.now().hour)

        # Ignorada mientras usas la PC: baja un poco la afinidad y, mucho después, se desespera.
        if user_active and not self.sleeping and not self.window.chat_is_open():
            self.ignored_seconds += seconds
            if self.ignored_seconds > 600:
                self.change_affinity(-config.AFFINITY_DECAY_PER_HOUR * seconds / 3600)
            if self.ignored_seconds >= config.DESPERATE_AFTER_MIN * 60 and not self.desperate:
                self.desperate = True
                self.say("¡Hace casi una hora que no me haces caso!", PetState.DESPERATE)

        self._check_reminders()

        # Siesta si está muy cansada y no la estás usando.
        if self.mood.energy < 0.1 and idle > 60 and not self.sleeping:
            self.going_home = True
        elif self.sleeping and self.mood.energy >= 0.95 and user_active and not self.autonomy.away:
            self.sleeping = False

        fg = self.fg
        busy = self.waiting_reply or self.window.chat_is_open() or self.window.is_dragging()
        for decision in self.autonomy.tick(now, idle, fg.app if fg else "", fg.title if fg else "",
                                           self.mood, datetime.now(), busy):
            if decision.sleep is True:
                self.going_home = True
            elif decision.sleep is False:
                self.going_home = self.sleeping = False
                self.show_emotion(PetState.SURPRISED, 1.2)
            if decision.event:
                self.on_event(decision.event, decision.detail)
            if decision.fun_fact:
                self._share_fun_fact()
            if decision.child:
                self._spawn_child()

    def _check_reminders(self):
        due = self.memory.pop_due_reminders()
        if due:
            self.save()
            self.say("Recordatorio: " + " · ".join(r.text for r in due), PetState.SURPRISED, spontaneous=False)

    def _share_fun_fact(self):
        if self.quiet:
            return
        if self.memory.fun_facts:
            fact = self.memory.fun_facts.pop(0)
            self.memory.used_fun_facts = (self.memory.used_fun_facts + [fact])[-30:]
            self.say(FUN_FACT_PREFIX + fact, PetState.HAPPY)
            return
        if not config.GROQ_API_KEY or not self.budget.allows("extra"):
            self.say(FUN_FACT_PREFIX + self.fallback_facts.draw(), PetState.HAPPY)
            return
        avoid = list(self.memory.used_fun_facts)

        def done(result):
            facts, tokens = result or ([], 0)
            self.budget.record("extra", tokens)
            self.memory.fun_facts = facts
            if facts:
                self._share_fun_fact()
            else:
                self.say(FUN_FACT_PREFIX + self.fallback_facts.draw(), PetState.HAPPY)

        run_in_background(lambda: ai.fun_facts(avoid), done)

    def _spawn_child(self):
        if self.hidden:
            return
        child = ChildBall(self.window.x(), self.window.y())
        child.destroyed.connect(lambda: self.children.remove(child) if child in self.children else None)
        self.children.append(child)
        child.show()

    def gesture_tick(self):
        if self.sleeping or self.window.chat_is_open() or self.window.is_dragging() or self.hidden:
            return
        if random.random() < (0.6 if self.state == PetState.EVIL else 0.04):
            self.avatar.play("bite")
        elif self.state in (PetState.HAPPY, PetState.BORED, PetState.LOVING) and random.random() < 0.2:
            self.avatar.play(random_gesture())

    # ================================================================ bandeja
    def set_quiet(self, quiet: bool):
        self.quiet = quiet

    def bring_to_cursor(self):
        """"¿Dónde está?": aparece cerca del mouse y salta."""
        if self.hidden:
            self.hidden = False
            self.window.show()
        cursor = QCursor.pos()
        self.window.move(cursor.x() - self.window.width() // 2, cursor.y() - self.window.height() - 40)
        self.physics.impulse(0, -8)
        self.on_event(Event.SUMMONED)

    def usage_text(self) -> str:
        return self.budget.summary()
