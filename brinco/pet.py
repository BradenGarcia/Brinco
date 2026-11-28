"""El "cerebro" de Brinco: une física, ánimo, memoria, IA y ventana.

Recibe eventos de la ventana (clics, arrastres, mensajes de chat), decide
cómo reaccionar y le dice a la ventana qué mostrar.
"""
import logging
import random
import time

from PySide6.QtCore import QObject, QRect, QTimer
from PySide6.QtGui import QCursor, QGuiApplication

from brinco import actions, ai, config
from brinco.background import run_in_background
from brinco.behavior import autonomy
from brinco.behavior.mood import EMOTION_WEIGHT, PetState, base_state, clamp, energy_from_affinity
from brinco.behavior.phrases import (ANGRY_MESSAGE, DESPERATE_MESSAGE, FALLBACK_FUN_FACTS, FUN_FACT_PREFIX,
                                     SAD_MESSAGE, SURPRISE_PHRASES, TICKLE_PHRASES, VOMIT_MESSAGE, PhraseBag)
from brinco.behavior.physics import Physics, Rect
from brinco.memory import MemoryStore
from brinco.system.active_window import active_app_name
from brinco.ui.avatar import random_gesture
from brinco.ui.child import ChildBall
from brinco.ui.window import PetWindow

log = logging.getLogger(__name__)

# Estados durante los cuales no se cambia la cara automáticamente.
BUSY_STATES = (PetState.THINKING, PetState.TALKING, PetState.EVIL)
NO_GESTURE_STATES = (PetState.THINKING, PetState.TALKING, PetState.VOMITING, PetState.ANGRY)


def _timer(parent, interval_ms, callback, single_shot=False) -> QTimer:
    timer = QTimer(parent, interval=interval_ms, singleShot=single_shot)
    timer.timeout.connect(callback)
    return timer


def _to_rect(qrect: QRect) -> Rect:
    return Rect(qrect.x(), qrect.y(), qrect.width(), qrect.height())


