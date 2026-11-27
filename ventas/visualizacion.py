"""Generación y guardado de gráficos PNG mediante la clase GraficadorVentas."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
import pandas as pd

if "matplotlib.pyplot" not in sys.modules:
    matplotlib.use("Agg")

import matplotlib.pyplot as plt


class GraficadorVentas:
    """Genera gráficos de barras y comparativas en formato PNG cerrando cada figura."""

    def __init__(self, carpeta_salida: Path) -> None:
        self.carpeta_salida: Path = Path(carpeta_salida)

    @staticmethod
    def _validar_tabla(
        tabla: pd.DataFrame,
        columnas_requeridas: tuple[str, ...],
        etiqueta: str,
    ) -> None:
        if not isinstance(tabla, pd.DataFrame):
            raise TypeError(f"La tabla para {etiqueta} debe ser un DataFrame de pandas.")
        faltantes: list[str] = [col for col in columnas_requeridas if col not in tabla.columns]
        if faltantes:
            raise ValueError(
                f"Faltan columnas requeridas para {etiqueta}: {', '.join(faltantes)}"
            )
        if tabla.empty:
            raise ValueError(f"No hay datos disponibles para generar el gráfico de {etiqueta}.")

    def _preparar_destino(self, nombre_archivo: str) -> Path:
        self.carpeta_salida.mkdir(parents=True, exist_ok=True)
        return self.carpeta_salida / nombre_archivo

    def graficar_ventas_mensuales(
        self,
        tabla: pd.DataFrame,
        nombre_archivo: str = "ventas_mensuales.png",
    ) -> Path:
        """Guarda el gráfico de ingresos mensuales en formato PNG."""
        self._validar_tabla(tabla, ("mes", "ingresos"), "ventas mensuales")
        ruta_destino: Path = self._preparar_destino(nombre_archivo)

        fig, ax = plt.subplots(figsize=(9, 4.8))
        try:
            meses: list[str] = tabla["mes"].astype(str).tolist()
            ingresos: list[float] = tabla["ingresos"].astype(float).tolist()

            barras = ax.bar(meses, ingresos, color="#2563EB", edgecolor="#1E40AF", width=0.6)
            ax.set_title("Ingresos mensuales", fontsize=13, fontweight="bold", pad=12)
            ax.set_xlabel("Mes", fontsize=10)
            ax.set_ylabel("Ingresos (u. m.)", fontsize=10)
            ax.grid(axis="y", linestyle="--", alpha=0.4)
            ax.set_axisbelow(True)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            margen_y: float = max(ingresos) * 0.14 if max(ingresos) > 0 else 1.0
            ax.set_ylim(0, max(ingresos) + margen_y)

            for barra, valor in zip(barras, ingresos):
                ax.text(
                    barra.get_x() + barra.get_width() / 2,
                    barra.get_height(),
                    f"{valor:,.2f}",
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                )

            fig.tight_layout()
            fig.savefig(ruta_destino, dpi=150)
        finally:
            plt.close(fig)

        return ruta_destino

    def graficar_productos(
        self,
        tabla: pd.DataFrame,
        nombre_archivo: str = "top_productos.png",
    ) -> Path:
        """Guarda el gráfico horizontal de productos más vendidos en formato PNG."""
        self._validar_tabla(tabla, ("producto", "unidades"), "productos más vendidos")
        ruta_destino: Path = self._preparar_destino(nombre_archivo)

        fig, ax = plt.subplots(figsize=(9, 4.8))
        try:
            productos: list[str] = tabla["producto"].astype(str).tolist()
            unidades: list[int] = tabla["unidades"].astype(int).tolist()

            barras = ax.barh(productos, unidades, color="#0D9488", edgecolor="#115E59", height=0.58)
            ax.invert_yaxis()
            ax.set_title("Productos más vendidos", fontsize=13, fontweight="bold", pad=12)
            ax.set_xlabel("Unidades vendidas", fontsize=10)
            ax.set_ylabel("Producto", fontsize=10)
            ax.grid(axis="x", linestyle="--", alpha=0.4)
            ax.set_axisbelow(True)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            margen_x: float = max(unidades) * 0.14 if max(unidades) > 0 else 1.0
            ax.set_xlim(0, max(unidades) + margen_x)

            for barra, valor in zip(barras, unidades):
                ax.text(
                    barra.get_width(),
                    barra.get_y() + barra.get_height() / 2,
                    f" {valor}",
                    ha="left",
                    va="center",
                    fontsize=9,
                )

            fig.tight_layout()
            fig.savefig(ruta_destino, dpi=150)
        finally:
            plt.close(fig)

        return ruta_destino

    def graficar_categorias(
        self,
        tabla: pd.DataFrame,
        nombre_archivo: str = "ventas_por_categoria.png",
    ) -> Path:
        """Guarda el gráfico comparativo de ingresos y ganancia por categoría en PNG."""
        self._validar_tabla(tabla, ("categoría", "ingresos", "ganancia"), "categorías")
        ruta_destino: Path = self._preparar_destino(nombre_archivo)

        fig, ax = plt.subplots(figsize=(9.5, 5.0))
        try:
            categorias: list[str] = tabla["categoría"].astype(str).tolist()
            ingresos: list[float] = tabla["ingresos"].astype(float).tolist()
            ganancias: list[float] = tabla["ganancia"].astype(float).tolist()

            posiciones: list[int] = list(range(len(categorias)))
            ancho: float = 0.36
            barras_ing = ax.bar(
                [p - ancho / 2 for p in posiciones],
                ingresos,
                width=ancho,
                label="Ingresos (u. m.)",
                color="#2563EB",
                edgecolor="#1E40AF",
            )
            barras_gan = ax.bar(
                [p + ancho / 2 for p in posiciones],
                ganancias,
                width=ancho,
                label="Ganancia (u. m.)",
                color="#10B981",
                edgecolor="#047857",
            )

            ax.axhline(0, color="#475569", linewidth=0.8)
            ax.set_title("Ingresos y ganancia por categoría", fontsize=13, fontweight="bold", pad=12)
            ax.set_xlabel("Categoría", fontsize=10)
            ax.set_ylabel("Importe (u. m.)", fontsize=10)
            ax.set_xticks(posiciones)
            ax.set_xticklabels(categorias)
            ax.legend(frameon=False)
            ax.grid(axis="y", linestyle="--", alpha=0.4)
            ax.set_axisbelow(True)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            valores_todos: list[float] = ingresos + ganancias
            max_val: float = max(valores_todos) if valores_todos else 1.0
            min_val: float = min(valores_todos) if valores_todos else 0.0
            rango: float = max(max_val - min(0.0, min_val), 1.0)
            ax.set_ylim(min(0.0, min_val) - rango * 0.10, max(0.0, max_val) + rango * 0.16)

            for barra, valor in list(zip(barras_ing, ingresos)) + list(zip(barras_gan, ganancias)):
                va = "bottom" if valor >= 0 else "top"
                ax.text(
                    barra.get_x() + barra.get_width() / 2,
                    valor,
                    f"{valor:,.2f}",
                    ha="center",
                    va=va,
                    fontsize=8,
                )

            fig.tight_layout()
            fig.savefig(ruta_destino, dpi=150)
        finally:
            plt.close(fig)

        return ruta_destino
