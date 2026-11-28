"""Frases fijas de respaldo (cuando no hay IA) y una "bolsa" para no repetirlas seguido."""
import random

FALLBACK_FUN_FACTS = [
    "los pulpos tienen tres corazones.",
    "la miel nunca se echa a perder.",
    "un día en Venus dura más que un año en Venus.",
    "los flamencos nacen grises, no rosas.",
    "las nutrias duermen tomadas de la mano.",
    "hay más árboles en la Tierra que estrellas en la Vía Láctea.",
    "los caracoles pueden dormir hasta tres años.",
    "el sonido no viaja en el espacio.",
    "las jirafas duermen menos de dos horas por día.",
    'un grupo de flamencos se llama "flamboyance".',
]

FUN_FACT_PREFIX = "Dato curioso: "


class PhraseBag:
    """Saca frases al azar sin repetir hasta agotar la lista."""

    def __init__(self, phrases):
        self._phrases = list(phrases)
        self._bag = []

    def draw(self) -> str:
        if not self._bag:
            self._bag = self._phrases.copy()
            random.shuffle(self._bag)
        return self._bag.pop()
