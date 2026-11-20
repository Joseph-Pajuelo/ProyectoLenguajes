"""Funciones puras de normalización, validación y auditoría de ventas.

Etapa 3: valida filas, normaliza espacios externos en texto, detecta duplicados
y genera el registro de incidencias sin modificar el DataFrame de entrada.
"""

from __future__ import annotations

import datetime
import re
from collections import Counter

import numpy as np
import pandas as pd

COLUMNAS_OBLIGATORIAS: tuple[str, ...] = (
    "fecha",
    "producto",
    "categoría",
    "cantidad",
    "precio",
    "costo",
)

COLUMNAS_INCIDENCIAS: tuple[str, ...] = (
    "registro",
    "campo",
    "valor_original",
    "motivo",
    "accion",
)

_PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_PATRON_ENTERO = re.compile(r"^[+-]?\d+$")


def _valor_original_texto(valor: object) -> str:
    if valor is None or (not isinstance(valor, (list, dict, tuple, set)) and pd.isna(valor)):
        return ""
    return str(valor)


def _validar_fecha(valor: object) -> tuple[pd.Timestamp | None, str | None]:
    if valor is None or pd.isna(valor):
        return None, "Fecha vacía"

    if isinstance(valor, datetime.datetime):
        if valor.hour or valor.minute or valor.second or valor.microsecond:
            return None, "Fecha incluye componente horario"
        return pd.Timestamp(valor.date()), None

    if isinstance(valor, datetime.date):
        return pd.Timestamp(valor), None

    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return None, "Fecha vacía"
        if not _PATRON_FECHA.fullmatch(texto):
            return None, "Formato de fecha inválido (se requiere AAAA-MM-DD sin hora)"
        try:
            fecha_valida = datetime.date.fromisoformat(texto)
        except ValueError:
            return None, "Fecha de calendario inexistente"
        return pd.Timestamp(fecha_valida), None

    return None, "Tipo de dato inválido para fecha"


def _validar_texto(valor: object, etiqueta: str) -> tuple[str | None, bool, str | None]:
    vacio = "vacía" if etiqueta.lower() == "categoría" else "vacío"
    if valor is None or pd.isna(valor):
        return None, False, f"{etiqueta} {vacio}"
    if not isinstance(valor, str):
        return None, False, f"{etiqueta} debe ser texto"

    limpio = valor.strip()
    if not limpio:
        return None, False, f"{etiqueta} {vacio} o solo espacios"

    return limpio, limpio != valor, None


def _validar_cantidad(valor: object) -> tuple[int | None, str | None]:
    if valor is None or pd.isna(valor):
        return None, "Cantidad vacía"
    if isinstance(valor, bool):
        return None, "Cantidad booleana no válida"

    if isinstance(valor, (int, np.integer)):
        entero = int(valor)
        return (entero, None) if entero > 0 else (None, "Cantidad debe ser mayor que cero")

    if isinstance(valor, (float, np.floating)):
        flotante = float(valor)
        if not np.isfinite(flotante):
            return None, "Cantidad no finita"
        if not flotante.is_integer():
            return None, "Cantidad fraccionaria no permitida"
        entero = int(flotante)
        return (entero, None) if entero > 0 else (None, "Cantidad debe ser mayor que cero")

    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return None, "Cantidad vacía"
        if not _PATRON_ENTERO.fullmatch(texto):
            return None, "Cantidad debe ser entero positivo sin decimales ni texto"
        entero = int(texto)
        return (entero, None) if entero > 0 else (None, "Cantidad debe ser mayor que cero")

    return None, "Tipo de dato inválido para cantidad"


def _validar_importe(valor: object, etiqueta: str) -> tuple[float | None, str | None]:
    if valor is None or pd.isna(valor):
        return None, f"{etiqueta} vacío"
    if isinstance(valor, bool):
        return None, f"{etiqueta} booleano no válido"

    if isinstance(valor, (int, float, np.integer, np.floating)):
        numero = float(valor)
    elif isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return None, f"{etiqueta} vacío"
        try:
            numero = float(texto)
        except ValueError:
            return None, f"{etiqueta} no numérico"
    else:
        return None, f"Tipo de dato inválido para {etiqueta.lower()}"

    if not np.isfinite(numero):
        return None, f"{etiqueta} no finito"
    if numero < 0:
        return None, f"{etiqueta} negativo no permitido"

    return numero, None


