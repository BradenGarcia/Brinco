"""Estados de ánimo de Brinco y reglas que dependen de la afinidad."""
from enum import Enum


class PetState(str, Enum):
    """Cara/estado visible del personaje.

    Los valores están en español porque son las palabras que devuelve el
    modelo de IA (las seis primeras) y así se ven en los logs.
    """
    HAPPY = "feliz"
    EUPHORIC = "euforico"
    SAD = "triste"
    OBSESSIVE = "obsesivo"
    ANGRY = "enojado"
    EVIL = "maligno"
    # Estados que solo maneja la aplicación (el modelo nunca los elige):
    VOMITING = "vomitando"
    SLEEPING = "dormido"
    DESPERATE = "desesperado"
    THINKING = "pensando"
    TALKING = "hablando"


# Emociones que el modelo de IA puede devolver.
AI_EMOTIONS = [PetState.HAPPY, PetState.EUPHORIC, PetState.SAD,
               PetState.OBSESSIVE, PetState.ANGRY, PetState.EVIL]

# Cuánto suma/resta cada emoción a la afinidad tras una charla.
EMOTION_WEIGHT = {
    PetState.EUPHORIC: 14,
    PetState.HAPPY: 7,
    PetState.SAD: -6,
    PetState.OBSESSIVE: -3,
    PetState.ANGRY: -12,
    PetState.EVIL: -4,
}


def clamp(value, low, high):
    return max(low, min(high, value))


def mood_from_affinity(affinity: float) -> PetState:
    """Humor "natural" según la afinidad (0-100)."""
    if affinity >= 85:
        return PetState.EUPHORIC
    if affinity >= 40:
        return PetState.HAPPY
    if affinity >= 18:
        return PetState.SAD
    if affinity >= 8:
        return PetState.OBSESSIVE
    return PetState.ANGRY


def base_state(affinity: float, sleeping: bool, desperate: bool) -> PetState:
    """Estado de reposo con prioridades: desesperado > dormido > humor."""
    if desperate:
        return PetState.DESPERATE
    if sleeping:
        return PetState.SLEEPING
    return mood_from_affinity(affinity)


def energy_from_affinity(affinity: float) -> float:
    """Multiplicador de fuerza/frecuencia de los saltos."""
    if affinity >= 85:
        return 1.5
    if affinity >= 40:
        return 1.0
    if affinity >= 18:
        return 0.8
    if affinity >= 8:
        return 0.65
    return 0.5
