"""Modelo de un grafo simple y su formato JSON."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from sys import float_info


def _numero(valor) -> bool:
    return type(valor) in (int, float) and -float_info.max <= valor <= float_info.max


@dataclass(frozen=True)
class Nodo:
    nombre: str
    x: float
    y: float

    def __post_init__(self):
        if not isinstance(self.nombre, str) or not self.nombre.strip():
            raise ValueError("El nombre del nodo debe ser un texto no vacío.")
        if any(not _numero(valor) or not 0 <= valor <= 1 for valor in (self.x, self.y)):
            raise ValueError("Las coordenadas deben estar entre 0 y 1.")


@dataclass(frozen=True)
class Arista:
    origen: str
    destino: str
    peso: float = 1

    def __post_init__(self):
        if not isinstance(self.origen, str) or not isinstance(self.destino, str):
            raise ValueError("Los extremos de una arista deben ser nombres de nodos.")
        if not _numero(self.peso) or self.peso < 0:
            raise ValueError("El peso de una arista debe ser un número finito no negativo.")


@dataclass(frozen=True)
class Grafo:
    nodos: tuple[Nodo, ...]
    aristas: tuple[Arista, ...] = ()
    dirigido: bool = False
    _vecinos: dict[str, tuple[Arista, ...]] = field(init=False, repr=False, compare=False)
    _nodos: dict[str, Nodo] = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        if type(self.dirigido) is not bool:
            raise ValueError("El campo dirigido debe ser verdadero o falso.")
        nodos = {nodo.nombre: nodo for nodo in self.nodos}
        if len(nodos) != len(self.nodos):
            raise ValueError("Los nombres de los nodos deben ser únicos.")
        vecinos = {nombre: [] for nombre in nodos}
        pares = set()
        for arista in self.aristas:
            a, b = arista.origen, arista.destino
            if a == b or a not in nodos or b not in nodos:
                raise ValueError(f"La arista {a} → {b} requiere dos nodos existentes y distintos.")
            par = (a, b) if self.dirigido else frozenset((a, b))
            if par in pares:
                raise ValueError(f"La arista {a} → {b} ya existe.")
            pares.add(par)
            vecinos[a].append(arista)
            if not self.dirigido:
                vecinos[b].append(Arista(b, a, arista.peso))
        object.__setattr__(self, "_nodos", nodos)
        object.__setattr__(self, "_vecinos", {nombre: tuple(salidas) for nombre, salidas in vecinos.items()})

    def nodo(self, nombre: str) -> Nodo:
        if nombre not in self._nodos:
            raise ValueError(f"No existe el nodo {nombre!r}.")
        return self._nodos[nombre]

    def vecinos(self, nombre: str) -> tuple[Arista, ...]:
        return self._vecinos[nombre]

    @classmethod
    def desde_archivo(cls, ruta: str | Path) -> "Grafo":
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
        if not isinstance(datos, dict) or not isinstance(datos.get("nodos"), list) or not isinstance(
            datos.get("aristas", []), list,
        ):
            raise ValueError("El JSON requiere una lista de nodos y admite una lista de aristas.")
        try:
            nodos = tuple(Nodo(**nodo) for nodo in datos["nodos"])
            aristas = tuple(Arista(**arista) for arista in datos.get("aristas", []))
            return cls(nodos, aristas, datos.get("dirigido", False))
        except TypeError as error:
            raise ValueError("Revisa los campos de cada nodo y arista del JSON.") from error

    def guardar(self, ruta: str | Path):
        datos = {
            "dirigido": self.dirigido,
            "nodos": [asdict(nodo) for nodo in self.nodos],
            "aristas": [asdict(arista) for arista in self.aristas],
        }
        Path(ruta).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def demostracion() -> Grafo:
    return Grafo.desde_archivo(Path(__file__).with_name("demostracion.json"))
