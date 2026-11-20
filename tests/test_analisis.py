"""Pruebas unitarias de funciones puras de análisis de ventas."""

import pandas as pd
import pytest

from ventas.analisis import (
    analisis_por_categoria,
    calcular_indicadores,
    productos_mas_vendidos,
    ventas_por_mes,
)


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


def test_calcular_indicadores_ejemplo_diseno_y_pureza() -> None:
    datos = _df_limpio_ejemplo()
    copia = datos.copy(deep=True)

    indicadores = calcular_indicadores(datos)

    pd.testing.assert_frame_equal(datos, copia)
    assert indicadores["ingresos_totales"] == pytest.approx(35.0)
    assert indicadores["costos_totales"] == pytest.approx(18.0)
    assert indicadores["ganancia_total"] == pytest.approx(17.0)


def test_calcular_indicadores_soporta_perdida_valida_y_precision_sin_redondeo_previo() -> None:
    datos = pd.DataFrame(
        {
            "fecha": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "producto": ["Promo", "Otro"],
            "categoría": ["General", "General"],
            "cantidad": [1, 1],
            "precio": [1.004, 1.004],
            "costo": [3.0, 0.0],
        }
    )

    indicadores = calcular_indicadores(datos)
    assert indicadores["ingresos_totales"] == pytest.approx(2.008)
    assert indicadores["costos_totales"] == pytest.approx(3.0)
    assert indicadores["ganancia_total"] == pytest.approx(-0.992)


def test_ventas_por_mes_ordena_y_rellena_meses_intermedios_con_cero() -> None:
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
    copia = datos.copy(deep=True)

    tabla = ventas_por_mes(datos)

    pd.testing.assert_frame_equal(datos, copia)
    assert list(tabla.columns) == ["mes", "ingresos"]
    assert list(tabla["mes"]) == ["2026-01", "2026-02", "2026-03"]
    assert list(tabla["ingresos"]) == pytest.approx([50.0, 0.0, 30.0])


def test_productos_mas_vendidos_ordena_desc_y_desempata_alfabeticamente() -> None:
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
    copia = datos.copy(deep=True)

    top = productos_mas_vendidos(datos)
    pd.testing.assert_frame_equal(datos, copia)

    assert list(top.columns) == ["producto", "unidades"]
    # Alfa=5, Beta=5, Zeta=5 (empate -> Alfa, Beta, Zeta), Delta=4, Gamma=2 (5 primeros; Epsilon=1 queda fuera)
    assert list(top["producto"]) == ["Alfa", "Beta", "Zeta", "Delta", "Gamma"]
    assert list(top["unidades"]) == [5, 5, 5, 4, 2]

    top_2 = productos_mas_vendidos(datos, limite=2)
    assert list(top_2["producto"]) == ["Alfa", "Beta"]


def test_productos_mas_vendidos_rechaza_limite_no_positivo() -> None:
    datos = _df_limpio_ejemplo()
    with pytest.raises(ValueError):
        productos_mas_vendidos(datos, limite=0)
    with pytest.raises(ValueError):
        productos_mas_vendidos(datos, limite=-3)


def test_funciones_analisis_soportan_tabla_vacia_sin_fallar() -> None:
    vacio = pd.DataFrame(
        {
            "fecha": pd.Series(dtype="datetime64[us]"),
            "producto": pd.Series(dtype="str"),
            "categoría": pd.Series(dtype="str"),
            "cantidad": pd.Series(dtype="int64"),
            "precio": pd.Series(dtype="float64"),
            "costo": pd.Series(dtype="float64"),
        }
    )

    indicadores = calcular_indicadores(vacio)
    assert indicadores == {"ingresos_totales": 0.0, "costos_totales": 0.0, "ganancia_total": 0.0}

    mensual = ventas_por_mes(vacio)
    assert mensual.empty
    assert list(mensual.columns) == ["mes", "ingresos"]

    productos = productos_mas_vendidos(vacio)
    assert productos.empty
    assert list(productos.columns) == ["producto", "unidades"]

    categorias = analisis_por_categoria(vacio)
    assert categorias.empty
    assert list(categorias.columns) == [
        "categoría",
        "unidades",
        "ingresos",
        "costos",
        "ganancia",
        "participacion_pct",
    ]


def test_analisis_por_categoria_calcula_totales_margen_y_pureza() -> None:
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
    copia = datos.copy(deep=True)

    tabla = analisis_por_categoria(datos)

    pd.testing.assert_frame_equal(datos, copia)
    assert list(tabla.columns) == [
        "categoría",
        "unidades",
        "ingresos",
        "costos",
        "ganancia",
        "participacion_pct",
    ]
    # Tecnología: ingresos=65, costos=40, ganancia=25, unidades=1, 65%
    # Papelería: ingresos=35, costos=18, ganancia=17, unidades=5, 35%
    assert list(tabla["categoría"]) == ["Tecnología", "Papelería"]
    assert list(tabla["unidades"]) == [1, 5]
    assert list(tabla["ingresos"]) == pytest.approx([65.0, 35.0])
    assert list(tabla["costos"]) == pytest.approx([40.0, 18.0])
    assert list(tabla["ganancia"]) == pytest.approx([25.0, 17.0])
    assert list(tabla["participacion_pct"]) == pytest.approx([65.0, 35.0])


def test_analisis_por_categoria_maneja_ingresos_totales_cero() -> None:
    datos = pd.DataFrame(
        {
            "fecha": pd.to_datetime(["2026-01-10", "2026-01-11"]),
            "producto": ["Promo A", "Promo B"],
            "categoría": ["Beta", "Alfa"],
            "cantidad": [2, 1],
            "precio": [0.0, 0.0],
            "costo": [1.0, 2.0],
        }
    )

    tabla = analisis_por_categoria(datos)
    assert list(tabla["categoría"]) == ["Alfa", "Beta"]
    assert list(tabla["ganancia"]) == pytest.approx([-2.0, -2.0])
    assert list(tabla["participacion_pct"]) == pytest.approx([0.0, 0.0])
