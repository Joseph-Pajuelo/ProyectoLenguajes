"""Pruebas de integración completa del sistema de ventas y su punto de entrada."""

import builtins
from pathlib import Path

import pytest

from main import ejecutar_flujo_completo, main
from scripts.generar_datos import generar_datos_ventas
from ventas import (
    CargadorDatos,
    analisis_por_categoria,
    calcular_indicadores,
    exportar_excel,
    graficar_categorias,
    graficar_productos,
    graficar_ventas_mensuales,
    limpiar_datos,
    productos_mas_vendidos,
    ventas_por_mes,
)


def test_integracion_csv_pequeno_a_indicadores_y_graficos(tmp_path: Path) -> None:
    ruta_csv = tmp_path / "ventas_pequenas.csv"
    ruta_csv.write_text(
        "fecha,producto,categoría,cantidad,precio,costo\n"
        "2026-01-10,  Cuaderno  ,Papelería,2,10.0,6.0\n"
        "2026-03-15,Lapicero,Papelería,3,5.0,2.0\n"
        "2026-02-30,Invalido,Papelería,0,-1,1\n"
        "2026-03-15,Lapicero,Papelería,3,5.0,2.0\n",
        encoding="utf-8",
    )

    limpios, incidencias = CargadorDatos(ruta_csv).cargar_y_limpiar()
    assert len(limpios) == 2

    indicadores = calcular_indicadores(limpios)
    assert indicadores["ingresos_totales"] == pytest.approx(35.0)
    assert indicadores["costos_totales"] == pytest.approx(18.0)
    assert indicadores["ganancia_total"] == pytest.approx(17.0)

    mensual = ventas_por_mes(limpios)
    assert list(mensual["mes"]) == ["2026-01", "2026-02", "2026-03"]
    assert list(mensual["ingresos"]) == pytest.approx([20.0, 0.0, 15.0])

    top = productos_mas_vendidos(limpios)
    assert list(top["producto"]) == ["Lapicero", "Cuaderno"]

    g_mes = graficar_ventas_mensuales(mensual, tmp_path / "graficos" / "ventas_mensuales.png")
    g_prod = graficar_productos(top, tmp_path / "graficos" / "top_productos.png")
    assert g_mes.exists() and g_mes.stat().st_size > 0
    assert g_prod.exists() and g_prod.stat().st_size > 0
    assert not incidencias.empty


def test_integracion_flujo_completo_con_datos_generados(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ruta_csv = tmp_path / "datos" / "ventas_ficticias.csv"
    generar_datos_ventas(destino=ruta_csv, total_registros=600, semilla=42)

    dir_graficos = tmp_path / "graficos"
    resultado = ejecutar_flujo_completo(ruta_csv=ruta_csv, dir_graficos=dir_graficos)

    salida = capsys.readouterr().out
    assert resultado["registros_entrada"] == 600
    assert resultado["registros_conservados"] > 0
    assert resultado["registros_descartados"] > 0
    assert (dir_graficos / "ventas_mensuales.png").exists()
    assert (dir_graficos / "top_productos.png").exists()
    assert (dir_graficos / "ventas_por_categoria.png").exists()
    assert (tmp_path / "reporte_ventas.xlsx").exists()
    assert "Ingresos totales" in salida
    assert "Ganancia total" in salida
    assert "Análisis por categoría" in salida


def test_flujo_sin_filas_validas_advierte_y_no_genera_graficos(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ruta_csv = tmp_path / "solo_invalidos.csv"
    ruta_csv.write_text(
        "fecha,producto,categoría,cantidad,precio,costo\n"
        "2026-02-30,Mouse,Tecnología,0,-10,-5\n",
        encoding="utf-8",
    )

    dir_graficos = tmp_path / "graficos"
    resultado = ejecutar_flujo_completo(ruta_csv=ruta_csv, dir_graficos=dir_graficos)

    salida = capsys.readouterr().out
    assert resultado["registros_conservados"] == 0
    assert resultado["registros_descartados"] == 1
    assert not (dir_graficos / "ventas_mensuales.png").exists()
    assert not (dir_graficos / "top_productos.png").exists()
    assert not (dir_graficos / "ventas_por_categoria.png").exists()
    assert "No quedaron registros válidos" in salida


def test_menu_interactivo_carga_analiza_y_sale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ruta_csv = tmp_path / "ventas.csv"
    ruta_csv.write_text(
        "fecha,producto,categoría,cantidad,precio,costo\n"
        "2026-01-10,Cuaderno,Papelería,2,10.0,6.0\n",
        encoding="utf-8",
    )

    entradas = iter(["1", str(ruta_csv), "3", "4", "8", "0"])
    monkeypatch.setattr(builtins, "input", lambda _prompt="": next(entradas))

    codigo = main([])
    salida = capsys.readouterr().out

    assert codigo == 0
    assert "Cuaderno" in salida
    assert "Papelería" in salida
    assert "20.00" in salida
