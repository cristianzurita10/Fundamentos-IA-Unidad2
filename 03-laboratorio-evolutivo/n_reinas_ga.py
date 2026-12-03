"""N-Reinas mediante un algoritmo genético de permutaciones con cruces OX y PMX."""

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from random import Random
from typing import Literal

Tablero = tuple[int, ...]
Cruce = Literal["ox", "pmx"]


@dataclass(frozen=True)
class ResultadoReinas:
    tablero: Tablero
    colisiones: int
    generacion: int

    @property
    def resuelto(self) -> bool:
        return self.colisiones == 0


def colisiones_diagonales(tablero: Tablero) -> int:
    """Cuenta pares que se atacan. Una permutación evita ataques por fila y columna."""
    diagonales = Counter(fila - columna for fila, columna in enumerate(tablero))
    antidiagonales = Counter(fila + columna for fila, columna in enumerate(tablero))
    return sum(cantidad * (cantidad - 1) // 2
               for contador in (diagonales, antidiagonales) for cantidad in contador.values())


def cruce_ox(padre: Tablero, madre: Tablero, inicio: int, fin: int) -> Tablero:
    """Copia [inicio, fin) del padre y completa en el orden circular de la madre."""
    n = len(padre)
    hijo = list(padre)
    presentes = set(padre[inicio:fin])
    restantes = (gen for gen in madre[fin:] + madre[:fin] if gen not in presentes)
    for posicion in (*range(fin, n), *range(inicio)):
        hijo[posicion] = next(restantes)
    return tuple(hijo)


def cruce_pmx(padre: Tablero, madre: Tablero, inicio: int, fin: int) -> Tablero:
    """Copia [inicio, fin) del padre y resuelve duplicados con el mapeo padre → madre."""
    hijo = list(madre)
    equivalencias = dict(zip(padre[inicio:fin], madre[inicio:fin]))
    for posicion, gen in enumerate(madre):
        if inicio <= posicion < fin:
            hijo[posicion] = padre[posicion]
        else:
            while gen in equivalencias:
                gen = equivalencias[gen]
            hijo[posicion] = gen
    return tuple(hijo)


def mutar_intercambio(tablero: Tablero, rng: Random) -> Tablero:
    i, j = rng.sample(range(len(tablero)), 2)
    genes = list(tablero)
    genes[i], genes[j] = genes[j], genes[i]
    return tuple(genes)


def resolver(
    n: int, *, cruce: Cruce = "ox", poblacion: int = 120, generaciones: int = 500,
    tasa_mutacion: float = 0.35, semilla: int | None = None,
) -> ResultadoReinas:
    """Busca cero ataques. Si se agota el presupuesto, devuelve el mejor tablero."""
    if n < 1 or n in (2, 3):
        raise ValueError("N debe ser 1 o un entero mayor o igual que 4 (N=2 y N=3 no tienen solución).")
    if poblacion < 4 or generaciones < 0 or not 0 <= tasa_mutacion <= 1:
        raise ValueError("Usa una población de al menos 4, generaciones no negativas y una tasa entre 0 y 1.")
    operadores = {"ox": cruce_ox, "pmx": cruce_pmx}
    if cruce not in operadores:
        raise ValueError("El cruce debe ser ox o pmx.")
    operador = operadores[cruce]
    rng = Random(semilla)
    columnas = range(n)
    individuos = [tuple(rng.sample(columnas, n)) for _ in range(poblacion)]

    for generacion in range(generaciones + 1):
        costos = [colisiones_diagonales(individuo) for individuo in individuos]
        orden = sorted(range(poblacion), key=costos.__getitem__)
        mejor = orden[0]
        if costos[mejor] == 0 or generacion == generaciones:
            return ResultadoReinas(individuos[mejor], costos[mejor], generacion)

        siguiente = [individuos[i] for i in orden[:2]]
        # Una pequeña entrada de permutaciones aleatorias reduce el estancamiento.
        inmigrantes = poblacion // 12
        while len(siguiente) < poblacion - inmigrantes:
            padre = min(rng.sample(range(poblacion), 3), key=costos.__getitem__)
            madre = min(rng.sample(range(poblacion), 3), key=costos.__getitem__)
            inicio, fin = sorted(rng.sample(range(n + 1), 2))
            hijo = operador(individuos[padre], individuos[madre], inicio, fin)
            if rng.random() < tasa_mutacion:
                hijo = mutar_intercambio(hijo, rng)
            siguiente.append(hijo)
        siguiente.extend(tuple(rng.sample(columnas, n)) for _ in range(inmigrantes))
        individuos = siguiente


def tablero_texto(tablero: Tablero) -> str:
    n = len(tablero)
    borde = "+" + "---+" * n
    filas = []
    for columna_reina in tablero:
        celdas = [" Q " if columna == columna_reina else "   " for columna in range(n)]
        filas.extend((borde, "|" + "|".join(celdas) + "|"))
    return "\n".join([*filas, borde])


def guardar_tablero(resultado: ResultadoReinas, destino: str | Path) -> None:
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle

    n = len(resultado.tablero)
    figura = Figure(figsize=(7, 7), layout="constrained")
    eje = figura.subplots()
    eje.set(xlim=(0, n), ylim=(n, 0), aspect="equal")
    eje.set_xticks([i + 0.5 for i in range(n)], labels=range(1, n + 1))
    eje.set_yticks([i + 0.5 for i in range(n)], labels=range(1, n + 1))
    for fila, columna_reina in enumerate(resultado.tablero):
        for columna in range(n):
            color = "#334c63" if (fila + columna) % 2 else "#f1e7cd"
            eje.add_patch(Rectangle((columna, fila), 1, 1, color=color, linewidth=0))
        eje.text(
            columna_reina + 0.5, fila + 0.5, "♛", color="#111e2d",
            backgroundcolor="#f5d176", ha="center", va="center", fontsize=min(27, 180 / n),
        )
    eje.set_title(f"{n} reinas · {resultado.colisiones} pares en conflicto")
    figura.savefig(destino, dpi=150)


def main() -> int:
    parser = argparse.ArgumentParser(description="Resuelve N-Reinas con permutaciones y cruces OX o PMX.")
    parser.add_argument("--n", type=int, default=8)
    parser.add_argument("--cruce", choices=("ox", "pmx"), default="ox")
    parser.add_argument("--poblacion", type=int, default=120)
    parser.add_argument("--generaciones", type=int, default=500)
    parser.add_argument("--tasa-mutacion", type=float, default=0.35)
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--grafica", type=Path, help="exporta el tablero como PNG, SVG o PDF")
    args = parser.parse_args()
    try:
        resultado = resolver(
            args.n, cruce=args.cruce, poblacion=args.poblacion, generaciones=args.generaciones,
            tasa_mutacion=args.tasa_mutacion, semilla=args.semilla,
        )
        if args.grafica:
            guardar_tablero(resultado, args.grafica)
    except (ImportError, OSError, ValueError) as error:
        parser.error(str(error))
    estado = "Solución" if resultado.resuelto else "Mejor tablero al agotar las generaciones"
    print(f"{estado} | generación {resultado.generacion} | colisiones diagonales {resultado.colisiones}")
    print(tablero_texto(resultado.tablero))
    if args.grafica:
        print(f"Gráfica: {args.grafica}")
    return 0 if resultado.resuelto else 1


if __name__ == "__main__":
    raise SystemExit(main())
