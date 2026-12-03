"""BFS, DFS, Dijkstra y A* con una expansión por paso."""

from collections import deque
from collections.abc import Callable, Generator
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from math import hypot, inf

from .modelo import Grafo, Nodo

ALGORITMOS = {"bfs": "BFS", "dfs": "DFS", "dijkstra": "Dijkstra", "astar": "A*"}


@dataclass(frozen=True)
class Expansion:
    nodo: str
    costo: float


@dataclass(frozen=True)
class Resultado:
    ruta: tuple[str, ...]
    costo: float | None
    expandidos: int

    @property
    def pasos(self) -> int | None:
        return len(self.ruta) - 1 if self.ruta else None


def _distancia(a: Nodo, b: Nodo) -> float:
    return hypot(a.x - b.x, a.y - b.y)


def heuristica(grafo: Grafo, meta: str) -> Callable[[str], float]:
    """Distancia euclidiana multiplicada por el menor peso por unidad de longitud."""
    destino = grafo.nodo(meta)
    razones = []
    for arista in grafo.aristas:
        longitud = _distancia(grafo.nodo(arista.origen), grafo.nodo(arista.destino))
        if longitud:
            razones.append(arista.peso / longitud)
    escala = min(razones, default=0.0)
    if escala == inf:
        escala = 0.0
    return lambda nombre: escala * _distancia(grafo.nodo(nombre), destino)


def _camino(padres: dict[str, str | None], nodo: str) -> tuple[str, ...]:
    ruta = []
    actual = nodo
    while actual is not None:
        ruta.append(actual)
        actual = padres[actual]
    return tuple(reversed(ruta))


def explorar(grafo: Grafo, inicio: str, meta: str, algoritmo: str) -> Generator[Expansion, None, Resultado]:
    grafo.nodo(inicio)
    grafo.nodo(meta)
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"Algoritmo desconocido: {algoritmo}.")
    if algoritmo in ("bfs", "dfs"):
        return (yield from _ciega(grafo, inicio, meta, profundidad=algoritmo == "dfs"))
    return (yield from _ponderada(grafo, inicio, meta, con_heuristica=algoritmo == "astar"))


def _ciega(grafo: Grafo, inicio: str, meta: str, profundidad: bool):
    frontera = deque([(inicio, None, 0.0)])
    extraer = frontera.pop if profundidad else frontera.popleft
    padres: dict[str, str | None] = {}
    while frontera:
        nodo, padre, costo = extraer()
        if nodo in padres:
            continue
        padres[nodo] = padre
        yield Expansion(nodo, costo)
        if nodo == meta:
            return Resultado(_camino(padres, nodo), costo, len(padres))
        aristas = grafo.vecinos(nodo)
        for arista in reversed(aristas) if profundidad else aristas:
            if arista.destino not in padres:
                frontera.append((arista.destino, nodo, costo + arista.peso))
    return Resultado((), None, len(padres))


def _ponderada(grafo: Grafo, inicio: str, meta: str, con_heuristica: bool):
    estimar = heuristica(grafo, meta) if con_heuristica else lambda nodo: 0.0
    orden = count()
    frontera = [(estimar(inicio), next(orden), 0.0, inicio)]
    costos = {inicio: 0.0}
    padres: dict[str, str | None] = {inicio: None}
    expandidos = 0
    while frontera:
        _, _, costo, nodo = heappop(frontera)
        if costo != costos[nodo]:
            continue
        expandidos += 1
        yield Expansion(nodo, costo)
        if nodo == meta:
            return Resultado(_camino(padres, nodo), costo, expandidos)
        for arista in grafo.vecinos(nodo):
            vecino = arista.destino
            nuevo = costo + arista.peso
            if vecino not in costos or nuevo < costos[vecino]:
                costos[vecino] = nuevo
                padres[vecino] = nodo
                heappush(frontera, (nuevo + estimar(vecino), next(orden), nuevo, vecino))
    return Resultado((), None, expandidos)


def resolver(grafo: Grafo, inicio: str, meta: str, algoritmo: str,
             al_expandir: Callable[[Expansion], None] | None = None) -> Resultado:
    busqueda = explorar(grafo, inicio, meta, algoritmo)
    while True:
        try:
            expansion = next(busqueda)
        except StopIteration as fin:
            return fin.value
        if al_expandir is not None:
            al_expandir(expansion)


def resumen(resultado: Resultado) -> str:
    if not resultado.ruta:
        return f"Sin ruta | {resultado.expandidos} expandidos"
    ruta = " -> ".join(resultado.ruta)
    return f"{ruta} | {resultado.pasos} aristas | costo {resultado.costo:g} | {resultado.expandidos} expandidos"
