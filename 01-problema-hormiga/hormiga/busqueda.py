"""BFS, Dijkstra y A* sobre (posición, máscara de alimentos recogidos)."""

from collections import deque
from collections.abc import Callable, Generator
from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush
from itertools import count
from typing import Literal

from .mapa import Mapa, Posicion

Algoritmo = Literal["bfs", "dijkstra", "astar"]
ALGORITMOS: tuple[Algoritmo, ...] = ("bfs", "dijkstra", "astar")
NOMBRES = {"bfs": "BFS", "dijkstra": "Dijkstra", "astar": "A*"}


@dataclass(frozen=True)
class Estado:
    posicion: Posicion
    recogidos: int = 0


@dataclass(frozen=True)
class Expansion:
    estado: Estado
    pasos: int
    costo: int


@dataclass(frozen=True)
class Resultado:
    algoritmo: Algoritmo
    ruta: tuple[Estado, ...]
    costo_total: int | None
    expandidos: int

    @property
    def encontrado(self) -> bool:
        return bool(self.ruta)

    @property
    def pasos(self) -> int | None:
        return len(self.ruta) - 1 if self.encontrado else None


def formatear_resultado(resultado: Resultado) -> str:
    nombre = NOMBRES[resultado.algoritmo]
    if not resultado.encontrado:
        return f"{nombre:<10} sin ruta | expandidos {resultado.expandidos}"
    return (
        f"{nombre:<10} pasos {resultado.pasos:>3} | costo {resultado.costo_total:>3} "
        f"| expandidos {resultado.expandidos}"
    )


def _manhattan(a: Posicion, b: Posicion) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def crear_heuristica(mapa: Mapa) -> Callable[[Estado], int]:
    """Costo mínimo por movimiento por (enlace al alimento más cercano + árbol restante).

    Toda ruta válida llega a algún alimento pendiente primero y luego conecta
    los alimentos restantes con la meta. Manhattan ignora paredes y sobrecostos.
    """
    costo_minimo = mapa.costo_minimo

    @lru_cache(maxsize=4096)
    def pendientes_y_arbol(recogidos: int) -> tuple[tuple[Posicion, ...], int]:
        pendientes = tuple(
            alimento for indice, alimento in enumerate(mapa.alimentos)
            if not recogidos & (1 << indice)
        )
        distancias = {alimento: _manhattan(mapa.meta, alimento) for alimento in pendientes}
        longitud_arbol = 0
        while distancias:
            cercano = min(distancias, key=distancias.__getitem__)
            longitud_arbol += distancias.pop(cercano)
            for posicion in distancias:
                distancias[posicion] = min(distancias[posicion], _manhattan(cercano, posicion))
        return pendientes, longitud_arbol

    def estimar(estado: Estado) -> int:
        pendientes, longitud_arbol = pendientes_y_arbol(estado.recogidos)
        if not pendientes:
            return costo_minimo * _manhattan(estado.posicion, mapa.meta)
        distancia = min(_manhattan(estado.posicion, alimento) for alimento in pendientes)
        return costo_minimo * (distancia + longitud_arbol)

    return estimar


def _reconstruir(final: Estado, padres: dict[Estado, Estado | None]) -> tuple[Estado, ...]:
    ruta = []
    estado: Estado | None = final
    while estado is not None:
        ruta.append(estado)
        estado = padres[estado]
    return tuple(reversed(ruta))


def _sucesores(mapa: Mapa, estado: Estado, marcas: dict[Posicion, int]):
    for posicion in mapa.vecinos(estado.posicion):
        yield Estado(posicion, estado.recogidos | marcas.get(posicion, 0)), mapa.costo(posicion)


def explorar(mapa: Mapa, algoritmo: Algoritmo) -> Generator[Expansion, None, Resultado]:
    """Emite cada extracción válida de la frontera, incluida la meta si se alcanza."""
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"Algoritmo desconocido: {algoritmo}")
    if algoritmo == "bfs":
        return (yield from _bfs(mapa))
    return (yield from _prioridad(mapa, algoritmo))


def _bfs(mapa: Mapa) -> Generator[Expansion, None, Resultado]:
    inicial = Estado(mapa.inicio)
    marcas = {posicion: 1 << indice for indice, posicion in enumerate(mapa.alimentos)}
    todos = (1 << len(marcas)) - 1
    padres: dict[Estado, Estado | None] = {inicial: None}
    frontera = deque([Expansion(inicial, 0, 0)])
    expandidos = 0

    while frontera:
        expansion = frontera.popleft()
        estado = expansion.estado
        expandidos += 1
        yield expansion
        if estado.posicion == mapa.meta and estado.recogidos == todos:
            return Resultado("bfs", _reconstruir(estado, padres), expansion.costo, expandidos)
        for siguiente, costo in _sucesores(mapa, estado, marcas):
            if siguiente not in padres:
                padres[siguiente] = estado
                frontera.append(Expansion(siguiente, expansion.pasos + 1, expansion.costo + costo))

    return Resultado("bfs", (), None, expandidos)


def _prioridad(mapa: Mapa, algoritmo: Algoritmo) -> Generator[Expansion, None, Resultado]:
    inicial = Estado(mapa.inicio)
    marcas = {posicion: 1 << indice for indice, posicion in enumerate(mapa.alimentos)}
    todos = (1 << len(marcas)) - 1
    estimar = crear_heuristica(mapa) if algoritmo == "astar" else lambda estado: 0
    orden = count()
    frontera = [(estimar(inicial), next(orden), Expansion(inicial, 0, 0))]
    padres: dict[Estado, Estado | None] = {inicial: None}
    mejores_costos = {inicial: 0}
    expandidos = 0

    while frontera:
        _, _, expansion = heappop(frontera)
        estado = expansion.estado
        if expansion.costo != mejores_costos[estado]:
            continue
        expandidos += 1
        yield expansion
        if estado.posicion == mapa.meta and estado.recogidos == todos:
            return Resultado(algoritmo, _reconstruir(estado, padres), expansion.costo, expandidos)
        for siguiente, costo in _sucesores(mapa, estado, marcas):
            total = expansion.costo + costo
            if total < mejores_costos.get(siguiente, float("inf")):
                mejores_costos[siguiente] = total
                padres[siguiente] = estado
                visita = Expansion(siguiente, expansion.pasos + 1, total)
                heappush(frontera, (total + estimar(siguiente), next(orden), visita))

    return Resultado(algoritmo, (), None, expandidos)


def resolver(
    mapa: Mapa, algoritmo: Algoritmo, al_expandir: Callable[[Expansion], None] | None = None,
) -> Resultado:
    pasos = explorar(mapa, algoritmo)
    while True:
        try:
            expansion = next(pasos)
        except StopIteration as fin:
            return fin.value
        if al_expandir is not None:
            al_expandir(expansion)
