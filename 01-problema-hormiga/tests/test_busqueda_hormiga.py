from collections import Counter

import pytest

from hormiga.busqueda import ALGORITMOS, Estado, crear_heuristica, resolver
from hormiga.mapa import MAPA_DEMO, Mapa


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_recoge_todo_aunque_pase_por_meta_antes(algoritmo):
    mapa = Mapa.desde_texto("F.S.G.F")
    expansiones = []
    resultado = resolver(mapa, algoritmo, expansiones.append)

    assert resultado.encontrado
    assert resultado.pasos == resultado.costo_total == 10
    assert resultado.ruta[0] == Estado(mapa.inicio)
    assert resultado.ruta[-1] == Estado(mapa.meta, 0b11)
    assert Estado(mapa.meta, 0b01) in resultado.ruta
    assert Counter(estado.posicion for estado in resultado.ruta)[mapa.meta] == 2
    assert resultado.expandidos == len(expansiones)
    assert expansiones[-1].estado == resultado.ruta[-1]
    assert sum(mapa.costo(estado.posicion) for estado in resultado.ruta[1:]) == resultado.costo_total
    assert all(b.posicion in mapa.vecinos(a.posicion) for a, b in zip(resultado.ruta, resultado.ruta[1:]))


def test_bfs_minimiza_pasos_y_dijkstra_y_astar_minimizan_costo():
    mapa = Mapa.desde_texto("S9G\n...")
    bfs, dijkstra, astar = (resolver(mapa, algoritmo) for algoritmo in ALGORITMOS)
    assert (bfs.pasos, bfs.costo_total) == (2, 10)
    assert (dijkstra.pasos, dijkstra.costo_total) == (4, 4)
    assert (astar.pasos, astar.costo_total) == (4, 4)


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_sin_ruta_si_el_alimento_esta_aislado(algoritmo):
    mapa = Mapa.desde_texto("S.G\n###\n.F.")
    resultado = resolver(mapa, algoritmo)
    assert not resultado.encontrado
    assert resultado.ruta == ()
    assert resultado.costo_total is None
    assert resultado.pasos is None
    assert resultado.expandidos == 3


def test_cota_heuristica_y_menos_expansiones_en_la_demostracion():
    mapa = Mapa.desde_texto(MAPA_DEMO)
    estimar = crear_heuristica(mapa)
    dijkstra = resolver(mapa, "dijkstra")
    astar = resolver(mapa, "astar")

    assert 0 < estimar(Estado(mapa.inicio)) <= dijkstra.costo_total
    costo_restante = astar.costo_total
    for i, estado in enumerate(astar.ruta):
        if i:
            costo_restante -= mapa.costo(estado.posicion)
        assert 0 <= estimar(estado) <= costo_restante
    assert estimar(astar.ruta[-1]) == 0
    assert astar.costo_total == dijkstra.costo_total
    assert astar.expandidos < dijkstra.expandidos


@pytest.mark.parametrize("texto", ("", "S.G\n..", "S?G", "SSG", "S.."))
def test_rechaza_mapas_invalidos(texto):
    with pytest.raises(ValueError):
        Mapa.desde_texto(texto)


def test_archivo_con_bom_y_costos_de_terreno(tmp_path):
    archivo = tmp_path / "terreno.txt"
    archivo.write_text("S~^FG\n.....\n", encoding="utf-8-sig")
    mapa = Mapa.desde_archivo(archivo)
    assert mapa.alimentos == ((3, 0),)
    assert (mapa.costo((1, 0)), mapa.costo((2, 0))) == (3, 5)
    assert resolver(mapa, "astar").costo_total == 6
