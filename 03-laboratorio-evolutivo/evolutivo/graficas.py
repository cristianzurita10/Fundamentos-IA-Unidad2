"""Exporta la evolución del fitness y de la diversidad a una imagen."""

from pathlib import Path

from .ga import Resultado


def guardar_convergencia(resultado: Resultado, destino: str | Path, titulo: str) -> None:
    from matplotlib.figure import Figure

    figura = Figure(figsize=(9, 6), layout="constrained")
    fitness, diversidad = figura.subplots(2, 1, sharex=True)
    generaciones = [registro.numero for registro in resultado.historial]
    fitness.plot(generaciones, [r.mejor for r in resultado.historial], label="Mejor fitness", color="#126763")
    fitness.plot(generaciones, [r.promedio for r in resultado.historial], label="Promedio", color="#a73e20")
    fitness.set_ylabel("Fitness (menor es mejor)")
    fitness.legend()
    diversidad.plot(generaciones, [r.diversidad for r in resultado.historial], color="#543cb0")
    diversidad.set(xlabel="Generación", ylabel="Diversidad", ylim=(-0.02, 1.02))
    for eje in (fitness, diversidad):
        eje.grid(alpha=0.25)
    figura.suptitle(titulo)
    figura.savefig(destino, dpi=150)
