"""Tests del cerebro: ánimo, eventos, autonomía y presupuesto de IA."""
from datetime import datetime

from brinco.ai.budget import DAILY_LIMITS, Budget
from brinco.behavior import autonomy
from brinco.behavior.autonomy import Autonomy
from brinco.behavior.events import Event, local_reaction
from brinco.behavior.mood import Mood, PetState

NOON = datetime(2026, 11, 27, 12, 0)


# --- Ánimo -------------------------------------------------------------------
def test_expression_is_deterministic_and_follows_mood():
    assert Mood(valence=0.8).expression(60) == PetState.EUPHORIC
    assert Mood(valence=0.4).expression(80) == PetState.LOVING
    assert Mood(valence=0.0).expression(60) == PetState.HAPPY
    assert Mood(valence=-0.3).expression(60) == PetState.SAD
    assert Mood(valence=-0.7).expression(10) == PetState.ANGRY
    assert Mood(valence=0.0, boredom=0.9).expression(60) == PetState.BORED
    assert Mood(energy=0.05).expression(60) == PetState.SLEEPY
    assert Mood().expression(60, sleeping=True) == PetState.SLEEPING
    assert Mood().expression(60, desperate=True) == PetState.DESPERATE


def test_valence_returns_to_baseline_over_time():
    mood = Mood(valence=-1.0)
    mood.tick(900, affinity=80, sleeping=False, user_active=False, hour=12)
    assert mood.valence > 0          # con afinidad alta vuelve a estar bien


def test_affinity_does_not_crash_in_minutes():
    """Bug de la v1: la afinidad caía a 0 en ~3 minutos sin tocarla."""
    mood = Mood()
    for _ in range(36):              # 3 minutos
        mood.tick(5, affinity=60, sleeping=False, user_active=True, hour=12)
    assert mood.expression(60) not in (PetState.ANGRY, PetState.SAD, PetState.OBSESSIVE)


def test_boredom_grows_when_ignored_and_drops_on_interaction():
    mood = Mood()
    mood.tick(1200, affinity=60, sleeping=False, user_active=True, hour=12)
    assert mood.boredom >= 0.99
    mood.on_interaction()
    assert mood.boredom <= 0.5


def test_sleep_recovers_energy_and_night_tires_faster():
    day, night = Mood(energy=1), Mood(energy=1)
    day.tick(3600, 60, False, True, hour=14)
    night.tick(3600, 60, False, True, hour=2)
    assert night.energy < day.energy
    night.tick(900, 60, True, False, hour=2)
    assert night.energy == 1


# --- Eventos -------------------------------------------------------------------
def test_local_reactions_depend_on_event_and_affinity():
    assert local_reaction(Event.THROWN, affinity=80).emotion == PetState.EUPHORIC
    assert local_reaction(Event.THROWN, affinity=20).emotion == PetState.SURPRISED
    assert local_reaction(Event.THROWN_AGAIN, 80).emotion == PetState.ANGRY
    assert local_reaction(Event.SHAKEN, 80).emotion == PetState.VOMITING
    assert local_reaction(Event.PETTED, 50).affinity > 0
    assert local_reaction(Event.SHAKEN, 50).affinity < 0


# --- Autonomía -----------------------------------------------------------------
def make_autonomy():
    a = Autonomy(last_greeting_date=NOON.strftime("%Y-%m-%d"))
    a.last_fun_fact = 0.0
    return a


def test_sleeps_when_user_leaves_and_greets_on_return():
    a = make_autonomy()
    decisions = a.tick(1000, idle_s=400, app="", title="", mood=Mood(), when=NOON, busy=False)
    assert decisions[0].sleep is True
    assert a.tick(1500, idle_s=900, app="", title="", mood=Mood(), when=NOON, busy=False) == []
    decisions = a.tick(1700, idle_s=2, app="", title="", mood=Mood(), when=NOON, busy=False)
    assert decisions[0].sleep is False
    assert decisions[1].event == Event.RETURNED


def test_no_greeting_after_short_absence():
    a = make_autonomy()
    a.tick(1000, idle_s=300, app="", title="", mood=Mood(), when=NOON, busy=False)
    decisions = a.tick(1100, idle_s=1, app="", title="", mood=Mood(), when=NOON, busy=False)
    assert [d.event for d in decisions if d.event] == []


def test_new_day_greeting_once():
    a = Autonomy(last_greeting_date="2026-11-26")
    first = a.tick(10, 1, "", "", Mood(), NOON, False)
    assert first[0].event == Event.NEW_DAY
    assert all(d.event != Event.NEW_DAY for d in a.tick(500, 1, "", "", Mood(), NOON, False))


def test_comments_new_app_after_dwell_and_respects_gap():
    a = make_autonomy()
    a.last_fun_fact = 1e9           # sin datos curiosos en este test
    assert a.tick(0, 1, "chrome", "YouTube", Mood(), NOON, False) == []
    decisions = a.tick(autonomy.APP_DWELL_S + 1, 1, "chrome", "YouTube", Mood(), NOON, False)
    assert decisions[0].event == Event.APP_CHANGED and "chrome" in decisions[0].detail
    a.tick(100, 1, "Code", "pet.py", Mood(), NOON, False)
    assert a.tick(200, 1, "Code", "pet.py", Mood(), NOON, False) == []   # muy pronto otra vez


def test_spontaneous_speech_is_rate_limited():
    """Antes: ~50 llamadas por hora. Ahora: como mucho una cada SPEAK_GAP_S."""
    a = make_autonomy()
    bored = Mood(boredom=1.0)
    spoken = 0
    for second in range(0, 3600, 5):
        app = "app%d" % (second // 120)      # cambia de app cada 2 minutos
        for d in a.tick(second, 1, app, "", bored, NOON, False):
            spoken += bool(d.event or d.fun_fact)
    assert spoken <= 3600 // autonomy.SPEAK_GAP_S + 1


def test_late_night_warning():
    a = make_autonomy()
    late = datetime(2026, 11, 28, 2, 30)
    a.last_greeting_date = late.strftime("%Y-%m-%d")
    decisions = a.tick(10_000, 1, "", "", Mood(), late, False)
    assert decisions[0].event == Event.LATE_NIGHT


# --- Presupuesto ---------------------------------------------------------------
def test_budget_daily_limit_and_rate_limit_pause():
    budget = Budget()
    for _ in range(DAILY_LIMITS["extra"]):
        assert budget.allows("extra")
        budget.record("extra", 100)
    assert not budget.allows("extra")
    budget.rate_limited()
    assert not budget.allows("reaction")
    assert budget.allows("chat")      # el chat nunca se pausa por las reacciones
    assert "40 llamadas" in budget.summary()


def test_budget_roundtrip():
    budget = Budget()
    budget.record("chat", 1500)
    again = Budget.from_dict(budget.to_dict())
    assert again.used == {"chat": 1} and again.tokens == 1500
