from itertools import combinations
from random import Random

import pytest

from n_reinas_ga import (
    colisiones_diagonales, cruce_ox, cruce_pmx, guardar_tablero, mutar_intercambio, resolver, tablero_texto,
)


@pytest.mark.parametrize("cruce", (cruce_ox, cruce_pmx))
def test_cruces_preservan_segmento_y_permutacion(cruce):
    padre = (0, 1, 2, 3, 4, 5, 6, 7)
    madre = (6, 1, 2, 5, 0, 7, 3, 4)
    for inicio, fin in combinations(range(len(padre) + 1), 2):
        hijo = cruce(padre, madre, inicio, fin)
        assert sorted(hijo) == list(padre)
        assert hijo[inicio:fin] == padre[inicio:fin]
    assert cruce_ox(padre, madre, 2, 5) == (5, 0, 2, 3, 4, 7, 6, 1)
    assert cruce_pmx(padre, madre, 2, 5) == (6, 1, 2, 3, 4, 7, 5, 0)


def test_mutacion_intercambia_exactamente_dos_genes():
    original = tuple(range(8))
    mutado = mutar_intercambio(original, Random(7))
    assert sorted(mutado) == list(original)
    assert sum(a != b for a, b in zip(original, mutado)) == 2


def test_cuenta_pares_y_no_casillas_en_conflicto():
    assert colisiones_diagonales((0, 1, 2, 3)) == 6
    assert colisiones_diagonales((1, 3, 0, 2)) == 0


@pytest.mark.parametrize(("n", "cruce"), ((1, "ox"), (8, "ox"), (12, "pmx")))
def test_resuelve_y_dibuja_el_tablero(n, cruce):
    resultado = resolver(n, cruce=cruce, semilla=42)
    assert resultado.resuelto
    assert sorted(resultado.tablero) == list(range(n))
    assert all(abs(i - j) != abs(resultado.tablero[i] - resultado.tablero[j])
               for i, j in combinations(range(n), 2))
    assert tablero_texto(resultado.tablero).count("Q") == n


def test_devuelve_mejor_tablero_cuando_se_agota_el_presupuesto():
    resultado = resolver(12, poblacion=4, generaciones=0, semilla=1)
    assert not resultado.resuelto
    assert resultado.generacion == 0
    assert resultado.colisiones == colisiones_diagonales(resultado.tablero)


def test_n_sin_solucion():
    with pytest.raises(ValueError, match="no tienen solución"):
        resolver(3)


def test_exporta_tablero(tmp_path):
    archivo = tmp_path / "tablero.png"
    guardar_tablero(resolver(8, semilla=42), archivo)
    assert archivo.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