def _dataframe_limpio_vacio() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "fecha": pd.Series(dtype="datetime64[us]"),
            "producto": pd.Series(dtype="str"),
            "categoría": pd.Series(dtype="str"),
            "cantidad": pd.Series(dtype="int64"),
            "precio": pd.Series(dtype="float64"),
            "costo": pd.Series(dtype="float64"),
        }
    )


def _dataframe_incidencias_vacio() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "registro": pd.Series(dtype="int64"),
            "campo": pd.Series(dtype="str"),
            "valor_original": pd.Series(dtype="str"),
            "motivo": pd.Series(dtype="str"),
            "accion": pd.Series(dtype="str"),
        }
    )


def _validar_esquema(datos: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(datos, pd.DataFrame):
        raise TypeError("datos debe ser un DataFrame de pandas.")

    encabezados = [str(col).strip() for col in datos.columns]
    conteo = Counter(encabezados)
    repetidos = [col for col, n in conteo.items() if n > 1]
    if repetidos:
        raise ValueError(f"Encabezados repetidos en los datos: {', '.join(repetidos)}")

    faltantes = [col for col in COLUMNAS_OBLIGATORIAS if col not in conteo]
    if faltantes:
        raise ValueError(f"Faltan columnas obligatorias: {', '.join(faltantes)}")

    copia = datos.copy(deep=True)
    copia.columns = encabezados
    return copia.loc[:, list(COLUMNAS_OBLIGATORIAS)]


def limpiar_datos(datos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Normaliza, valida y audita las filas de ventas sin mutar el DataFrame original.

    Args:
        datos: DataFrame de entrada con al menos las seis columnas obligatorias.

    Returns:
        Tupla (datos_limpios, incidencias) con índices nuevos.
    """
    trabajo = _validar_esquema(datos)
    if trabajo.empty:
        return _dataframe_limpio_vacio(), _dataframe_incidencias_vacio()

    filas_limpias: list[dict[str, object]] = []
    incidencias: list[dict[str, object]] = []
    vistos: set[tuple[object, ...]] = set()

    columnas = {col: trabajo[col].tolist() for col in COLUMNAS_OBLIGATORIAS}

    for registro, (v_fecha, v_prod, v_cat, v_cant, v_prec, v_cost) in enumerate(
        zip(
            columnas["fecha"],
            columnas["producto"],
            columnas["categoría"],
            columnas["cantidad"],
            columnas["precio"],
            columnas["costo"],
        ),
        start=1,
    ):
        errores_fila: list[tuple[str, object, str]] = []
        normalizaciones_fila: list[tuple[str, object]] = []

        fecha_limpia, err_fecha = _validar_fecha(v_fecha)
        if err_fecha is not None:
            errores_fila.append(("fecha", v_fecha, err_fecha))
        elif isinstance(v_fecha, str) and v_fecha != v_fecha.strip():
            normalizaciones_fila.append(("fecha", v_fecha))

        prod_limpio, prod_norm, err_prod = _validar_texto(v_prod, "Producto")
        if err_prod is not None:
            errores_fila.append(("producto", v_prod, err_prod))
        elif prod_norm:
            normalizaciones_fila.append(("producto", v_prod))

        cat_limpia, cat_norm, err_cat = _validar_texto(v_cat, "Categoría")
        if err_cat is not None:
            errores_fila.append(("categoría", v_cat, err_cat))
        elif cat_norm:
            normalizaciones_fila.append(("categoría", v_cat))

        cant_limpia, err_cant = _validar_cantidad(v_cant)
        if err_cant is not None:
            errores_fila.append(("cantidad", v_cant, err_cant))
        elif isinstance(v_cant, str) and v_cant != v_cant.strip():
            normalizaciones_fila.append(("cantidad", v_cant))

        prec_limpio, err_prec = _validar_importe(v_prec, "Precio")
        if err_prec is not None:
            errores_fila.append(("precio", v_prec, err_prec))
        elif isinstance(v_prec, str) and v_prec != v_prec.strip():
            normalizaciones_fila.append(("precio", v_prec))

        cost_limpio, err_cost = _validar_importe(v_cost, "Costo")
        if err_cost is not None:
            errores_fila.append(("costo", v_cost, err_cost))
        elif isinstance(v_cost, str) and v_cost != v_cost.strip():
            normalizaciones_fila.append(("costo", v_cost))

        for campo, original in normalizaciones_fila:
            incidencias.append(
                {
                    "registro": registro,
                    "campo": campo,
                    "valor_original": _valor_original_texto(original),
                    "motivo": "Espacios externos en valor de entrada",
                    "accion": "Normalizado (espacios eliminados)",
                }
            )

        if errores_fila:
            for campo, original, motivo in errores_fila:
                incidencias.append(
                    {
                        "registro": registro,
                        "campo": campo,
                        "valor_original": _valor_original_texto(original),
                        "motivo": motivo,
                        "accion": "Fila descartada",
                    }
                )
            continue

        clave_duplicado = (fecha_limpia, prod_limpio, cat_limpia, cant_limpia, prec_limpio, cost_limpio)
        if clave_duplicado in vistos:
            resumen_fila = (
                f"{fecha_limpia.date().isoformat()} | {prod_limpio} | {cat_limpia} | "
                f"{cant_limpia} | {prec_limpio} | {cost_limpio}"
            )
            incidencias.append(
                {
                    "registro": registro,
                    "campo": "registro",
                    "valor_original": resumen_fila,
                    "motivo": "Registro duplicado en las seis columnas",
                    "accion": "Fila descartada",
                }
            )
            continue

        vistos.add(clave_duplicado)
        filas_limpias.append(
            {
                "fecha": fecha_limpia,
                "producto": prod_limpio,
                "categoría": cat_limpia,
                "cantidad": cant_limpia,
                "precio": prec_limpio,
                "costo": cost_limpio,
            }
        )

    if filas_limpias:
        df_limpio = pd.DataFrame(filas_limpias)
        df_limpio["fecha"] = pd.to_datetime(df_limpio["fecha"]).astype("datetime64[us]")
        df_limpio["producto"] = df_limpio["producto"].astype("str")
        df_limpio["categoría"] = df_limpio["categoría"].astype("str")
        df_limpio["cantidad"] = df_limpio["cantidad"].astype("int64")
        df_limpio["precio"] = df_limpio["precio"].astype("float64")
        df_limpio["costo"] = df_limpio["costo"].astype("float64")
    else:
        df_limpio = _dataframe_limpio_vacio()

    if incidencias:
        df_incidencias = pd.DataFrame(incidencias)
        df_incidencias["registro"] = df_incidencias["registro"].astype("int64")
        for col in ("campo", "valor_original", "motivo", "accion"):
            df_incidencias[col] = df_incidencias[col].astype("str")
    else:
        df_incidencias = _dataframe_incidencias_vacio()

    return df_limpio, df_incidencias


def resumir_limpieza(datos_limpios: pd.DataFrame, incidencias: pd.DataFrame) -> dict[str, int]:
    """Calcula el conteo de entrada, conservados, descartados únicos y normalizaciones."""
    conservados = len(datos_limpios)
    if incidencias.empty:
        descartados = 0
        normalizaciones = 0
    else:
        descartados = int(
            incidencias.loc[incidencias["accion"] == "Fila descartada", "registro"].nunique()
        )
        normalizaciones = int((incidencias["accion"] != "Fila descartada").sum())
    return {
        "registros_entrada": conservados + descartados,
        "registros_conservados": conservados,
        "registros_descartados": descartados,
        "normalizaciones": normalizaciones,
    }
