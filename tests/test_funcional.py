"""Pruebas unitarias de la capa funcional, pipelines y estadísticas con NumPy."""

import numpy as np
import pandas as pd
import pytest

from ventas import GestorVentas, Venta
from ventas.funcional import (
    analisis_por_categoria_puro,
    aplicar_pipeline,
    calcular_estadisticas_numpy,
    calcular_indicadores_puro,
    componer,
    crear_filtro_categoria,
    crear_filtro_margen_minimo,
    filtrar_ventas,
    productos_mas_vendidos_puro,
    resumir_ventas_funcional,
    ventas_por_mes_puro,
)


def _df_ejemplo_funcional() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "fecha": pd.to_datetime(["2026-01-10", "2026-01-15", "2026-03-02", "2026-03-05"]),
            "producto": ["Cuaderno", "Lapicero", "Mouse", "Cable"],
            "categoría": ["Papelería", "Papelería", "Tecnología", "Accesorios"],
            "cantidad": [2, 3, 1, 2],
            "precio": [10.0, 5.0, 40.0, 4.0],
            "costo": [6.0, 2.0, 25.0, 6.0],  # Cable genera pérdida válida: 8 - 12 = -4
        }
    )


def test_funciones_puras_no_mutan_dataframe_entrada() -> None:
    datos = _df_ejemplo_funcional()
    respaldo = datos.copy(deep=True)

    _ = calcular_indicadores_puro(datos)
    _ = calcular_estadisticas_numpy(datos)
    _ = ventas_por_mes_puro(datos)
    _ = productos_mas_vendidos_puro(datos, limite=3)
    _ = analisis_por_categoria_puro(datos)
    _ = aplicar_pipeline(datos, crear_filtro_categoria(["Papelería"]))

    pd.testing.assert_frame_equal(datos, respaldo)


def test_calcular_estadisticas_numpy_con_datos_comprobables_y_vacio() -> None:
    datos = _df_ejemplo_funcional()
    # Ingresos por línea: [20.0, 15.0, 40.0, 8.0]
    # Ganancias por línea: [8.0, 9.0, 15.0, -4.0] -> promedio = 7.0
    stats = calcular_estadisticas_numpy(datos)

    ingresos_esperados = np.array([20.0, 15.0, 40.0, 8.0])
    assert stats["ticket_promedio"] == pytest.approx(float(np.mean(ingresos_esperados)))
    assert stats["ticket_mediana"] == pytest.approx(float(np.median(ingresos_esperados)))
    assert stats["ticket_desv_std"] == pytest.approx(float(np.std(ingresos_esperados, ddof=0)))
    assert stats["ticket_min"] == pytest.approx(8.0)
    assert stats["ticket_max"] == pytest.approx(40.0)
    assert stats["percentil_25"] == pytest.approx(float(np.percentile(ingresos_esperados, 25)))
    assert stats["percentil_75"] == pytest.approx(float(np.percentile(ingresos_esperados, 75)))
    assert stats["percentil_90"] == pytest.approx(float(np.percentile(ingresos_esperados, 90)))
    assert stats["ganancia_promedio"] == pytest.approx(7.0)
    assert stats["ventas_rentables"] == 3
    assert stats["ventas_con_perdida"] == 1
    assert stats["tasa_rentabilidad_pct"] == pytest.approx(75.0)

    vacio = calcular_estadisticas_numpy(datos.iloc[0:0])
    assert vacio["ticket_promedio"] == 0.0
    assert vacio["ventas_rentables"] == 0
    assert vacio["ventas_con_perdida"] == 0


def test_componer_y_aplicar_pipeline_con_closure_categoria() -> None:
    transformar = componer(lambda x: x + 2, lambda x: x * 3)
    assert transformar(4) == 18
    assert componer()(10) == 10

    datos = _df_ejemplo_funcional()
    filtrado = aplicar_pipeline(datos, crear_filtro_categoria(["Papelería", "Tecnología"]))
    assert len(filtrado) == 3
    assert set(filtrado["categoría"]) == {"Papelería", "Tecnología"}


def test_filtrar_ventas_y_resumir_con_map_reduce_coincide_con_analizador() -> None:
    gestor = GestorVentas()
    gestor.agregar_venta_manual("2026-01-10", "Cuaderno", "Papelería", "2", "10", "6")
    gestor.agregar_venta_manual("2026-01-15", "Lapicero", "Papelería", "3", "5", "2")
    gestor.agregar_venta_manual("2026-01-18", "Promo", "Hogar", "1", "10", "9")  # margen 10%

    ventas = gestor.limpiador.ventas_validas
    assert all(isinstance(v, Venta) for v in ventas)

    rentables = filtrar_ventas(ventas, crear_filtro_margen_minimo(40.0))
    assert isinstance(rentables, tuple)
    assert [v.producto for v in rentables] == ["Cuaderno", "Lapicero"]

    resumen_funcional = gestor.obtener_resumen_funcional_objetos()
    indicadores_oo = gestor.obtener_analizador().calcular_indicadores()
    assert resumen_funcional["ingresos_totales"] == pytest.approx(indicadores_oo["ingresos_totales"])
    assert resumen_funcional["costos_totales"] == pytest.approx(indicadores_oo["costos_totales"])
    assert resumen_funcional["ganancia_total"] == pytest.approx(indicadores_oo["ganancia_total"])
    assert resumen_funcional["margen_pct"] == pytest.approx(indicadores_oo["margen_pct"])

    resumen_vacio = resumir_ventas_funcional([])
    assert resumen_vacio == {
        "ingresos_totales": 0.0,
        "costos_totales": 0.0,
        "ganancia_total": 0.0,
        "margen_pct": 0.0,
    }


def test_gestor_filtro_categorias_usa_pipeline_funcional() -> None:
    gestor = GestorVentas()
    gestor.agregar_venta_manual("2026-01-10", "Cuaderno", "Papelería", "2", "10", "6")
    gestor.agregar_venta_manual("2026-01-11", "Mouse", "Tecnología", "1", "50", "30")

    analizador_tech = gestor.obtener_analizador(["Tecnología"])
    ind = analizador_tech.calcular_indicadores()
    assert ind["ingresos_totales"] == pytest.approx(50.0)
    assert ind["ganancia_total"] == pytest.approx(20.0)
