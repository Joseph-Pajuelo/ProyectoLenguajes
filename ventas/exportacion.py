"""Exportación de reportes a Excel (.xlsx) mediante openpyxl.

Módulo de entrada/salida: mantiene separada la generación de archivos Excel
de las funciones puras de limpieza y análisis.
"""

from __future__ import annotations

import io
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
import pandas as pd

from ventas.limpieza import resumir_limpieza

_FILL_ENCABEZADO = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
_FONT_ENCABEZADO = Font(bold=True, color="FFFFFF")


def _estilizar_hoja(hoja: openpyxl.worksheet.worksheet.Worksheet, formatos_columna: dict[str, str] | None = None) -> None:
    formatos = formatos_columna or {}
    encabezados = [celda.value for celda in hoja[1]]

    for celda in hoja[1]:
        celda.font = _FONT_ENCABEZADO
        celda.fill = _FILL_ENCABEZADO
        celda.alignment = Alignment(horizontal="center", vertical="center")

    for idx_col, titulo in enumerate(encabezados, start=1):
        letra = openpyxl.utils.get_column_letter(idx_col)
        formato = formatos.get(str(titulo))
        max_ancho = len(str(titulo or ""))

        for fila in range(2, hoja.max_row + 1):
            celda = hoja.cell(row=fila, column=idx_col)
            if formato and isinstance(celda.value, (int, float)):
                celda.number_format = formato
            texto = str(celda.value or "")
            if len(texto) > max_ancho:
                max_ancho = len(texto)

        hoja.column_dimensions[letra].width = min(max(max_ancho + 4, 12), 45)


def generar_excel_bytes(
    datos_limpios: pd.DataFrame,
    incidencias: pd.DataFrame,
    indicadores: dict[str, float],
    ventas_mensuales: pd.DataFrame,
    top_productos: pd.DataFrame,
    categorias: pd.DataFrame,
) -> bytes:
    """Construye el libro Excel completo en memoria y retorna sus bytes."""
    resumen = resumir_limpieza(datos_limpios, incidencias)

    resumen_df = pd.DataFrame(
        [
            {"Indicador": "Ingresos totales (u. m.)", "Valor": float(indicadores["ingresos_totales"])},
            {"Indicador": "Costos totales (u. m.)", "Valor": float(indicadores["costos_totales"])},
            {"Indicador": "Ganancia total (u. m.)", "Valor": float(indicadores["ganancia_total"])},
            {"Indicador": "Registros de entrada", "Valor": resumen["registros_entrada"]},
            {"Indicador": "Registros conservados", "Valor": resumen["registros_conservados"]},
            {"Indicador": "Registros descartados", "Valor": resumen["registros_descartados"]},
            {"Indicador": "Normalizaciones de texto", "Valor": resumen["normalizaciones"]},
        ]
    )

    datos_export = datos_limpios.copy()
    if not datos_export.empty and "fecha" in datos_export.columns:
        datos_export["fecha"] = pd.to_datetime(datos_export["fecha"]).dt.strftime("%Y-%m-%d")

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as escritor:
        resumen_df.to_excel(escritor, sheet_name="Resumen", index=False)
        ventas_mensuales.to_excel(escritor, sheet_name="Ventas por mes", index=False)
        top_productos.to_excel(escritor, sheet_name="Top productos", index=False)
        categorias.to_excel(escritor, sheet_name="Categorías", index=False)
        datos_export.to_excel(escritor, sheet_name="Datos limpios", index=False)
        incidencias.to_excel(escritor, sheet_name="Incidencias", index=False)

        libro = escritor.book
        _estilizar_hoja(libro["Resumen"])
        for fila in range(2, 5):
            libro["Resumen"].cell(row=fila, column=2).number_format = "#,##0.00"
        for fila in range(5, 9):
            libro["Resumen"].cell(row=fila, column=2).number_format = "#,##0"

        _estilizar_hoja(libro["Ventas por mes"], {"ingresos": "#,##0.00"})
        _estilizar_hoja(libro["Top productos"], {"unidades": "#,##0"})
        _estilizar_hoja(
            libro["Categorías"],
            {
                "unidades": "#,##0",
                "ingresos": "#,##0.00",
                "costos": "#,##0.00",
                "ganancia": "#,##0.00",
                "participacion_pct": "0.00",
            },
        )
        _estilizar_hoja(
            libro["Datos limpios"],
            {"cantidad": "#,##0", "precio": "#,##0.00", "costo": "#,##0.00"},
        )
        _estilizar_hoja(libro["Incidencias"], {"registro": "#,##0"})

    return buffer.getvalue()


def exportar_excel(
    datos_limpios: pd.DataFrame,
    incidencias: pd.DataFrame,
    indicadores: dict[str, float],
    ventas_mensuales: pd.DataFrame,
    top_productos: pd.DataFrame,
    categorias: pd.DataFrame,
    destino: Path,
) -> Path:
    """Guarda el reporte completo de ventas y auditoría en un archivo .xlsx."""
    ruta_destino = Path(destino)
    ruta_destino.parent.mkdir(parents=True, exist_ok=True)
    contenido = generar_excel_bytes(
        datos_limpios=datos_limpios,
        incidencias=incidencias,
        indicadores=indicadores,
        ventas_mensuales=ventas_mensuales,
        top_productos=top_productos,
        categorias=categorias,
    )
    ruta_destino.write_bytes(contenido)
    return ruta_destino
