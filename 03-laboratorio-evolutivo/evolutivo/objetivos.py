"""Funciones de referencia con mínimo global conocido en el origen."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from math import cos, e, expm1, sqrt, tau

Funcion = Callable[[Sequence[float]], float]


def sphere(punto: Sequence[float]) -> float:
    return sum(x * x for x in punto)


def rastrigin(punto: Sequence[float]) -> float:
    return sum(x * x + 10 * (1 - cos(tau * x)) for x in punto)


def ackley(punto: Sequence[float]) -> float:
    media_cuadrados = sum(x * x for x in punto) / len(punto)
    media_cosenos = sum(cos(tau * x) for x in punto) / len(punto)
    # La forma con expm1 conserva precisión cerca del mínimo.
    return -20 * expm1(-0.2 * sqrt(media_cuadrados)) - e * expm1(media_cosenos - 1)


@dataclass(frozen=True)
class Objetivo:
    funcion: Funcion
    limites: tuple[float, float]
    nombre: str


OBJETIVOS = {
    "sphere": Objetivo(sphere, (-5.12, 5.12), "Sphere"),
    "rastrigin": Objetivo(rastrigin, (-5.12, 5.12), "Rastrigin"),
    "ackley": Objetivo(ackley, (-32.768, 32.768), "Ackley"),
}
