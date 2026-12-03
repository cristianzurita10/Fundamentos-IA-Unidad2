"""Punto de entrada de la aplicación de búsqueda."""

import argparse

from .busqueda import ALGORITMOS, NOMBRES, Expansion, formatear_resultado, resolver
from .mapa import MAPA_DEMO, Mapa


def trazar(expansion: Expansion) -> None:
    x, y = expansion.estado.posicion
    print(f"  ({x}, {y}) máscara {expansion.estado.recogidos:b} "
          f"| pasos {expansion.pasos} | costo {expansion.costo}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Recolecta todos los alimentos y llega a la meta.")
    parser.add_argument("mapa", nargs="?", help="archivo de mapa UTF-8 (por defecto, la demostración)")
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--algoritmo", choices=ALGORITMOS, help="algoritmo de búsqueda (por defecto, A*)")
    modo.add_argument("--comparar", action="store_true", help="ejecuta los tres algoritmos")
    modo.add_argument("--gui", action="store_true", help="abre el visualizador de Tkinter")
    parser.add_argument("--traza", action="store_true", help="imprime las expansiones en orden")
    args = parser.parse_args()
    if args.gui and args.traza:
        parser.error("--traza se usa en la CLI. La GUI dispone de sus propios controles de exploración.")
    try:
        mapa = Mapa.desde_archivo(args.mapa) if args.mapa else Mapa.desde_texto(MAPA_DEMO)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.gui:
        from .interfaz import iniciar

        iniciar(mapa)
        return 0

    algoritmos = ALGORITMOS if args.comparar else (args.algoritmo or "astar",)
    hubo_ruta = False
    for algoritmo in algoritmos:
        if args.traza:
            print(NOMBRES[algoritmo])
        resultado = resolver(mapa, algoritmo, trazar if args.traza else None)
        print(formatear_resultado(resultado))
        hubo_ruta |= resultado.encontrado
        if resultado.encontrado and not args.comparar:
            print("Ruta (x, y): " + " -> ".join(str(estado.posicion) for estado in resultado.ruta))
    return 0 if hubo_ruta else 1


if __name__ == "__main__":
    raise SystemExit(main())
