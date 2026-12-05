"""Funciones puras, orden superior y análisis estadístico con NumPy.

Este módulo materializa el paradigma funcional dentro del sistema multiparadigma:
- Inmutabilidad: ninguna función modifica el DataFrame recibido ni usa ``inplace=True``.
- Pureza: sin efectos secundarios de entrada/salida (archivos, consola ni estado global).
- Orden superior y closures: ``componer``, ``aplicar_pipeline``, ``crear_filtro_categoria``
  y ``crear_filtro_margen_minimo``.
- Operadores funcionales: ``map``, ``filter`` y ``functools.reduce`` sobre objetos ``Venta``.
- Vectorización estadística con NumPy: media, mediana, desviación estándar y percentiles.
"""

from __future__ import annotations

from functools import reduce
from typing import Any, Callable, Iterable, Sequence

import numpy as np
import pandas as pd

from ventas.modelo import Venta


def calcular_indicadores_puro(datos: pd.DataFrame) -> dict[str, float]:
    """Calcula ingresos, costos, ganancia y margen bruto sin mutar el DataFrame."""
    if datos.empty:
        return {
            "ingresos_totales": 0.0,
            "costos_totales": 0.0,
            "ganancia_total": 0.0,
            "margen_pct": 0.0,
        }

    # Vectorización NumPy para calcular importes totales por línea de venta
    cantidades = datos["cantidad"].to_numpy(dtype=np.float64)
    precios = datos["precio"].to_numpy(dtype=np.float64)
    costos_unit = datos["costo"].to_numpy(dtype=np.float64)

    ingresos: float = float(np.sum(np.multiply(cantidades, precios)))
    costos: float = float(np.sum(np.multiply(cantidades, costos_unit)))
    ganancia: float = ingresos - costos
    margen: float = (ganancia / ingresos * 100.0) if ingresos > 0 else 0.0

    return {
        "ingresos_totales": ingresos,
        "costos_totales": costos,
        "ganancia_total": ganancia,
        "margen_pct": margen,
    }


def calcular_estadisticas_numpy(datos: pd.DataFrame) -> dict[str, float]:
    """Calcula estadísticas descriptivas con NumPy sobre ingresos y ganancias por línea."""
    if datos.empty:
        return {
            "ticket_promedio": 0.0,
            "ticket_mediana": 0.0,
            "ticket_desv_std": 0.0,
            "ticket_min": 0.0,
            "ticket_max": 0.0,
            "percentil_25": 0.0,
            "percentil_75": 0.0,
            "percentil_90": 0.0,
            "ganancia_promedio": 0.0,
            "ventas_rentables": 0,
            "ventas_con_perdida": 0,
            "tasa_rentabilidad_pct": 0.0,
        }

    cantidades = datos["cantidad"].to_numpy(dtype=np.float64)
    precios = datos["precio"].to_numpy(dtype=np.float64)
    costos = datos["costo"].to_numpy(dtype=np.float64)

    ingresos_fila = np.multiply(cantidades, precios)
    costos_fila = np.multiply(cantidades, costos)
    ganancias_fila = ingresos_fila - costos_fila

    # Percentiles y medidas de tendencia central y dispersión con NumPy
    p25, p75, p90 = np.percentile(ingresos_fila, [25, 75, 90])
    total_filas = int(ganancias_fila.size)
    rentables = int(np.sum(np.where(ganancias_fila >= 0, 1, 0)))
    con_perdida = int(np.sum(np.where(ganancias_fila < 0, 1, 0)))
    tasa_rentabilidad = (rentables / total_filas * 100.0) if total_filas > 0 else 0.0

    return {
        "ticket_promedio": float(np.mean(ingresos_fila)),
        "ticket_mediana": float(np.median(ingresos_fila)),
        "ticket_desv_std": float(np.std(ingresos_fila, ddof=0)),
        "ticket_min": float(np.min(ingresos_fila)),
        "ticket_max": float(np.max(ingresos_fila)),
        "percentil_25": float(p25),
        "percentil_75": float(p75),
        "percentil_90": float(p90),
        "ganancia_promedio": float(np.mean(ganancias_fila)),
        "ventas_rentables": rentables,
        "ventas_con_perdida": con_perdida,
        "tasa_rentabilidad_pct": float(tasa_rentabilidad),
    }


def ventas_por_mes_puro(datos: pd.DataFrame) -> pd.DataFrame:
    """Agrupa ingresos por mes (AAAA-MM) en orden cronológico con ceros intermedios."""
    if datos.empty:
        return pd.DataFrame(
            {
                "mes": pd.Series(dtype="str"),
                "ingresos": pd.Series(dtype="float64"),
            }
        )

    fechas: pd.Series = pd.to_datetime(datos["fecha"])
    periodos: pd.Series = fechas.dt.to_period("M")
    ingresos_fila: pd.Series = (
        datos["cantidad"].astype("float64") * datos["precio"].astype("float64")
    )

    agrupado: pd.Series = ingresos_fila.groupby(periodos).sum()
    rango_completo = pd.period_range(start=periodos.min(), end=periodos.max(), freq="M")
    serie_completa: pd.Series = agrupado.reindex(rango_completo, fill_value=0.0)

    return pd.DataFrame(
        {
            "mes": pd.Series(serie_completa.index.astype(str), dtype="str"),
            "ingresos": pd.Series(serie_completa.to_numpy(dtype="float64"), dtype="float64"),
        }
    )


