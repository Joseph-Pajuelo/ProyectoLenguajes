"""Pruebas unitarias de la clase AnalizadorVentas."""

import pandas as pd
import pytest

from ventas.analisis import AnalizadorVentas
from ventas.limpieza import LimpiadorVentas


def _df_limpio_ejemplo() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "fecha": pd.to_datetime(["2026-01-10", "2026-01-15"]),
            "producto": ["Cuaderno", "Lapicero"],
            "categoría": ["Papelería", "Papelería"],
            "cantidad": [2, 3],
            "precio": [10.0, 5.0],
            "costo": [6.0, 2.0],
        }
    )


def test_analizador_indicadores_ejemplo_y_no_muta_entrada() -> None:
    datos = _df_limpio_ejemplo()
    copia = datos.copy(deep=True)

    analizador = AnalizadorVentas(datos)
    indicadores = analizador.calcular_indicadores()

    pd.testing.assert_frame_equal(datos, copia)
    assert indicadores["ingresos_totales"] == pytest.approx(35.0)
    assert indicadores["costos_totales"] == pytest.approx(18.0)
    assert indicadores["ganancia_total"] == pytest.approx(17.0)
    assert indicadores["margen_pct"] == pytest.approx(17.0 / 35.0 * 100.0)


def test_analizador_ventas_por_mes_rellena_ceros_intermedios() -> None:
    datos = pd.DataFrame(
        {
            "fecha": pd.to_datetime(["2026-03-05", "2026-01-20", "2026-01-10"]),
            "producto": ["A", "B", "A"],
            "categoría": ["Cat", "Cat", "Cat"],
            "cantidad": [2, 1, 3],
            "precio": [15.0, 20.0, 10.0],
            "costo": [5.0, 10.0, 5.0],
        }
    )
    tabla = AnalizadorVentas(datos).ventas_por_mes()
    assert list(tabla.columns) == ["mes", "ingresos"]
    assert list(tabla["mes"]) == ["2026-01", "2026-02", "2026-03"]
    assert list(tabla["ingresos"]) == pytest.approx([50.0, 0.0, 30.0])


def test_analizador_productos_mas_vendidos_desempata_y_valida_limite() -> None:
    datos = pd.DataFrame(
        {
            "fecha": pd.to_datetime(
                ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05", "2026-01-06", "2026-01-07"]
            ),
            "producto": ["Zeta", "Alfa", "Beta", "Gamma", "Delta", "Epsilon", "Alfa"],
            "categoría": ["Cat"] * 7,
            "cantidad": [5, 3, 5, 2, 4, 1, 2],
            "precio": [10.0] * 7,
            "costo": [5.0] * 7,
        }
    )
    analizador = AnalizadorVentas(datos)
    top = analizador.productos_mas_vendidos()

    assert list(top["producto"]) == ["Alfa", "Beta", "Zeta", "Delta", "Gamma"]
    assert list(top["unidades"]) == [5, 5, 5, 4, 2]
    assert list(analizador.productos_mas_vendidos(limite=2)["producto"]) == ["Alfa", "Beta"]

    with pytest.raises(ValueError):
        analizador.productos_mas_vendidos(limite=0)


def test_analizador_por_categoria_calcula_totales_y_participacion() -> None:
    datos = pd.DataFrame(
        {
            "fecha": pd.to_datetime(["2026-01-10", "2026-01-11", "2026-01-12"]),
            "producto": ["Cuaderno", "Lapicero", "Mouse"],
            "categoría": ["Papelería", "Papelería", "Tecnología"],
            "cantidad": [2, 3, 1],
            "precio": [10.0, 5.0, 65.0],
            "costo": [6.0, 2.0, 40.0],
        }
    )

    tabla = AnalizadorVentas(datos).analisis_por_categoria()
    assert list(tabla["categoría"]) == ["Tecnología", "Papelería"]
    assert list(tabla["unidades"]) == [1, 5]
    assert list(tabla["ingresos"]) == pytest.approx([65.0, 35.0])
    assert list(tabla["costos"]) == pytest.approx([40.0, 18.0])
    assert list(tabla["ganancia"]) == pytest.approx([25.0, 17.0])
    assert list(tabla["participacion_pct"]) == pytest.approx([65.0, 35.0])


def test_analizador_soporta_tabla_vacia_sin_fallar() -> None:
    analizador = AnalizadorVentas(LimpiadorVentas.dataframe_limpio_vacio())

    assert analizador.calcular_indicadores() == {
        "ingresos_totales": 0.0,
        "costos_totales": 0.0,
        "ganancia_total": 0.0,
        "margen_pct": 0.0,
    }
    assert analizador.ventas_por_mes().empty
    assert analizador.productos_mas_vendidos().empty
    assert analizador.analisis_por_categoria().empty
