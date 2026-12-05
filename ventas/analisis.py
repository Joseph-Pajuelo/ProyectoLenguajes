"""Cálculos e indicadores de ventas mediante la clase AnalizadorVentas (POO + Funcional)."""

from __future__ import annotations

import pandas as pd

from ventas.funcional import (
    analisis_por_categoria_puro,
    calcular_estadisticas_numpy,
    calcular_indicadores_puro,
    productos_mas_vendidos_puro,
    ventas_por_mes_puro,
)


class AnalizadorVentas:
    """Orquesta indicadores financieros, estadísticos (NumPy), series y rankings sin mutar datos."""

    def __init__(self, datos: pd.DataFrame) -> None:
        if not isinstance(datos, pd.DataFrame):
            raise TypeError("datos debe ser un DataFrame de pandas.")
        # Copia profunda para garantizar inmutabilidad respecto al DataFrame recibido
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
        # Delegación en función pura vectorizada con NumPy
        return calcular_indicadores_puro(self.datos)

    def calcular_estadisticas_avanzadas(self) -> dict[str, float]:
        """Retorna medidas descriptivas con NumPy (media, mediana, desv. std. y percentiles)."""
        self._validar_columnas(("cantidad", "precio", "costo"))
        return calcular_estadisticas_numpy(self.datos)

    def ventas_por_mes(self) -> pd.DataFrame:
        """Agrupa ingresos por mes (AAAA-MM) en orden cronológico con ceros intermedios."""
        self._validar_columnas(("fecha", "cantidad", "precio"))
        return ventas_por_mes_puro(self.datos)

    def productos_mas_vendidos(self, limite: int = 5) -> pd.DataFrame:
        """Retorna los productos más vendidos por unidades, desempatando alfabéticamente."""
        if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
            raise ValueError("limite debe ser un entero positivo.")
        self._validar_columnas(("producto", "cantidad"))
        return productos_mas_vendidos_puro(self.datos, limite=limite)

    def analisis_por_categoria(self) -> pd.DataFrame:
        """Calcula unidades, ingresos, costos, ganancia y participación por categoría."""
        self._validar_columnas(("categoría", "cantidad", "precio", "costo"))
        return analisis_por_categoria_puro(self.datos)


def calcular_indicadores(datos: pd.DataFrame) -> dict[str, float]:
    """Función pura de indicadores compatible con el contrato de la Etapa 1."""
    return AnalizadorVentas(datos).calcular_indicadores()


def ventas_por_mes(datos: pd.DataFrame) -> pd.DataFrame:
    """Función pura de ventas mensuales compatible con el contrato de la Etapa 1."""
    return AnalizadorVentas(datos).ventas_por_mes()


def productos_mas_vendidos(datos: pd.DataFrame, limite: int = 5) -> pd.DataFrame:
    """Función pura de ranking de productos compatible con el contrato de la Etapa 1."""
    return AnalizadorVentas(datos).productos_mas_vendidos(limite=limite)
