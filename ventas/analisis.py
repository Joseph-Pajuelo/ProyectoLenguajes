"""Cálculos e indicadores de ventas mediante la clase AnalizadorVentas."""

from __future__ import annotations

import pandas as pd


class AnalizadorVentas:
    """Calcula indicadores financieros, series mensuales, ranking y categorías."""

    def __init__(self, datos: pd.DataFrame) -> None:
        if not isinstance(datos, pd.DataFrame):
            raise TypeError("datos debe ser un DataFrame de pandas.")
        self.datos: pd.DataFrame = datos.copy(deep=True)

    def _validar_columnas(self, requeridas: tuple[str, ...]) -> None:
        faltantes: list[str] = [col for col in requeridas if col not in self.datos.columns]
        if faltantes:
            raise ValueError(
                f"Faltan columnas requeridas para el análisis: {', '.join(faltantes)}"
            )

    def calcular_indicadores(self) -> dict[str, float]:
        """Retorna ingresos totales, costos totales, ganancia total y margen porcentual."""
        self._validar_columnas(("cantidad", "precio", "costo"))
        if self.datos.empty:
            return {
                "ingresos_totales": 0.0,
                "costos_totales": 0.0,
                "ganancia_total": 0.0,
                "margen_pct": 0.0,
            }

        cantidades: pd.Series = self.datos["cantidad"].astype("float64")
        ingresos: float = float((cantidades * self.datos["precio"].astype("float64")).sum())
        costos: float = float((cantidades * self.datos["costo"].astype("float64")).sum())
        ganancia: float = ingresos - costos
        margen: float = (ganancia / ingresos * 100.0) if ingresos > 0 else 0.0

        return {
            "ingresos_totales": ingresos,
            "costos_totales": costos,
            "ganancia_total": ganancia,
            "margen_pct": margen,
        }

    def ventas_por_mes(self) -> pd.DataFrame:
        """Agrupa ingresos por mes (AAAA-MM) en orden cronológico con ceros intermedios."""
        self._validar_columnas(("fecha", "cantidad", "precio"))
        if self.datos.empty:
            return pd.DataFrame(
                {
                    "mes": pd.Series(dtype="str"),
                    "ingresos": pd.Series(dtype="float64"),
                }
            )

        fechas: pd.Series = pd.to_datetime(self.datos["fecha"])
        periodos: pd.Series = fechas.dt.to_period("M")
        ingresos_fila: pd.Series = (
            self.datos["cantidad"].astype("float64") * self.datos["precio"].astype("float64")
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

    def productos_mas_vendidos(self, limite: int = 5) -> pd.DataFrame:
        """Retorna los productos más vendidos por unidades, desempatando alfabéticamente."""
        if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
            raise ValueError("limite debe ser un entero positivo.")

        self._validar_columnas(("producto", "cantidad"))
        if self.datos.empty:
            return pd.DataFrame(
                {
                    "producto": pd.Series(dtype="str"),
                    "unidades": pd.Series(dtype="int64"),
                }
            )

        agrupado: pd.DataFrame = (
            self.datos.groupby("producto", as_index=False)["cantidad"]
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

    def analisis_por_categoria(self) -> pd.DataFrame:
        """Calcula unidades, ingresos, costos, ganancia y participación por categoría."""
        self._validar_columnas(("categoría", "cantidad", "precio", "costo"))
        if self.datos.empty:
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

        cantidades: pd.Series = self.datos["cantidad"].astype("float64")
        tabla_fila: pd.DataFrame = pd.DataFrame(
            {
                "categoría": self.datos["categoría"].astype("str"),
                "unidades": self.datos["cantidad"].astype("int64"),
                "ingresos": cantidades * self.datos["precio"].astype("float64"),
                "costos": cantidades * self.datos["costo"].astype("float64"),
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
