"""Decide CUÁNDO Brinco hace algo por su cuenta (se evalúa cada 10 segundos)."""
import random
from typing import Optional


def initiative_probability(affinity: float, desperate: bool) -> float:
    """Probabilidad de hablar por iniciativa propia en este chequeo."""
    base = 0.28 if affinity < 30 else 0.14
    return min(base * 2, 0.9) if desperate else base


def should_speak(affinity: float, desperate: bool) -> bool:
    return random.random() < initiative_probability(affinity, desperate)


def roll_surprise(evil: bool) -> Optional[str]:
    """Devuelve "phrase", "child", "fact" o None. En modo maligno pasa 2,5x más."""
    boost = 2.5 if evil else 1.0
    roll = random.random()
    if roll < 0.08 * boost:
        return "phrase"
    if roll < 0.12 * boost:
        return "child"
    if roll < 0.20 * boost:
        return "fact"
    return None


def bite_probability(evil: bool) -> float:
    return 0.6 if evil else 0.05


GESTURE_PROBABILITY = 0.15
