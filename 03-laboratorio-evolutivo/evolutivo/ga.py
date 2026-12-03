"""Algoritmo genético con minimización, torneo, elitismo y semilla controlable."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite
from random import Random
from statistics import fmean, pstdev
from typing import Literal

from .objetivos import Funcion

Representacion = Literal["binaria", "real"]
Cruce = Literal["un-punto", "blx", "aritmetico"]
Cromosoma = tuple[int, ...] | tuple[float, ...]
Limite = tuple[float, float]


@dataclass(frozen=True)
class Configuracion:
    representacion: Representacion = "real"
    cruce: Cruce | None = None
    poblacion: int = 80
    generaciones: int = 120
    elite: int = 2
    torneo: int = 3
    tasa_cruce: float = 0.9
    tasa_mutacion: float | None = None
    bits_por_variable: int = 12
    alfa: float = 0.5
    sigma: float = 0.1
    semilla: int | None = None

    @property
    def cruce_efectivo(self) -> Cruce:
        return self.cruce or ("un-punto" if self.representacion == "binaria" else "blx")

    def __post_init__(self):
        if self.representacion not in ("binaria", "real"):
            raise ValueError("La representación debe ser binaria o real.")
        compatibles = ("un-punto",) if self.representacion == "binaria" else ("blx", "aritmetico")
        if self.cruce_efectivo not in compatibles:
            raise ValueError("El operador de cruce es incompatible con la representación.")
        if self.poblacion < 2 or not 1 <= self.elite < self.poblacion:
            raise ValueError("La población debe contener al menos dos individuos y dejar sitio a la descendencia.")
        if not 2 <= self.torneo <= self.poblacion or self.generaciones < 0:
            raise ValueError("Tamaño de torneo o número de generaciones inválido.")
        if not 0 <= self.tasa_cruce <= 1 or (
            self.tasa_mutacion is not None and not 0 <= self.tasa_mutacion <= 1
        ):
            raise ValueError("Las tasas deben estar entre 0 y 1.")
        if not 1 <= self.bits_por_variable <= 52:
            raise ValueError("Los bits por variable deben estar entre 1 y 52.")
        if not isfinite(self.alfa) or not isfinite(self.sigma) or self.alfa < 0 or self.sigma < 0:
            raise ValueError("Alfa y sigma deben ser números finitos no negativos.")


@dataclass(frozen=True)
class Generacion:
    numero: int
    mejor: float
    promedio: float
    diversidad: float


@dataclass(frozen=True)
class Resultado:
    punto: tuple[float, ...]
    fitness: float
    historial: tuple[Generacion, ...]


def decodificar(
    cromosoma: Sequence[int], limites: Sequence[Limite], bits: int,
) -> tuple[float, ...]:
    """Mapea cada bloque binario de forma lineal, incluidos ambos extremos."""
    if bits < 1 or len(cromosoma) != len(limites) * bits or any(bit not in (0, 1) for bit in cromosoma):
        raise ValueError("El cromosoma no corresponde a los bloques binarios esperados.")
    maximo = (1 << bits) - 1
    punto = []
    for variable, (inferior, superior) in enumerate(limites):
        entero = 0
        for bit in cromosoma[variable * bits : (variable + 1) * bits]:
            entero = (entero << 1) | bit
        punto.append(inferior + (superior - inferior) * (entero / maximo))
    return tuple(punto)


def _acotar(x: float, limite: Limite) -> float:
    return min(limite[1], max(limite[0], x))


def _cruzar(padre: Cromosoma, madre: Cromosoma, limites, config: Configuracion, rng: Random):
    if rng.random() >= config.tasa_cruce:
        return padre, madre
    if config.cruce_efectivo == "un-punto":
        if len(padre) == 1:
            return padre, madre
        corte = rng.randrange(1, len(padre))
        return padre[:corte] + madre[corte:], madre[:corte] + padre[corte:]
    if config.cruce_efectivo == "aritmetico":
        peso = rng.random()
        hijo = tuple(_acotar(peso * a + (1 - peso) * b, limite) for a, b, limite in zip(padre, madre, limites))
        hija = tuple(_acotar(peso * b + (1 - peso) * a, limite) for a, b, limite in zip(padre, madre, limites))
        return hijo, hija

    hijo, hija = [], []
    for a, b, limite in zip(padre, madre, limites):
        minimo, maximo = sorted((a, b))
        margen = config.alfa * (maximo - minimo)
        hijo.append(_acotar(rng.uniform(minimo - margen, maximo + margen), limite))
        hija.append(_acotar(rng.uniform(minimo - margen, maximo + margen), limite))
    return tuple(hijo), tuple(hija)


def _mutar(cromosoma: Cromosoma, limites, config: Configuracion, rng: Random) -> Cromosoma:
    tasa = config.tasa_mutacion if config.tasa_mutacion is not None else 1 / len(cromosoma)
    if config.representacion == "binaria":
        return tuple(1 - bit if rng.random() < tasa else bit for bit in cromosoma)
    return tuple(
        _acotar(gen + rng.gauss(0, config.sigma * (limite[1] - limite[0])), limite)
        if rng.random() < tasa else gen
        for gen, limite in zip(cromosoma, limites)
    )


def _diversidad(poblacion: Sequence[Cromosoma], limites, representacion: Representacion) -> float:
    if representacion == "binaria":
        # Hamming normalizada y promediada sobre pares distintos, sin enumerar pares.
        n = len(poblacion)
        unos_por_gen = (sum(gen) for gen in zip(*poblacion))
        return fmean(2 * unos * (n - unos) / (n * (n - 1)) for unos in unos_por_gen)
    # La desviación estándar de valores en [a, b] no supera (b - a) / 2.
    return fmean(
        min(1.0, 2 * pstdev(gen) / (superior - inferior))
        for gen, (inferior, superior) in zip(zip(*poblacion), limites)
    )


def optimizar(funcion: Funcion, limites: Sequence[Limite], config: Configuracion) -> Resultado:
    """Minimiza una función finita en una caja, registrando también la generación inicial."""
    limites = tuple(limites)
    if not limites or any(not isfinite(a) or not isfinite(b) or not isfinite(b - a) or a >= b
                          for a, b in limites):
        raise ValueError("Cada variable requiere límites finitos y estrictamente crecientes.")
    rng = Random(config.semilla)
    n = config.poblacion

    if config.representacion == "binaria":
        longitud = len(limites) * config.bits_por_variable
        poblacion = [tuple(rng.randrange(2) for _ in range(longitud)) for _ in range(n)]

        def representar(cromosoma):
            return decodificar(cromosoma, limites, config.bits_por_variable)
    else:
        poblacion = [tuple(rng.uniform(a, b) for a, b in limites) for _ in range(n)]

        def representar(cromosoma):
            return cromosoma

    historial = []
    for numero in range(config.generaciones + 1):
        valores = [funcion(representar(individuo)) for individuo in poblacion]
        if any(not isfinite(valor) for valor in valores):
            raise ValueError("La función objetivo devolvió un fitness no finito.")
        orden = sorted(range(n), key=valores.__getitem__)
        mejor = orden[0]
        historial.append(Generacion(
            numero, valores[mejor], fmean(valores), _diversidad(poblacion, limites, config.representacion),
        ))
        if numero == config.generaciones:
            return Resultado(representar(poblacion[mejor]), valores[mejor], tuple(historial))

        siguiente = [poblacion[i] for i in orden[:config.elite]]
        while len(siguiente) < n:
            padre = min(rng.sample(range(n), config.torneo), key=valores.__getitem__)
            madre = min(rng.sample(range(n), config.torneo), key=valores.__getitem__)
            hijos = _cruzar(poblacion[padre], poblacion[madre], limites, config, rng)
            for hijo in hijos[: n - len(siguiente)]:
                siguiente.append(_mutar(hijo, limites, config, rng))
        poblacion = siguiente
