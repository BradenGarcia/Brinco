"""Estados de ánimo de Brinco.

Brinco tiene un estado interno que cambia por lo que PASA, no al azar:

- affinity (0-100): cuánto te quiere. Cambia despacio y lo decide la IA
  según cómo la tratás (se guarda en disco).
- valence (-1 a 1): cómo se siente ahora (triste ... feliz). Vuelve de a poco
  a un punto que depende de la afinidad.
- energy (0 a 1): se cansa estando despierta, de noche más rápido, y se
  recupera durmiendo.
- boredom (0 a 1): sube si estás en la PC y no le das bola; baja al interactuar.

La cara que muestra (PetState) se calcula de ese estado con reglas fijas.
"""
import math
from dataclasses import dataclass
from enum import Enum


class PetState(str, Enum):
    """Cara/estado visible. Los valores en español son los que usa la IA."""
    HAPPY = "feliz"
    EUPHORIC = "euforico"
    LOVING = "carinoso"
    SURPRISED = "sorprendido"
    SAD = "triste"
    BORED = "aburrido"
    OBSESSIVE = "obsesivo"
    ANGRY = "enojado"
    EVIL = "maligno"
    # Estados que solo maneja la aplicación (la IA nunca los elige):
    SLEEPY = "con_sueno"
    VOMITING = "vomitando"
    SLEEPING = "dormido"
    DESPERATE = "desesperado"
    THINKING = "pensando"
    TALKING = "hablando"


# Emociones que la IA puede elegir.
AI_EMOTIONS = [PetState.HAPPY, PetState.EUPHORIC, PetState.LOVING, PetState.SURPRISED,
               PetState.SAD, PetState.BORED, PetState.OBSESSIVE, PetState.ANGRY, PetState.EVIL]

# Cuánto mueve el ánimo (valence) mostrar cada emoción.
EMOTION_VALENCE = {
    PetState.EUPHORIC: 0.35, PetState.LOVING: 0.3, PetState.HAPPY: 0.15,
    PetState.SURPRISED: 0.0, PetState.BORED: -0.1, PetState.OBSESSIVE: -0.1,
    PetState.EVIL: -0.1, PetState.SAD: -0.25, PetState.ANGRY: -0.35, PetState.VOMITING: -0.3,
}


def clamp(value, low, high):
    return max(low, min(high, value))


def affinity_words(affinity: float) -> str:
    if affinity >= 85:
        return "adoras a tu humano"
    if affinity >= 65:
        return "quieres mucho a tu humano"
    if affinity >= 40:
        return "le tienes cariño a tu humano"
    if affinity >= 20:
        return "estás dolida con tu humano"
    return "estás muy resentida con tu humano"


def energy_from_affinity(affinity: float) -> float:
    """Multiplicador de fuerza/frecuencia de los saltos según la afinidad."""
    if affinity >= 85:
        return 1.4
    if affinity >= 40:
        return 1.0
    if affinity >= 18:
        return 0.8
    return 0.65


@dataclass
class Mood:
    valence: float = 0.2
    energy: float = 0.9
    boredom: float = 0.0

    def baseline(self, affinity: float) -> float:
        """Ánimo "normal" al que vuelve con el tiempo."""
        return clamp((affinity - 45) / 70, -0.5, 0.5)

    def tick(self, seconds: float, affinity: float, sleeping: bool, user_active: bool, hour: int):
        """Avanza el tiempo: el ánimo vuelve a su base, cansancio y aburrimiento."""
        pull = 1 - math.exp(-seconds / 180)                   # vuelve a la base en ~3 min
        self.valence += (self.baseline(affinity) - self.valence) * pull
        if sleeping:
            self.energy += seconds / 900                       # 15 min de siesta = energía llena
            self.boredom = max(0.0, self.boredom - seconds / 300)
        else:
            night = hour >= 23 or hour < 6
            self.energy -= seconds / (5400 if night else 14400)   # de noche se cansa 2,7x más rápido
            if user_active:
                self.boredom += seconds / 1200                 # 20 min ignorada = aburrida del todo
        self.clip()

    def feel(self, valence=0.0, energy=0.0, boredom=0.0):
        self.valence += valence
        self.energy += energy
        self.boredom += boredom
        self.clip()

    def on_interaction(self):
        self.boredom = max(0.0, self.boredom - 0.5)
        self.energy = min(1.0, self.energy + 0.03)

    def clip(self):
        self.valence = clamp(self.valence, -1, 1)
        self.energy = clamp(self.energy, 0, 1)
        self.boredom = clamp(self.boredom, 0, 1)

    def expression(self, affinity: float, sleeping=False, desperate=False) -> PetState:
        """Cara de reposo según el estado interno. Siempre la misma para el mismo estado."""
        if sleeping:
            return PetState.SLEEPING
        if desperate:
            return PetState.DESPERATE
        if self.energy < 0.15:
            return PetState.SLEEPY
        if self.valence <= -0.55:
            return PetState.ANGRY if affinity < 30 else PetState.SAD
        if self.valence <= -0.2:
            return PetState.OBSESSIVE if affinity < 15 else PetState.SAD
        if self.boredom >= 0.7:
            return PetState.BORED
        if self.valence >= 0.55:
            return PetState.EUPHORIC
        if self.valence >= 0.35 and affinity >= 70:
            return PetState.LOVING
        return PetState.HAPPY

    def describe(self) -> str:
        """Estado en palabras, para dárselo a la IA."""
        if self.valence >= 0.5:
            feeling = "muy contenta"
        elif self.valence >= 0.15:
            feeling = "contenta"
        elif self.valence > -0.2:
            feeling = "tranquila"
        elif self.valence > -0.55:
            feeling = "bajoneada"
        else:
            feeling = "muy mal"
        extras = []
        if self.energy < 0.2:
            extras.append("con mucho sueño")
        elif self.energy < 0.4:
            extras.append("algo cansada")
        if self.boredom >= 0.7:
            extras.append("aburridísima")
        elif self.boredom >= 0.4:
            extras.append("un poco aburrida")
        return ", ".join([feeling] + extras)
