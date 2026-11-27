"""Carga y validación estructural de archivos CSV mediante CargadorDatos."""

from __future__ import annotations

import csv
import io
from collections import Counter
from pathlib import Path

import pandas as pd

from ventas.limpieza import LimpiadorVentas


class CargadorDatos:
    """Lee archivos CSV UTF-8 desde ruta o bytes y coordina su limpieza."""

    def __init__(self, ruta: Path | None = None) -> None:
        self.ruta: Path | None = Path(ruta) if ruta is not None else None
        self.limpiador: LimpiadorVentas = LimpiadorVentas()
        self.avisos: list[str] = []

    def _parsear_contenido_csv(self, contenido: str, origen: str) -> pd.DataFrame:
        self.avisos = []
        if not contenido.strip():
            raise ValueError(f"El archivo '{origen}' está vacío y no contiene registros.")

        try:
            lector = csv.reader(io.StringIO(contenido))
            encabezados_crudos = next((fila for fila in lector if fila), None)
            if encabezados_crudos is None:
                raise ValueError(f"El archivo '{origen}' no contiene encabezados ni registros.")
            primera_fila_datos = next((fila for fila in lector if fila), None)
        except csv.Error as exc:
            raise ValueError(f"Archivo CSV mal formado en '{origen}': {exc}") from exc

        encabezados: list[str] = [col.strip() for col in encabezados_crudos]
        if any(col == "" for col in encabezados):
            raise ValueError(f"El archivo '{origen}' contiene encabezados vacíos.")

        conteo: Counter[str] = Counter(encabezados)
        repetidos: list[str] = [col for col, n in conteo.items() if n > 1]
        if repetidos:
            raise ValueError(f"Encabezados repetidos en '{origen}': {', '.join(repetidos)}")

        faltantes: list[str] = [
            col for col in LimpiadorVentas.COLUMNAS_OBLIGATORIAS if col not in conteo
        ]
        if faltantes:
            raise ValueError(
                f"Faltan columnas obligatorias en '{origen}': {', '.join(faltantes)}"
            )

        if primera_fila_datos is None:
            raise ValueError(
                f"El archivo '{origen}' solo contiene encabezados y no tiene registros."
            )

        try:
            datos: pd.DataFrame = pd.read_csv(
                io.StringIO(contenido),
                dtype=str,
                keep_default_na=False,
            )
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
            raise ValueError(f"Archivo CSV mal formado en '{origen}': {exc}") from exc

        datos.columns = encabezados
        adicionales: list[str] = [
            col for col in encabezados if col not in LimpiadorVentas.COLUMNAS_OBLIGATORIAS
        ]
        if adicionales:
            self.avisos.append(
                f"Columnas adicionales excluidas del análisis: {', '.join(adicionales)}"
            )

        return datos.loc[:, list(LimpiadorVentas.COLUMNAS_OBLIGATORIAS)]

    def cargar_csv(self, ruta: Path | None = None) -> pd.DataFrame:
        """Lee un archivo CSV UTF-8 (con o sin BOM) y valida su estructura."""
        objetivo: Path | None = Path(ruta) if ruta is not None else self.ruta
        if objetivo is None:
            raise ValueError("No se especificó ninguna ruta de archivo CSV.")

        if not objetivo.exists():
            raise FileNotFoundError(f"No se encontró el archivo CSV: {objetivo}")
        if objetivo.is_dir():
            raise ValueError(f"La ruta corresponde a un directorio, no a un archivo CSV: {objetivo}")

        try:
            with objetivo.open("r", encoding="utf-8-sig", newline="") as archivo:
                contenido: str = archivo.read()
        except PermissionError:
            raise
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Codificación incompatible en '{objetivo}'; se requiere UTF-8."
            ) from exc

        return self._parsear_contenido_csv(contenido, str(objetivo))

    def cargar_desde_bytes(self, contenido: bytes, nombre: str = "archivo.csv") -> pd.DataFrame:
        """Decodifica y valida un archivo CSV recibido en memoria desde el usuario."""
        try:
            texto: str = contenido.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"Codificación incompatible en '{nombre}'; se requiere UTF-8."
            ) from exc
        return self._parsear_contenido_csv(texto, nombre)

    def cargar_y_limpiar(self, ruta: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Carga el CSV indicado y ejecuta la limpieza devolviendo (datos_limpios, incidencias)."""
        datos_crudos: pd.DataFrame = self.cargar_csv(ruta)
        return self.limpiador.limpiar(datos_crudos)
