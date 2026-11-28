"""Cosas que le pasan a Brinco y cómo reacciona si la IA no está disponible.

Normalmente la IA decide la emoción y la frase de cada evento (ai/assistant.py
react_to_event). Estas reglas fijas son el respaldo: sin internet, sin clave o
sin presupuesto de IA, Brinco igual reacciona con sentido (nunca al azar).
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from brinco.behavior.mood import PetState


class Event(str, Enum):
    THROWN = "te lanzó por la pantalla"
    THROWN_AGAIN = "te lanzó varias veces seguidas sin parar (ya estás mareada y harta de volar)"
    SHAKEN = "te sacudió fuerte de un lado a otro (quedaste mareada, con náuseas y casi vomitas)"
    TICKLED = "te hizo cosquillas (te mantuvo apretada)"
    PETTED = "te acarició pasando el mouse suavemente por encima"
    SUMMONED = "te llamó con doble clic"
    RETURNED = "volvió a la computadora después de estar ausente"
    APP_CHANGED = "se puso a usar otra aplicación"
    BORED = "lleva mucho rato en la computadora sin hacerte caso"
    LATE_NIGHT = "sigue en la computadora muy tarde a la noche"
    NEW_DAY = "prendió la computadora por primera vez hoy"


@dataclass
class Reaction:
    emotion: PetState
    text: Optional[str]          # None = solo la cara, sin globo
    valence: float = 0.0         # cambio de ánimo
    affinity: float = 0.0        # cambio de afinidad
    from_ai: bool = False


# Eventos "físicos": la cara cambia al instante, aunque después hable la IA.
PHYSICAL = {Event.THROWN, Event.THROWN_AGAIN, Event.SHAKEN, Event.TICKLED, Event.PETTED, Event.SUMMONED}


def local_reaction(event: Event, affinity: float, detail: str = "") -> Reaction:
    """Reacción de respaldo, sin IA. Depende del evento y de la afinidad."""
    fond = affinity >= 55
    if event == Event.THROWN:
        return (Reaction(PetState.EUPHORIC, "¡Wiii! ¡Otra vez!", 0.2, 1) if fond
                else Reaction(PetState.SURPRISED, "¡Eh! ¡Avisa!", -0.05, 0))
    if event == Event.THROWN_AGAIN:
        return Reaction(PetState.ANGRY, "¡Basta de tirarme!", -0.35, -3)
    if event == Event.SHAKEN:
        return Reaction(PetState.VOMITING, "¡Buaj! Me mareaste…", -0.4, -4)
    if event == Event.TICKLED:
        return Reaction(PetState.EUPHORIC, "¡Jajaja, para!", 0.3, 2)
    if event == Event.PETTED:
        return Reaction(PetState.LOVING, "Mmm, qué lindo…", 0.3, 2)
    if event == Event.SUMMONED:
        return Reaction(PetState.HAPPY, None, 0.1, 0)
    if event == Event.RETURNED:
        return (Reaction(PetState.EUPHORIC, "¡Volviste! Te extrañé.", 0.4, 0) if fond
                else Reaction(PetState.SAD, "Ah, volviste…", 0.1, 0))
    if event == Event.BORED:
        return Reaction(PetState.BORED, "¿Me haces un poquito de caso?", -0.1, 0)
    if event == Event.LATE_NIGHT:
        return Reaction(PetState.SLEEPY, "Es tardísimo… ¿no te vas a dormir?", 0, 0)
    if event == Event.NEW_DAY:
        return Reaction(PetState.HAPPY, "¡Buen día!", 0.2, 0)
    return Reaction(PetState.HAPPY, None)   # APP_CHANGED: sin IA no comenta nada
