"""Pruebas de integración de GestorVentas, MenuConsola y flujo completo."""

import builtins
from pathlib import Path

import pytest

from main import ejecutar_flujo_completo, main
from scripts.generar_datos import generar_datos_ventas
from ventas import GestorVentas


def test_gestor_ingesta_manual_valida_y_rechaza_errores() -> None:
    gestor = GestorVentas()

    assert gestor.agregar_venta_manual("2026-05-10", "  Cuaderno  ", "Papelería", "2", "10", "6")
    assert not gestor.agregar_venta_manual("2026-02-30", "Mouse", "Tecnología", "0", "-5", "3")
    assert gestor.agregar_venta_manual("2026-05-12", "Lapicero", "Papelería", "3", "5", "2")

    resumen = gestor.obtener_resumen_calidad()
    assert resumen["registros_entrada"] == 3
    assert resumen["registros_conservados"] == 2
    assert resumen["registros_descartados"] == 1
    assert resumen["normalizaciones"] == 1

    indicadores = gestor.obtener_analizador().calcular_indicadores()
    assert indicadores["ingresos_totales"] == pytest.approx(35.0)
    assert indicadores["costos_totales"] == pytest.approx(18.0)
    assert indicadores["ganancia_total"] == pytest.approx(17.0)

    gestor.vaciar()
    assert gestor.obtener_resumen_calidad()["registros_entrada"] == 0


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
    assert "No quedaron registros válidos" in salida


def test_menu_consola_ingresa_venta_manual_analiza_y_sale(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    entradas = iter(
        ["1", "2026-05-10", "Cuaderno", "Papelería", "2", "10.0", "6.0", "4", "0"]
    )
    monkeypatch.setattr(builtins, "input", lambda _prompt="": next(entradas))

    codigo = main([])
    salida = capsys.readouterr().out

    assert codigo == 0
    assert "Venta registrada correctamente." in salida
    assert "Cuaderno" in salida
    assert "20.00" in salida
