"""Frases fijas de Brinco y una "bolsa" para no repetirlas seguido."""
import random

SURPRISE_PHRASES = [
    "¡Bu! ¿Te asusté?",
    "Te estaba mirando.",
    "No te vayas.",
    "¿Te olvidaste de mí?",
    "Sigo acá.",
    "¿Qué estás haciendo?",
    "Che, hola.",
    "Sisi, sigo despierta.",
    "¿Me extrañaste?",
    "Aburrida por acá.",
    "Contame algo.",
    "¿Todo bien?",
    "Psst. Acá estoy.",
    "No hagas de cuenta que no me ves.",
    "Hoy estoy inquieta.",
]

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

TICKLE_PHRASES = ["¡Jajaja, pará!", "¡Cosquillas no!", "¡Jeje, basta!", "¡Ahí no!"]

SAD_MESSAGE = "Hace rato que no me hablás. Te extraño."
DESPERATE_MESSAGE = "¡¿Dónde estás?! Hace mucho que no me hablás."
VOMIT_MESSAGE = "¡Buaj! Me hiciste mal…"
ANGRY_MESSAGE = "¡Basta de zarandearme!"
FUN_FACT_PREFIX = "Te traje algo: "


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
