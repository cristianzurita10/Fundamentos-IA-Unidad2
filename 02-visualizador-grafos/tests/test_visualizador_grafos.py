from itertools import pairwise

import pytest

from visualizador_grafos.busqueda import ALGORITMOS, heuristica, resolver
from visualizador_grafos.modelo import Arista, Grafo, Nodo, demostracion


@pytest.mark.parametrize(("algoritmo", "ruta", "costo"), [
    ("bfs", ("A", "B", "F"), 14),
    ("dfs", ("A", "B", "F"), 14),
    ("dijkstra", ("A", "C", "D", "E", "F"), 4),
    ("astar", ("A", "C", "D", "E", "F"), 4),
])
def test_demostracion(algoritmo, ruta, costo):
    grafo = demostracion()
    traza = []
    resultado = resolver(grafo, "A", "F", algoritmo, traza.append)
    assert resultado.ruta == ruta
    assert resultado.costo == costo
    assert resultado.pasos == len(ruta) - 1
    assert resultado.expandidos == len(traza)
    assert traza[-1].nodo == "F" and traza[-1].costo == costo
    assert sum(next(arista.peso for arista in grafo.vecinos(a) if arista.destino == b)
               for a, b in pairwise(resultado.ruta)) == costo


def test_dfs_prioriza_profundidad_y_bfs_menos_aristas():
    nodos = tuple(Nodo(nombre, i / 4, 0.5) for i, nombre in enumerate("ABCDE"))
    aristas = tuple(Arista(a, b) for a, b in ("AB", "AE", "BC", "CD", "DA", "DE"))
    grafo = Grafo(nodos, aristas, dirigido=True)
    assert resolver(grafo, "A", "E", "bfs").ruta == ("A", "E")
    assert resolver(grafo, "A", "E", "dfs").ruta == ("A", "B", "C", "D", "E")


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_dirigido_sin_ruta_y_busqueda_trivial(algoritmo):
    grafo = Grafo((Nodo("A", 0, 0), Nodo("B", 1, 1)), (Arista("A", "B", 0),), dirigido=True)
    assert resolver(grafo, "A", "B", algoritmo).costo == 0
    inverso = resolver(grafo, "B", "A", algoritmo)
    assert inverso.ruta == () and inverso.costo is None and inverso.expandidos == 1
    trivial = resolver(grafo, "A", "A", algoritmo)
    assert trivial.ruta == ("A",) and trivial.pasos == 0 and trivial.costo == 0


def test_heuristica_consistente_y_menos_expansiones_en_demostracion():
    grafo = demostracion()
    estimar = heuristica(grafo, "F")
    assert 0 < estimar("A") <= 4
    assert estimar("F") == 0
    for nodo in grafo.nodos:
        for arista in grafo.vecinos(nodo.nombre):
            assert estimar(nodo.nombre) <= arista.peso + estimar(arista.destino) + 1e-12
    assert resolver(grafo, "A", "F", "astar").expandidos < resolver(grafo, "A", "F", "dijkstra").expandidos


def test_reemplaza_rutas_mas_caras_en_la_frontera():
    nodos = tuple(Nodo(nombre, 0.5, 0.5) for nombre in "ABCD")
    grafo = Grafo(nodos, (Arista("A", "B", 9), Arista("A", "C", 1), Arista("C", "B", 2), Arista("B", "D", 1)))
    for algoritmo in ("dijkstra", "astar"):
        resultado = resolver(grafo, "A", "D", algoritmo)
        assert resultado.ruta == ("A", "C", "B", "D")
        assert resultado.costo == 4 and resultado.expandidos == 4


def test_guarda_y_carga_grafo(tmp_path):
    grafo = Grafo((Nodo("Árbol", 0.1, 0.5), Nodo("Meta", 0.9, 0.5)), (Arista("Árbol", "Meta", 1.25),), True)
    archivo = tmp_path / "grafo.json"
    grafo.guardar(archivo)
    assert "Árbol" in archivo.read_text(encoding="utf-8")
    assert Grafo.desde_archivo(archivo) == grafo


def test_rechaza_pesos_invalidos_y_grafo_mal_formado(tmp_path):
    for peso in (-1, float("nan"), float("inf"), True):
        with pytest.raises(ValueError, match="peso"):
            Arista("A", "B", peso)
    with pytest.raises(ValueError, match="ya existe"):
        Grafo((Nodo("A", 0, 0), Nodo("B", 1, 1)), (Arista("A", "B"), Arista("B", "A")))
    with pytest.raises(ValueError, match="nodos existentes y distintos"):
        Grafo((Nodo("A", 0, 0),), (Arista("A", "X"),))
    archivo = tmp_path / "invalido.json"
    archivo.write_text('{"nodos": {}}', encoding="utf-8")
    with pytest.raises(ValueError, match="lista de nodos"):
        Grafo.desde_archivo(archivo)
