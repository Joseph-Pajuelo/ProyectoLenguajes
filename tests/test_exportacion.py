"""Pruebas unitarias de la clase ExportadorExcel."""

import io
from pathlib import Path

import openpyxl
import pandas as pd

from ventas.analisis import AnalizadorVentas
from ventas.exportacion import ExportadorExcel
from ventas.limpieza import LimpiadorVentas


def test_exportador_excel_crea_libro_con_hojas_y_valores(tmp_path: Path) -> None:
    datos_limpios = pd.DataFrame(
        {
            "fecha": pd.to_datetime(["2026-01-10", "2026-01-15"]),
            "producto": ["Cuaderno", "Lapicero"],
            "categoría": ["Papelería", "Papelería"],
            "cantidad": [2, 3],
            "precio": [10.0, 5.0],
            "costo": [6.0, 2.0],
        }
    )
    incidencias = pd.DataFrame(
        [
            {
                "registro": 3,
                "campo": "precio",
                "valor_original": "-5",
                "motivo": "Precio negativo no permitido",
                "accion": "Fila descartada",
            }
        ],
        columns=list(LimpiadorVentas.COLUMNAS_INCIDENCIAS),
    )

    analizador = AnalizadorVentas(datos_limpios)
    resumen = {
        "registros_entrada": 3,
        "registros_conservados": 2,
        "registros_descartados": 1,
        "normalizaciones": 0,
    }

    destino = tmp_path / "resultados" / "reporte_ventas.xlsx"
    ruta = ExportadorExcel(destino).exportar(analizador, incidencias, resumen)

    assert ruta == destino
    assert destino.exists()
    wb = openpyxl.load_workbook(destino)
    assert wb.sheetnames == [
        "Resumen",
        "Ventas por mes",
        "Top productos",
        "Categorías",
        "Datos limpios",
        "Incidencias",
    ]
    hoja_resumen = wb["Resumen"]
    valores = {hoja_resumen.cell(r, 1).value: hoja_resumen.cell(r, 2).value for r in range(2, 9)}
    assert valores["Ingresos totales (u. m.)"] == 35.0
    assert valores["Costos totales (u. m.)"] == 18.0
    assert valores["Ganancia total (u. m.)"] == 17.0
    assert valores["Registros conservados"] == 2
    assert valores["Registros descartados"] == 1


def test_exportador_excel_genera_bytes_con_datos_vacios(tmp_path: Path) -> None:
    analizador = AnalizadorVentas(LimpiadorVentas.dataframe_limpio_vacio())
    incidencias = LimpiadorVentas.dataframe_incidencias_vacio()
    resumen = {
        "registros_entrada": 0,
        "registros_conservados": 0,
        "registros_descartados": 0,
        "normalizaciones": 0,
    }

    contenido = ExportadorExcel(tmp_path / "vacio.xlsx").generar_bytes(
        analizador, incidencias, resumen
    )
    assert contenido[:2] == b"PK"
    wb = openpyxl.load_workbook(io.BytesIO(contenido))
    assert "Resumen" in wb.sheetnames
    assert "Incidencias" in wb.sheetnames
