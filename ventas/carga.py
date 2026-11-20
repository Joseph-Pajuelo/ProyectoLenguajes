"""Carga de archivos CSV y coordinación de su limpieza.

Etapa 3: define CargadorDatos para leer CSV UTF-8, validar su estructura
y delegar la limpieza pura a ventas.limpieza.limpiar_datos.
"""

from __future__ import annotations

import csv
import io
import warnings
from collections import Counter
from pathlib import Path

import pandas as pd

from ventas.limpieza import COLUMNAS_OBLIGATORIAS, limpiar_datos


class CargadorDatos:
    """Carga archivos CSV de ventas y coordina su limpieza sin guardar copias ocultas."""

    def __init__(self, ruta: Path) -> None:
        self.ruta = Path(ruta)

    def cargar(self) -> pd.DataFrame:
        """Lee el archivo CSV, valida su estructura y retorna solo las columnas obligatorias."""
        if not self.ruta.exists():
            raise FileNotFoundError(f"No se encontró el archivo CSV: {self.ruta}")
        if self.ruta.is_dir():
            raise ValueError(f"La ruta corresponde a un directorio, no a un archivo CSV: {self.ruta}")

        try:
            with self.ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
                contenido = archivo.read()
        except PermissionError:
            raise
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Codificación incompatible en '{self.ruta}'; se requiere UTF-8."
            ) from exc

        if not contenido.strip():
            raise ValueError(f"El archivo '{self.ruta}' está vacío y no contiene registros.")

        try:
            lector = csv.reader(io.StringIO(contenido))
            encabezados_crudos = next((fila for fila in lector if fila), None)
            if encabezados_crudos is None:
                raise ValueError(f"El archivo '{self.ruta}' no contiene encabezados ni registros.")
            primera_fila_datos = next((fila for fila in lector if fila), None)
        except csv.Error as exc:
            raise ValueError(f"Archivo CSV mal formado en '{self.ruta}': {exc}") from exc

        encabezados = [col.strip() for col in encabezados_crudos]
        if any(col == "" for col in encabezados):
            raise ValueError(f"El archivo '{self.ruta}' contiene encabezados vacíos.")

        conteo = Counter(encabezados)
        repetidos = [col for col, n in conteo.items() if n > 1]
        if repetidos:
            raise ValueError(
                f"Encabezados repetidos en '{self.ruta}': {', '.join(repetidos)}"
            )

        faltantes = [col for col in COLUMNAS_OBLIGATORIAS if col not in conteo]
        if faltantes:
            raise ValueError(
                f"Faltan columnas obligatorias en '{self.ruta}': {', '.join(faltantes)}"
            )

        if primera_fila_datos is None:
            raise ValueError(
                f"El archivo '{self.ruta}' solo contiene encabezados y no tiene registros."
            )

        try:
            datos = pd.read_csv(
                io.StringIO(contenido),
                dtype=str,
                keep_default_na=False,
            )
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
            raise ValueError(f"Archivo CSV mal formado en '{self.ruta}': {exc}") from exc

        datos.columns = encabezados
        adicionales = [col for col in encabezados if col not in COLUMNAS_OBLIGATORIAS]
        if adicionales:
            warnings.warn(
                f"Columnas adicionales informadas y excluidas del análisis: {', '.join(adicionales)}",
                UserWarning,
                stacklevel=2,
            )

        return datos.loc[:, list(COLUMNAS_OBLIGATORIAS)]

    def cargar_y_limpiar(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Carga el CSV y aplica limpiar_datos devolviendo (datos_limpios, incidencias)."""
        datos_crudos = self.cargar()
        return limpiar_datos(datos_crudos)
