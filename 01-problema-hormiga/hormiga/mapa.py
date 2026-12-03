"""Formato de mapa, costos de terreno y movimientos ortogonales."""

from dataclasses import dataclass
from pathlib import Path

Posicion = tuple[int, int]
COSTOS = {".": 1, "S": 1, "F": 1, "G": 1, "~": 3, "^": 5}
COSTOS.update({str(costo): costo for costo in range(1, 10)})
SIMBOLOS = set(COSTOS) | {"#"}

MAPA_DEMO = """\
.........#
.S.99.F..#
.#.##.#..#
...F..G..#
.........."""


@dataclass(frozen=True)
class Mapa:
    filas: tuple[str, ...]
    inicio: Posicion
    meta: Posicion
    alimentos: tuple[Posicion, ...]

    @classmethod
    def desde_texto(cls, texto: str) -> "Mapa":
        filas = tuple(texto.strip("\r\n").splitlines())
        if not filas or not filas[0] or any(len(fila) != len(filas[0]) for fila in filas):
            raise ValueError("El mapa debe ser rectangular y tener al menos una celda.")

        inicios, metas, alimentos = [], [], []
        marcas = {"S": inicios, "G": metas, "F": alimentos}
        for y, fila in enumerate(filas):
            for x, simbolo in enumerate(fila):
                if simbolo not in SIMBOLOS:
                    raise ValueError(f"Símbolo {simbolo!r} inválido en fila {y + 1}, columna {x + 1}.")
                if simbolo in marcas:
                    marcas[simbolo].append((x, y))
        if len(inicios) != 1 or len(metas) != 1:
            raise ValueError("El mapa debe contener exactamente un inicio S y una meta G.")
        return cls(filas, inicios[0], metas[0], tuple(alimentos))

    @classmethod
    def desde_archivo(cls, ruta: str | Path) -> "Mapa":
        return cls.desde_texto(Path(ruta).read_text(encoding="utf-8-sig"))

    @property
    def ancho(self) -> int:
        return len(self.filas[0])

    @property
    def alto(self) -> int:
        return len(self.filas)

    @property
    def costo_minimo(self) -> int:
        return min(COSTOS[simbolo] for fila in self.filas for simbolo in fila if simbolo != "#")

    def costo(self, posicion: Posicion) -> int:
        x, y = posicion
        return COSTOS[self.filas[y][x]]

    def vecinos(self, posicion: Posicion):
        x, y = posicion
        for nx, ny in ((x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1)):
            if 0 <= nx < self.ancho and 0 <= ny < self.alto and self.filas[ny][nx] != "#":
                yield (nx, ny)
