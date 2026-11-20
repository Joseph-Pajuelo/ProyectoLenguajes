"""Pruebas del generador reproducible de ventas ficticias."""

import csv
from pathlib import Path

import pytest

from scripts.generar_datos import generar_datos_ventas


def test_genera_csv_reproducible_en_rango_valido(tmp_path: Path) -> None:
    destino_a = tmp_path / "ventas_a.csv"
    destino_b = tmp_path / "ventas_b.csv"

    resumen_a = generar_datos_ventas(destino=destino_a, total_registros=750, semilla=42)
    resumen_b = generar_datos_ventas(destino=destino_b, total_registros=750, semilla=42)

    assert resumen_a["total_registros"] == 750
    assert 500 <= resumen_a["total_registros"] <= 1000
    assert destino_a.read_text(encoding="utf-8") == destino_b.read_text(encoding="utf-8")

    with destino_a.open("r", encoding="utf-8", newline="") as f:
        filas = list(csv.reader(f))

    assert filas[0] == ["fecha", "producto", "categoría", "cantidad", "precio", "costo"]
    assert len(filas) - 1 == 750


def test_generador_rechaza_cantidad_fuera_de_rango(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        generar_datos_ventas(destino=tmp_path / "v.csv", total_registros=200)

    with pytest.raises(ValueError):
        generar_datos_ventas(destino=tmp_path / "v.csv", total_registros=1200)


def test_generador_incluye_varios_meses_y_errores_documentados(tmp_path: Path) -> None:
    destino = tmp_path / "ventas.csv"
    resumen = generar_datos_ventas(destino=destino, total_registros=750, semilla=42)

    errores = resumen["errores_insertados"]
    assert errores["espacios_externos"] > 0
    assert errores["campos_vacios"] > 0
    assert errores["fechas_invalidas"] > 0
    assert errores["cantidades_invalidas"] > 0
    assert errores["importes_invalidos"] > 0
    assert errores["multiples_errores_fila"] > 0
    assert errores["duplicados"] > 0
    assert errores["perdida_valida"] > 0

    with destino.open("r", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))

    meses = {
        fila["fecha"][:7]
        for fila in filas
        if len(fila["fecha"]) == 10 and fila["fecha"][4] == "-" and fila["fecha"][7] == "-"
    }
    assert len(meses) >= 4
