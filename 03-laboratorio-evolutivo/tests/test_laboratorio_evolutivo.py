from math import isclose

import pytest

from evolutivo.ga import Configuracion, decodificar, optimizar
from evolutivo.graficas import guardar_convergencia
from evolutivo.objetivos import OBJETIVOS, sphere


@pytest.mark.parametrize("objetivo", OBJETIVOS.values(), ids=OBJETIVOS.keys())
def test_funciones_clasicas(objetivo):
    assert objetivo.funcion((0.0, 0.0)) == pytest.approx(0)
    assert objetivo.funcion((1.0, 0.5)) > 0


def test_decodificacion_con_intervalos_por_variable():
    limites = ((-4.0, 2.0), (10.0, 13.0), (-2.0, 1.0))
    assert decodificar((0, 0, 1, 1, 0, 1), limites, 2) == (-4.0, 13.0, -1.0)
    with pytest.raises(ValueError):
        decodificar((0, 1), limites, 2)


@pytest.mark.parametrize(
    ("representacion", "cruce"), (("binaria", "un-punto"), ("real", "blx"), ("real", "aritmetico")),
)
def test_convergencia_y_estadisticas_reproducibles(representacion, cruce):
    limites = ((-5.12, 5.12), (-3.0, 3.0))
    config = Configuracion(representacion=representacion, cruce=cruce, generaciones=40, semilla=42)
    resultado = optimizar(sphere, limites, config)
    assert resultado == optimizar(sphere, limites, config)
    historial = resultado.historial
    assert [registro.numero for registro in historial] == list(range(41))
    assert resultado.fitness == historial[-1].mejor < historial[0].mejor
    assert isclose(resultado.fitness, sphere(resultado.punto))
    assert historial[0].diversidad > 0
    assert all(0 <= g.diversidad <= 1 and g.mejor <= g.promedio + 1e-12 for g in historial)
    assert all(b.mejor <= a.mejor for a, b in zip(historial, historial[1:]))
    assert all(a <= x <= b for x, (a, b) in zip(resultado.punto, limites))


def test_un_bit_en_una_variable():
    config = Configuracion(representacion="binaria", bits_por_variable=1, generaciones=3, semilla=7)
    resultado = optimizar(sphere, [(0, 1)], config)
    assert resultado.punto == (0.0,)
    assert resultado.fitness == 0


def test_rechaza_cruce_incompatible_y_limites_invalidos():
    with pytest.raises(ValueError, match="incompatible"):
        Configuracion(representacion="binaria", cruce="blx")
    with pytest.raises(ValueError, match="límites"):
        optimizar(sphere, [(1, 1)], Configuracion())


def test_exporta_grafica_de_convergencia(tmp_path):
    config = Configuracion(generaciones=2, semilla=3)
    archivo = tmp_path / "curvas.png"
    guardar_convergencia(optimizar(sphere, [(-2, 2)], config), archivo, "Convergencia")
    assert archivo.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