class Pet(QObject):
    def __init__(self, window: PetWindow, store: MemoryStore):
        super().__init__()
        self.window = window
        self.avatar = window.avatar
        self.store = store
        self.memory = store.load()
        self.physics = Physics()

        # Estado del personaje
        self.state = PetState.HAPPY
        self.at_home = False          # "casita": durmiendo en la esquina
        self.desperate = False
        self.evil = False
        self.waiting_reply = False    # esperando respuesta del chat
        self.ai_busy = False          # cualquier llamada a la IA en curso
        self.last_interaction = time.monotonic()
        self.sad_notice_sent = False
        self.desperate_notice_sent = False

        # Charla
        self.history = []
        self.allow_long_next = False
        self.exchanges_since_summary = 0
        self.recent_facts = []
        self.recent_throws = []
        self.children = []

        self.surprise_phrases = PhraseBag(SURPRISE_PHRASES)
        self.fallback_facts = PhraseBag(FALLBACK_FUN_FACTS)

        self._connect_window()
        self._create_timers()
        self.avatar.set_state(self.state)
        self._refresh_mood()

    # ------------------------------------------------------------------ setup
    def _connect_window(self):
        w = self.window
        w.chat_submitted.connect(self.on_chat_message)
        w.clicked.connect(self.toggle_chat)
        w.summoned.connect(self.on_summoned)
        w.tickled.connect(self.on_tickled)
        w.drag_started.connect(lambda: setattr(self.avatar, "gaze_enabled", False))
        w.drag_finished.connect(lambda: setattr(self.avatar, "gaze_enabled", True))
        w.thrown.connect(self.on_thrown)
        w.quit_requested.connect(QGuiApplication.quit)

    def _create_timers(self):
        self.message_timer = _timer(self, config.MESSAGE_DURATION_MS, self._on_message_timeout, True)
        self.emotion_timer = _timer(self, config.EMOTION_DURATION_MS, self._refresh_mood, True)
        self.evil_timer = _timer(self, config.EVIL_DURATION_MS, lambda: setattr(self, "evil", False), True)
        self._pending_emotion = None

        _timer(self, config.TICK_MS, self.physics_tick).start()
        _timer(self, config.INACTIVITY_CHECK_MS, self.inactivity_tick).start()
        _timer(self, config.INACTIVITY_CHECK_MS, self._refresh_mood_if_idle).start()
        _timer(self, config.AUTONOMY_INTERVAL_MS, self.autonomy_tick).start()
        _timer(self, config.FOLLOW_DRIFT_MS, self.physics.drift_follow_probability).start()
        _timer(self, config.GESTURE_INTERVAL_MS, self.gesture_tick).start()
        QTimer.singleShot(500, self.autonomy_tick)

    # ------------------------------------------------------------ estado/cara
    def set_state(self, state: PetState):
        if state == self.state:
            return
        self.state = state
        self.avatar.set_state(state)
        if state == PetState.EVIL:          # al menos un mordisco por episodio maligno
            self.avatar.play("bite")

    def _base_state(self) -> PetState:
        return base_state(self.memory.affinity, self.at_home, self.desperate)

    def _refresh_mood(self):
        self.set_state(self._base_state())

    def _refresh_mood_if_idle(self):
        if self.state not in BUSY_STATES and not self.emotion_timer.isActive():
            self._refresh_mood()

    def react(self, text: str, emotion: PetState, immediate: bool = False):
        """Muestra un mensaje y luego la emoción un ratito.

        Mientras se lee el mensaje la cara "habla", salvo reacciones inmediatas
        (cosquillas, enojo...) o el modo maligno, que se ven desde el principio.
        """
        show_now = immediate or emotion == PetState.EVIL
        self.window.show_message(text, sinister=emotion == PetState.EVIL)
        self.emotion_timer.stop()
        self.set_state(emotion if show_now else PetState.TALKING)
        self._pending_emotion = emotion
        self.message_timer.start()

    def _on_message_timeout(self):
        if self.window.chat_is_open():
            self.window.message.hide()
        else:
            self.window.hide_message()
        self.set_state(self._pending_emotion or self._base_state())
        self.emotion_timer.start()

    def say_proactively(self, text: str, emotion: PetState = PetState.HAPPY):
        """Mensajes por iniciativa propia: no interrumpen si estás chateando."""
        if text and not self.window.chat_is_open() and not self.waiting_reply:
            self.react(text, emotion)

    # -------------------------------------------------------------- afinidad
    def adjust_affinity(self, delta: float):
        self.memory.affinity = clamp(self.memory.affinity + delta, 0, 100)
        self.store.save(self.memory)

    def mark_interaction(self, delta: float = 0):
        self.last_interaction = time.monotonic()
        self.sad_notice_sent = self.desperate_notice_sent = False
        changed = self.at_home or self.desperate
        self.at_home = self.desperate = False
        if delta:
            self.adjust_affinity(delta)
        if changed:
            self._refresh_mood()

    def activate_evil(self):
        self.at_home = False
        self.evil = True
        self.evil_timer.start()

    # ---------------------------------------------------------------- física
    def physics_tick(self):
        if self.window.is_dragging() or self.window.chat_is_open():
            return
        areas = [_to_rect(s.availableGeometry()) for s in QGuiApplication.screens()]
        if not areas:
            return
        home_x = None
        if self.at_home:
            primary = QGuiApplication.primaryScreen().availableGeometry()
            home_x = primary.x() + primary.width() - config.HOME_INSET
        result = self.physics.step(
            _to_rect(self.window.geometry()), areas, QCursor.pos().x(),
            energy=energy_from_affinity(self.memory.affinity), evil=self.evil, home_x=home_x)
        for event in result.events:
            self.avatar.play(event)
        self.window.move(round(result.x), round(result.y))

    # ----------------------------------------------------- eventos del mouse
    def toggle_chat(self):
        if self.window.chat_is_open():
            self.window.close_chat()
            self._refresh_mood()
        else:
            self.window.open_chat()
            self.mark_interaction(4)

    def on_summoned(self):
        center = self.window.x() + self.window.width() / 2
        direction = 1 if QCursor.pos().x() >= center else -1
        self.physics.summon(direction, energy_from_affinity(self.memory.affinity))
        self.avatar.play("jump")
        self.mark_interaction()

    def on_tickled(self):
        self.mark_interaction(6)
        self.react(random.choice(TICKLE_PHRASES), PetState.EUPHORIC, immediate=True)

    def on_thrown(self, vx: float, vy: float, reversals: int):
        self.physics.impulse(vx, vy)
        if reversals >= config.REVERSALS_TO_VOMIT:
            self.mark_interaction(-16)
            self.react(VOMIT_MESSAGE, PetState.VOMITING, immediate=True)
            return

        now = time.monotonic()
        window_s = config.THROW_WINDOW_MS / 1000
        self.recent_throws = [t for t in self.recent_throws if now - t < window_s] + [now]
        if reversals >= config.REVERSALS_TO_ANGER or len(self.recent_throws) >= config.THROWS_TO_ANGER:
            self.recent_throws = []
            self.mark_interaction(-8)
            self.react(ANGRY_MESSAGE, PetState.ANGRY, immediate=True)
            return
        self.mark_interaction(3)

    # ------------------------------------------------------------------ chat
    def on_chat_message(self, text: str):
        if text.lower() == "/cerrar":
            QGuiApplication.quit()
            return
        if self.waiting_reply:
            return
        self.waiting_reply = self.ai_busy = True
        self.mark_interaction()
        self.message_timer.stop()
        self.emotion_timer.stop()
        self.window.message.hide()
        self.set_state(PetState.THINKING)

        allow_long, self.allow_long_next = self.allow_long_next, False
        history = list(self.history)
        memory = self.memory

        def ask():
            return ai.converse(text, history, round(memory.affinity), memory.summary, memory.facts,
                               active_app_name(), allow_long=allow_long)

        run_in_background(ask, lambda reply: self._on_chat_reply(text, reply))

    def _on_chat_reply(self, text: str, reply):
        self.waiting_reply = self.ai_busy = False
        if reply is None:
            reply = ai.Reply.error("Se me nubló la cabeza.")
        self._apply_reply_actions(reply)
        if reply.reminder:
            self.memory.add_reminder(*reply.reminder)

        if reply.ok:
            if reply.emotion == PetState.EVIL:
                self.activate_evil()
            self.adjust_affinity(3 + EMOTION_WEIGHT.get(reply.emotion, 0))
            self.history = (self.history + [{"role": "user", "content": text},
                                            {"role": "assistant", "content": reply.text}])[-config.CHAT_HISTORY_SIZE:]
            self.allow_long_next = reply.wants_to_extend
            self.exchanges_since_summary += 1
            if self.exchanges_since_summary >= config.EXCHANGES_PER_SUMMARY:
                self.exchanges_since_summary = 0
                self._update_long_term_memory()

        self.store.save(self.memory)
        self.react(reply.text, reply.emotion)

    def _apply_reply_actions(self, reply):
        for name in reply.actions:
            actions.run(name)
        if reply.search:
            actions.run(*reply.search)
        for name in reply.close:
            actions.close(name)

    def _update_long_term_memory(self):
        summary, facts, history = self.memory.summary, list(self.memory.facts), list(self.history)

        def done(result):
            if result:
                self.memory.summary, self.memory.facts = result
                self.store.save(self.memory)

        run_in_background(lambda: ai.summarize(summary, facts, history), done)

    # ------------------------------------------------------------ autonomía
    def autonomy_tick(self):
        if self.ai_busy:
            return
        due = self.memory.pop_due_reminders()
        if due:
            self.store.save(self.memory)
            self.say_proactively("Recordatorio: " + " · ".join(r.text for r in due))
            return

        self._maybe_surprise()
        if autonomy.should_speak(self.memory.affinity, self.desperate):
            self._speak_on_own_initiative()

    def _maybe_surprise(self):
        surprise = autonomy.roll_surprise(self.evil)
        emotion = PetState.EVIL if self.evil else PetState.HAPPY
        if surprise == "phrase":
            self.say_proactively(self.surprise_phrases.draw(), emotion)
        elif surprise == "child":
            self._spawn_child()
        elif surprise == "fact":
            avoid = list(self.recent_facts)
            run_in_background(lambda: ai.fun_fact(avoid), lambda fact: self._on_fun_fact(fact, emotion))

    def _on_fun_fact(self, fact, emotion):
        if fact:
            self.recent_facts = (self.recent_facts + [fact])[-8:]
        else:
            fact = self.fallback_facts.draw()
        self.say_proactively(FUN_FACT_PREFIX + fact, emotion)

    def _spawn_child(self):
        child = ChildBall(self.window.x(), self.window.y())
        child.destroyed.connect(lambda: self.children.remove(child) if child in self.children else None)
        self.children.append(child)
        child.show()

    def _speak_on_own_initiative(self):
        self.ai_busy = True
        memory = self.memory

        def ask():
            return ai.converse("", [], round(memory.affinity), memory.summary, memory.facts,
                               active_app_name(), autonomous=True)

        def done(reply):
            self.ai_busy = False
            if not reply or not reply.ok:
                return
            if reply.emotion == PetState.EVIL:
                self.activate_evil()
            self._apply_reply_actions(reply)
            self.adjust_affinity(EMOTION_WEIGHT.get(reply.emotion, 0))
            self.say_proactively(reply.text, reply.emotion)

        run_in_background(ask, done)

    def inactivity_tick(self):
        idle_ms = (time.monotonic() - self.last_interaction) * 1000
        if idle_ms > config.AFFINITY_DECAY_AFTER_S * 1000:
            self.adjust_affinity(config.AFFINITY_DECAY)

        if idle_ms > config.DESPERATE_AFTER_MS and not self.desperate:
            self.at_home, self.desperate = False, True
            self._refresh_mood()
        elif config.HOME_AFTER_MS < idle_ms <= config.DESPERATE_AFTER_MS and not self.at_home:
            self.at_home = True
            self._refresh_mood()

        if idle_ms > config.SAD_AFTER_MS and not self.sad_notice_sent and not self.ai_busy:
            self.sad_notice_sent = True
            self.say_proactively(SAD_MESSAGE, PetState.SAD)
        if idle_ms > config.DESPERATE_AFTER_MS and not self.desperate_notice_sent and not self.ai_busy:
            self.desperate_notice_sent = True
            self.say_proactively(DESPERATE_MESSAGE, PetState.SAD)

    def gesture_tick(self):
        if self.at_home or self.desperate or self.window.chat_is_open() or self.window.is_dragging():
            return
        if random.random() < autonomy.bite_probability(self.state == PetState.EVIL):
            self.avatar.play("bite")
        elif self.state not in NO_GESTURE_STATES and random.random() < autonomy.GESTURE_PROBABILITY:
            self.avatar.play(random_gesture())
