"""Interfaz de línea de comandos del laboratorio de optimización."""

import argparse
from pathlib import Path

from .ga import Configuracion, optimizar
from .graficas import guardar_convergencia
from .objetivos import OBJETIVOS


def main() -> int:
    parser = argparse.ArgumentParser(description="Minimiza funciones mediante un algoritmo genético.")
    parser.add_argument("--funcion", choices=OBJETIVOS, default="sphere")
    parser.add_argument("--representacion", choices=("binaria", "real"), default="real")
    parser.add_argument("--cruce", choices=("un-punto", "blx", "aritmetico"))
    parser.add_argument("--dimensiones", type=int, default=2)
    parser.add_argument("--poblacion", type=int, default=80)
    parser.add_argument("--generaciones", type=int, default=120)
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--bits", type=int, default=12, help="bits por variable para el modo binario")
    parser.add_argument("--alfa", type=float, default=0.5, help="factor de expansión de BLX")
    parser.add_argument("--sigma", type=float, default=0.1, help="desviación gaussiana como fracción del rango")
    parser.add_argument("--tasa-mutacion", type=float, help="probabilidad de mutar cada gen")
    salida = parser.add_mutually_exclusive_group()
    salida.add_argument("--grafica", type=Path, default=Path("convergencia.png"))
    salida.add_argument("--sin-grafica", action="store_true")
    args = parser.parse_args()
    if args.dimensiones < 1:
        parser.error("El número de dimensiones debe ser positivo.")
    objetivo = OBJETIVOS[args.funcion]
    try:
        config = Configuracion(
            representacion=args.representacion, cruce=args.cruce, poblacion=args.poblacion,
            generaciones=args.generaciones, semilla=args.semilla, bits_por_variable=args.bits,
            alfa=args.alfa, sigma=args.sigma, tasa_mutacion=args.tasa_mutacion,
        )
        resultado = optimizar(objetivo.funcion, [objetivo.limites] * args.dimensiones, config)
        if not args.sin_grafica:
            guardar_convergencia(
                resultado, args.grafica, f"{objetivo.nombre} · {config.representacion} · {config.cruce_efectivo}",
            )
    except (ImportError, OSError, ValueError) as error:
        parser.error(str(error))
    inicial, final = resultado.historial[0], resultado.historial[-1]
    print(f"{objetivo.nombre} | {config.representacion} | {config.cruce_efectivo} | semilla {args.semilla}")
    print(f"Mejor fitness: {resultado.fitness:.9g} (inicial: {inicial.mejor:.9g})")
    print("Punto: (" + ", ".join(f"{x:.8g}" for x in resultado.punto) + ")")
    print(f"Promedio final: {final.promedio:.9g} | Diversidad final: {final.diversidad:.4f}")
    if not args.sin_grafica:
        print(f"Gráfica: {args.grafica}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
