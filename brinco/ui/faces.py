"""Cómo se ve la cara de Brinco en cada estado.

Es una tabla de datos: para cambiar el aspecto de una emoción se edita su
FaceStyle, sin tocar el código de dibujo (avatar.py).
"""
from dataclasses import dataclass, field
from typing import Tuple

from brinco.behavior.mood import PetState

Color3 = Tuple[str, str, str]  # degradado del cuerpo: claro, medio, oscuro

DEFAULT_COLORS: Color3 = ("#ffe95c", "#f5c400", "#b98d00")


@dataclass(frozen=True)
class Eye:
    width: float = 6
    height: float = 10
    shape: str = "oval"     # oval | dome | rounded | closed
    tilt: float = 0         # grados del ojo izquierdo (el derecho va espejado)
    radius: float = 3       # solo para "rounded"
    lid: float = 0          # párpado bajado fijo: 0 abierto, 1 cerrado (sueño, aburrimiento)


@dataclass(frozen=True)
class Mouth:
    kind: str = "smile"     # smile | frown | open | bar | dot | fangs
    width: float = 22
    height: float = 10
    tongue: bool = False    # lengüita rosa (solo "open")


@dataclass(frozen=True)
class FaceStyle:
    colors: Color3 = DEFAULT_COLORS
    eye: Eye = field(default_factory=Eye)
    mouth: Mouth = field(default_factory=Mouth)
    face_dy: float = 0          # desplaza la cara arriba (-) o abajo (+)
    gap: float = 4              # espacio entre ojos y boca
    saturation: float = 1.0     # < 1 = colores apagados
    brightness: float = 1.0
    blinks: bool = False
    shake: str = ""             # "" | angry | desperate | glitch | vomit
    glow: bool = False          # latido rojo interno (obsesivo)
    blush: bool = False         # cachetes rosados
    thinking_bubble: bool = False
    talking: bool = False


FACES = {
    PetState.HAPPY: FaceStyle(blinks=True),
    PetState.EUPHORIC: FaceStyle(
        colors=("#fff9a0", "#ffd919", "#cfa300"),
        eye=Eye(10, 5, "dome"),
        mouth=Mouth("open", 23, 15, tongue=True)),
    PetState.LOVING: FaceStyle(
        eye=Eye(10, 5, "dome"), mouth=Mouth("smile", 16, 7), blush=True),
    PetState.SURPRISED: FaceStyle(
        eye=Eye(8, 12), mouth=Mouth("dot", 9, 11), face_dy=-2),
    PetState.BORED: FaceStyle(
        saturation=0.85, eye=Eye(8, 9, lid=0.55), mouth=Mouth("bar", 11, 2), face_dy=2),
    PetState.SLEEPY: FaceStyle(
        saturation=0.8, brightness=0.95, eye=Eye(7, 9, lid=0.7), mouth=Mouth("dot", 7, 9), face_dy=2),
    PetState.SAD: FaceStyle(
        colors=("#ddcb60", "#bfa42a", "#8a7200"), saturation=0.7,
        eye=Eye(6, 7, tilt=13), mouth=Mouth("frown", 16, 7), face_dy=2),
    PetState.OBSESSIVE: FaceStyle(
        colors=("#eed76e", "#d2b000", "#786000"), glow=True,
        eye=Eye(8, 13), mouth=Mouth("bar", 9, 2)),
    PetState.ANGRY: FaceStyle(
        colors=("#ffc55c", "#e08000", "#8f4a00"), shake="angry",
        eye=Eye(9, 5, "rounded", tilt=22), mouth=Mouth("frown", 15, 5)),
    PetState.EVIL: FaceStyle(
        colors=("#f5d94a", "#d99800", "#5c3d00"), shake="glitch", gap=2,
        eye=Eye(7, 12, tilt=-16), mouth=Mouth("fangs", 35, 15)),
    PetState.VOMITING: FaceStyle(
        shake="vomit", eye=Eye(6, 2, "rounded", radius=1), mouth=Mouth("open", 13, 13)),
    PetState.SLEEPING: FaceStyle(
        saturation=0.75, brightness=0.9,
        eye=Eye(7, 4, "closed"), mouth=Mouth("smile", 12, 4)),
    PetState.DESPERATE: FaceStyle(
        colors=("#ff9a5c", "#e05a00", "#7a2c00"), shake="desperate",
        eye=Eye(8, 15), mouth=Mouth("open", 18, 14)),
    PetState.THINKING: FaceStyle(
        eye=Eye(6, 6), mouth=Mouth("dot", 7, 7), face_dy=-3, thinking_bubble=True),
    PetState.TALKING: FaceStyle(talking=True),
}
