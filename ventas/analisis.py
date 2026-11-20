"""Funciones puras para indicadores, ventas mensuales y productos más vendidos.

Etapa 4: calcula indicadores totales, serie mensual con ceros intermedios y
ranking de productos sin modificar el DataFrame de entrada ni realizar E/S.
"""

from __future__ import annotations

import pandas as pd


def _validar_columnas(datos: pd.DataFrame, requeridas: tuple[str, ...]) -> None:
    if not isinstance(datos, pd.DataFrame):
        raise TypeError("datos debe ser un DataFrame de pandas.")
    faltantes = [col for col in requeridas if col not in datos.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas requeridas para el análisis: {', '.join(faltantes)}")


def calcular_indicadores(datos: pd.DataFrame) -> dict[str, float]:
    """Calcula ingresos totales, costos totales y ganancia total antes de gastos operativos."""
    _validar_columnas(datos, ("cantidad", "precio", "costo"))
    if datos.empty:
        return {
            "ingresos_totales": 0.0,
            "costos_totales": 0.0,
            "ganancia_total": 0.0,
        }

    cantidades = datos["cantidad"].astype("float64")
    ingresos = float((cantidades * datos["precio"].astype("float64")).sum())
    costos = float((cantidades * datos["costo"].astype("float64")).sum())
    ganancia = ingresos - costos

    return {
        "ingresos_totales": ingresos,
        "costos_totales": costos,
        "ganancia_total": ganancia,
    }


def ventas_por_mes(datos: pd.DataFrame) -> pd.DataFrame:
    """Agrupa los ingresos por mes (AAAA-MM) en orden cronológico, rellenando meses sin ventas con 0."""
    _validar_columnas(datos, ("fecha", "cantidad", "precio"))
    if datos.empty:
        return pd.DataFrame(
            {
                "mes": pd.Series(dtype="str"),
                "ingresos": pd.Series(dtype="float64"),
            }
        )

    fechas = pd.to_datetime(datos["fecha"])
    periodos = fechas.dt.to_period("M")
    ingresos_fila = datos["cantidad"].astype("float64") * datos["precio"].astype("float64")

    agrupado = ingresos_fila.groupby(periodos).sum()
    rango_completo = pd.period_range(start=periodos.min(), end=periodos.max(), freq="M")
    serie_completa = agrupado.reindex(rango_completo, fill_value=0.0)

    resultado = pd.DataFrame(
        {
            "mes": pd.Series(serie_completa.index.astype(str), dtype="str"),
            "ingresos": pd.Series(serie_completa.to_numpy(dtype="float64"), dtype="float64"),
        }
    )
    return resultado


def productos_mas_vendidos(datos: pd.DataFrame, limite: int = 5) -> pd.DataFrame:
    """Retorna los productos con más unidades vendidas, empatando por nombre ascendente."""
    if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
        raise ValueError("limite debe ser un entero positivo.")

    _validar_columnas(datos, ("producto", "cantidad"))
    if datos.empty:
        return pd.DataFrame(
            {
                "producto": pd.Series(dtype="str"),
                "unidades": pd.Series(dtype="int64"),
            }
        )

    agrupado = (
        datos.groupby("producto", as_index=False)["cantidad"]
        .sum()
        .rename(columns={"cantidad": "unidades"})
    )
    ordenado = (
        agrupado.sort_values(by=["unidades", "producto"], ascending=[False, True])
        .head(limite)
        .reset_index(drop=True)
    )
    ordenado["producto"] = ordenado["producto"].astype("str")
    ordenado["unidades"] = ordenado["unidades"].astype("int64")
    return ordenado


def analisis_por_categoria(datos: pd.DataFrame) -> pd.DataFrame:
    """Calcula unidades, ingresos, costos, ganancia y participación porcentual por categoría."""
    _validar_columnas(datos, ("categoría", "cantidad", "precio", "costo"))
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

    cantidades = datos["cantidad"].astype("float64")
    tabla_fila = pd.DataFrame(
        {
            "categoría": datos["categoría"].astype("str"),
            "unidades": datos["cantidad"].astype("int64"),
            "ingresos": cantidades * datos["precio"].astype("float64"),
            "costos": cantidades * datos["costo"].astype("float64"),
        }
    )

    agrupado = tabla_fila.groupby("categoría", as_index=False).sum()
    agrupado["ganancia"] = agrupado["ingresos"] - agrupado["costos"]
    total_ingresos = float(agrupado["ingresos"].sum())
    if total_ingresos > 0:
        agrupado["participacion_pct"] = (agrupado["ingresos"] / total_ingresos) * 100.0
    else:
        agrupado["participacion_pct"] = 0.0

    ordenado = agrupado.sort_values(
        by=["ingresos", "categoría"],
        ascending=[False, True],
    ).reset_index(drop=True)

    ordenado["categoría"] = ordenado["categoría"].astype("str")
    ordenado["unidades"] = ordenado["unidades"].astype("int64")
    for col in ("ingresos", "costos", "ganancia", "participacion_pct"):
        ordenado[col] = ordenado[col].astype("float64")
    return ordenado