def productos_mas_vendidos_puro(datos: pd.DataFrame, limite: int = 5) -> pd.DataFrame:
    """Retorna los Top N productos por unidades vendidas, desempatando alfabéticamente."""
    if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
        raise ValueError("limite debe ser un entero positivo.")

    if datos.empty:
        return pd.DataFrame(
            {
                "producto": pd.Series(dtype="str"),
                "unidades": pd.Series(dtype="int64"),
            }
        )

    agrupado: pd.DataFrame = (
        datos.groupby("producto", as_index=False)["cantidad"]
        .sum()
        .rename(columns={"cantidad": "unidades"})
    )
    ordenado: pd.DataFrame = (
        agrupado.sort_values(by=["unidades", "producto"], ascending=[False, True])
        .head(limite)
        .reset_index(drop=True)
    )
    ordenado["producto"] = ordenado["producto"].astype("str")
    ordenado["unidades"] = ordenado["unidades"].astype("int64")
    return ordenado


def analisis_por_categoria_puro(datos: pd.DataFrame) -> pd.DataFrame:
    """Calcula unidades, ingresos, costos, ganancia y participación por categoría."""
    if datos.empty:
        return pd.DataFrame(
            {
                "categoría": pd.Series(dtype="str"),
                "unidades": pd.Series(dtype="int64"),
                "ingresos": pd.Series(dtype="float64"),
                "costos": pd.Series(dtype="float64"),
                "ganancia": pd.Series(dtype="float64"),
                "participacion_pct": pd.Series(dtype="float64"),
            }
        )

    cantidades: pd.Series = datos["cantidad"].astype("float64")
    tabla_fila: pd.DataFrame = pd.DataFrame(
        {
            "categoría": datos["categoría"].astype("str"),
            "unidades": datos["cantidad"].astype("int64"),
            "ingresos": cantidades * datos["precio"].astype("float64"),
            "costos": cantidades * datos["costo"].astype("float64"),
        }
    )

    agrupado: pd.DataFrame = tabla_fila.groupby("categoría", as_index=False).sum()
    agrupado["ganancia"] = agrupado["ingresos"] - agrupado["costos"]
    total_ingresos: float = float(agrupado["ingresos"].sum())
    if total_ingresos > 0:
        agrupado["participacion_pct"] = (agrupado["ingresos"] / total_ingresos) * 100.0
    else:
        agrupado["participacion_pct"] = 0.0

    ordenado: pd.DataFrame = agrupado.sort_values(
        by=["ingresos", "categoría"],
        ascending=[False, True],
    ).reset_index(drop=True)

    ordenado["categoría"] = ordenado["categoría"].astype("str")
    ordenado["unidades"] = ordenado["unidades"].astype("int64")
    for col in ("ingresos", "costos", "ganancia", "participacion_pct"):
        ordenado[col] = ordenado[col].astype("float64")
    return ordenado


# ==============================================================================
# Funciones de orden superior, closures, composición y map / filter / reduce
# ==============================================================================


def componer(*funciones: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Compone funciones de izquierda a derecha mediante ``functools.reduce``."""
    if not funciones:
        return lambda valor: valor

    def _combinar(
        acumulada: Callable[[Any], Any],
        siguiente: Callable[[Any], Any],
    ) -> Callable[[Any], Any]:
        return lambda valor: siguiente(acumulada(valor))

    return reduce(_combinar, funciones)


def aplicar_pipeline(
    datos: pd.DataFrame,
    *transformaciones: Callable[[pd.DataFrame], pd.DataFrame],
) -> pd.DataFrame:
    """Aplica una secuencia de transformaciones puras sobre una copia del DataFrame."""
    copia_inicial: pd.DataFrame = datos.copy(deep=True)
    if not transformaciones:
        return copia_inicial
    return reduce(lambda df_actual, fn: fn(df_actual), transformaciones, copia_inicial)


def crear_filtro_categoria(categorias: Iterable[str]) -> Callable[[pd.DataFrame], pd.DataFrame]:
    """Closure que genera una función pura para filtrar ventas por categorías."""
    objetivo: frozenset[str] = frozenset(categorias)

    def _filtrar(datos: pd.DataFrame) -> pd.DataFrame:
        if datos.empty:
            return datos.copy(deep=True)
        mascara = datos["categoría"].isin(objetivo)
        return datos.loc[mascara].reset_index(drop=True)

    return _filtrar


def crear_filtro_margen_minimo(margen_minimo: float) -> Callable[[Venta], bool]:
    """Closure predicado que evalúa si una instancia ``Venta`` alcanza un margen (%) mínimo."""

    def _cumple(venta: Venta) -> bool:
        ingreso: float = venta.calcular_ingreso()
        if ingreso <= 0:
            return False
        margen: float = (venta.calcular_ganancia() / ingreso) * 100.0
        return margen >= margen_minimo

    return _cumple


def filtrar_ventas(
    ventas: Sequence[Venta],
    predicado: Callable[[Venta], bool],
) -> tuple[Venta, ...]:
    """Filtra una colección de objetos ``Venta`` con ``filter`` y retorna tupla inmutable."""
    return tuple(filter(predicado, ventas))


def resumir_ventas_funcional(ventas: Iterable[Venta]) -> dict[str, float]:
    """Calcula totales de objetos ``Venta`` combinando ``map`` y ``functools.reduce``."""
    metricas_por_venta = map(
        lambda v: (v.calcular_ingreso(), v.calcular_costo_total(), v.calcular_ganancia()),
        ventas,
    )
    ingresos, costos, ganancia = reduce(
        lambda acc, item: (acc[0] + item[0], acc[1] + item[1], acc[2] + item[2]),
        metricas_por_venta,
        (0.0, 0.0, 0.0),
    )
    margen: float = (ganancia / ingresos * 100.0) if ingresos > 0 else 0.0
    return {
        "ingresos_totales": float(ingresos),
        "costos_totales": float(costos),
        "ganancia_total": float(ganancia),
        "margen_pct": float(margen),
    }
