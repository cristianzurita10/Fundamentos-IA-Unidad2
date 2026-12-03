"""Punto de entrada del visualizador de grafos."""

import argparse
from pathlib import Path

from .busqueda import ALGORITMOS, resolver, resumen
from .modelo import Grafo, demostracion


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea grafos y compara algoritmos de búsqueda.")
    parser.add_argument("archivo", nargs="?", type=Path, help="grafo JSON (por defecto, la demostración)")
    parser.add_argument("--inicio", help="nombre del nodo inicial")
    parser.add_argument("--meta", help="nombre del nodo de destino")
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--gui", action="store_true", help="abre el editor y visualizador de Tkinter")
    modo.add_argument("--comparar", action="store_true", help="compara los cuatro algoritmos")
    modo.add_argument("--algoritmo", choices=ALGORITMOS, help="algoritmo para la CLI (por defecto, A*)")
    parser.add_argument("--traza", action="store_true", help="muestra cada nodo extraído de la frontera")
    args = parser.parse_args()
    if args.gui and args.traza:
        parser.error("--traza se usa en la CLI. La interfaz tiene su propio control paso a paso.")
    try:
        grafo = Grafo.desde_archivo(args.archivo) if args.archivo else demostracion()
        inicio = args.inicio or (grafo.nodos[0].nombre if grafo.nodos else "")
        meta = args.meta or (grafo.nodos[-1].nombre if grafo.nodos else "")
        if args.gui:
            from .interfaz import iniciar

            if args.inicio:
                grafo.nodo(args.inicio)
            if args.meta:
                grafo.nodo(args.meta)
            iniciar(grafo, inicio, meta)
            return 0

        def imprimir(expansion):
            print(f"  {expansion.nodo} | costo acumulado {expansion.costo:g}")

        algoritmos = ALGORITMOS if args.comparar else (args.algoritmo or "astar",)
        encontro_ruta = False
        for algoritmo in algoritmos:
            if args.traza:
                print(ALGORITMOS[algoritmo])
            resultado = resolver(grafo, inicio, meta, algoritmo, imprimir if args.traza else None)
            print(f"{ALGORITMOS[algoritmo]:<9} {resumen(resultado)}")
            encontro_ruta |= bool(resultado.ruta)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0 if encontro_ruta else 1


if __name__ == "__main__":
    raise SystemExit(main())
