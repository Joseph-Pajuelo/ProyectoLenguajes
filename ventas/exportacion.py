"""Exportación de reportes a Excel (.xlsx) mediante la clase ExportadorExcel."""

from __future__ import annotations

import io
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
import pandas as pd

from ventas.analisis import AnalizadorVentas


class ExportadorExcel:
    """Construye y guarda el libro Excel con los resultados de análisis y auditoría."""

    _FILL_ENCABEZADO = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    _FONT_ENCABEZADO = Font(bold=True, color="FFFFFF")

    def __init__(self, ruta_destino: Path) -> None:
        self.ruta_destino: Path = Path(ruta_destino)

    def _estilizar_hoja(
        self,
        hoja: openpyxl.worksheet.worksheet.Worksheet,
        formatos_columna: dict[str, str] | None = None,
    ) -> None:
        formatos: dict[str, str] = formatos_columna or {}
        encabezados = [celda.value for celda in hoja[1]]

        for celda in hoja[1]:
            celda.font = self._FONT_ENCABEZADO
            celda.fill = self._FILL_ENCABEZADO
            celda.alignment = Alignment(horizontal="center", vertical="center")

        for idx_col, titulo in enumerate(encabezados, start=1):
            letra: str = openpyxl.utils.get_column_letter(idx_col)
            formato: str | None = formatos.get(str(titulo))
            max_ancho: int = len(str(titulo or ""))

            for fila in range(2, hoja.max_row + 1):
                celda = hoja.cell(row=fila, column=idx_col)
                if formato and isinstance(celda.value, (int, float)):
                    celda.number_format = formato
                texto: str = str(celda.value or "")
                if len(texto) > max_ancho:
                    max_ancho = len(texto)

            hoja.column_dimensions[letra].width = min(max(max_ancho + 4, 12), 45)

    def generar_bytes(
        self,
        analizador: AnalizadorVentas,
        incidencias: pd.DataFrame,
        resumen_calidad: dict[str, int],
        limite_top: int = 5,
    ) -> bytes:
        """Genera el reporte Excel en memoria y devuelve sus bytes."""
        indicadores: dict[str, float] = analizador.calcular_indicadores()
        estadisticas: dict[str, float] = analizador.calcular_estadisticas_avanzadas()
        ventas_mensuales: pd.DataFrame = analizador.ventas_por_mes()
        top_productos: pd.DataFrame = analizador.productos_mas_vendidos(limite=limite_top)
        categorias: pd.DataFrame = analizador.analisis_por_categoria()

        resumen_df: pd.DataFrame = pd.DataFrame(
            [
                {"Indicador": "Ingresos totales (u. m.)", "Valor": indicadores["ingresos_totales"]},
                {"Indicador": "Costos totales (u. m.)", "Valor": indicadores["costos_totales"]},
                {"Indicador": "Ganancia total (u. m.)", "Valor": indicadores["ganancia_total"]},
                {"Indicador": "Registros de entrada", "Valor": resumen_calidad["registros_entrada"]},
                {"Indicador": "Registros conservados", "Valor": resumen_calidad["registros_conservados"]},
                {"Indicador": "Registros descartados", "Valor": resumen_calidad["registros_descartados"]},
                {"Indicador": "Normalizaciones de texto", "Valor": resumen_calidad["normalizaciones"]},
                {"Indicador": "Margen bruto (%)", "Valor": indicadores["margen_pct"]},
                {"Indicador": "Ticket promedio (u. m.)", "Valor": estadisticas["ticket_promedio"]},
                {"Indicador": "Ticket mediana (u. m.)", "Valor": estadisticas["ticket_mediana"]},
                {"Indicador": "Desviación estándar (u. m.)", "Valor": estadisticas["ticket_desv_std"]},
                {"Indicador": "Percentil 75 (u. m.)", "Valor": estadisticas["percentil_75"]},
                {"Indicador": "Ventas rentables", "Valor": estadisticas["ventas_rentables"]},
                {"Indicador": "Ventas con pérdida", "Valor": estadisticas["ventas_con_perdida"]},
            ]
        )

        datos_export: pd.DataFrame = analizador.datos.copy()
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
            self._estilizar_hoja(libro["Resumen"])
            for fila in range(2, 5):
                libro["Resumen"].cell(row=fila, column=2).number_format = "#,##0.00"
            for fila in range(5, 9):
                libro["Resumen"].cell(row=fila, column=2).number_format = "#,##0"
            for fila in range(9, 14):
                libro["Resumen"].cell(row=fila, column=2).number_format = "#,##0.00"
            for fila in range(14, 16):
                libro["Resumen"].cell(row=fila, column=2).number_format = "#,##0"

            self._estilizar_hoja(libro["Ventas por mes"], {"ingresos": "#,##0.00"})
            self._estilizar_hoja(libro["Top productos"], {"unidades": "#,##0"})
            self._estilizar_hoja(
                libro["Categorías"],
                {
                    "unidades": "#,##0",
                    "ingresos": "#,##0.00",
                    "costos": "#,##0.00",
                    "ganancia": "#,##0.00",
                    "participacion_pct": "0.00",
                },
            )
            self._estilizar_hoja(
                libro["Datos limpios"],
                {"cantidad": "#,##0", "precio": "#,##0.00", "costo": "#,##0.00"},
            )
            self._estilizar_hoja(libro["Incidencias"], {"registro": "#,##0"})

        return buffer.getvalue()

    def exportar(
        self,
        analizador: AnalizadorVentas,
        incidencias: pd.DataFrame,
        resumen_calidad: dict[str, int],
        limite_top: int = 5,
    ) -> Path:
        """Guarda el reporte completo en la ruta configurada en self.ruta_destino."""
        self.ruta_destino.parent.mkdir(parents=True, exist_ok=True)
        contenido: bytes = self.generar_bytes(
            analizador=analizador,
            incidencias=incidencias,
            resumen_calidad=resumen_calidad,
            limite_top=limite_top,
        )
        self.ruta_destino.write_bytes(contenido)
        return self.ruta_destino
