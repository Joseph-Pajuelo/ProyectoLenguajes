"""Pruebas unitarias de exportación de resultados a Excel."""

import io
from pathlib import Path

import openpyxl
import pandas as pd

from ventas.analisis import (
    analisis_por_categoria,
    calcular_indicadores,
    productos_mas_vendidos,
    ventas_por_mes,
)
from ventas.exportacion import exportar_excel, generar_excel_bytes
from ventas.limpieza import COLUMNAS_INCIDENCIAS, COLUMNAS_OBLIGATORIAS


def test_exportar_excel_crea_libro_con_hojas_y_valores_esperados(tmp_path: Path) -> None:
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
        columns=list(COLUMNAS_INCIDENCIAS),
    )
    indicadores = calcular_indicadores(datos_limpios)
    mensual = ventas_por_mes(datos_limpios)
    top_productos = productos_mas_vendidos(datos_limpios)
    categorias = analisis_por_categoria(datos_limpios)

    destino = tmp_path / "resultados" / "reporte_ventas.xlsx"
    ruta = exportar_excel(
        datos_limpios=datos_limpios,
        incidencias=incidencias,
        indicadores=indicadores,
        ventas_mensuales=mensual,
        top_productos=top_productos,
        categorias=categorias,
        destino=destino,
    )

    assert ruta == destino
    assert destino.exists()
    assert destino.stat().st_size > 0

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
    valores_resumen = {hoja_resumen.cell(r, 1).value: hoja_resumen.cell(r, 2).value for r in range(2, 9)}
    assert valores_resumen["Ingresos totales (u. m.)"] == 35.0
    assert valores_resumen["Costos totales (u. m.)"] == 18.0
    assert valores_resumen["Ganancia total (u. m.)"] == 17.0
    assert valores_resumen["Registros conservados"] == 2
    assert valores_resumen["Registros descartados"] == 1


def test_generar_excel_bytes_funciona_con_datos_vacios() -> None:
    vacio = pd.DataFrame(
        {
            "fecha": pd.Series(dtype="datetime64[us]"),
            "producto": pd.Series(dtype="str"),
            "categoría": pd.Series(dtype="str"),
            "cantidad": pd.Series(dtype="int64"),
            "precio": pd.Series(dtype="float64"),
            "costo": pd.Series(dtype="float64"),
        },
        columns=list(COLUMNAS_OBLIGATORIAS),
    )
    incidencias = pd.DataFrame(columns=list(COLUMNAS_INCIDENCIAS))

    contenido = generar_excel_bytes(
        datos_limpios=vacio,
        incidencias=incidencias,
        indicadores={"ingresos_totales": 0.0, "costos_totales": 0.0, "ganancia_total": 0.0},
        ventas_mensuales=pd.DataFrame({"mes": pd.Series(dtype="str"), "ingresos": pd.Series(dtype="float64")}),
        top_productos=pd.DataFrame({"producto": pd.Series(dtype="str"), "unidades": pd.Series(dtype="int64")}),
        categorias=pd.DataFrame(
            {
                "categoría": pd.Series(dtype="str"),
                "unidades": pd.Series(dtype="int64"),
                "ingresos": pd.Series(dtype="float64"),
                "costos": pd.Series(dtype="float64"),
                "ganancia": pd.Series(dtype="float64"),
                "participacion_pct": pd.Series(dtype="float64"),
            }
        ),
    )

    assert contenido[:2] == b"PK"
    wb = openpyxl.load_workbook(io.BytesIO(contenido))
    assert "Resumen" in wb.sheetnames
    assert "Incidencias" in wb.sheetnames
