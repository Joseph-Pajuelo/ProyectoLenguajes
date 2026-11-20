"""Generación y guardado de gráficos de ventas con matplotlib.

Etapa 4: valida que las tablas contengan datos, guarda imágenes PNG
y cierra las figuras tras guardarlas.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
import pandas as pd

if "matplotlib.pyplot" not in sys.modules:
    matplotlib.use("Agg")

import matplotlib.pyplot as plt


def _validar_tabla_grafico(
    tabla: pd.DataFrame,
    columnas_requeridas: tuple[str, ...],
    etiqueta: str,
) -> None:
    if not isinstance(tabla, pd.DataFrame):
        raise TypeError(f"La tabla para {etiqueta} debe ser un DataFrame de pandas.")
    faltantes = [col for col in columnas_requeridas if col not in tabla.columns]
    if faltantes:
        raise ValueError(
            f"Faltan columnas requeridas para {etiqueta}: {', '.join(faltantes)}"
        )
    if tabla.empty:
        raise ValueError(f"No hay datos disponibles para generar el gráfico de {etiqueta}.")


def graficar_ventas_mensuales(tabla: pd.DataFrame, destino: Path) -> Path:
    """Genera y guarda el gráfico de ingresos mensuales en formato PNG."""
    _validar_tabla_grafico(tabla, ("mes", "ingresos"), "ventas mensuales")

    ruta_destino = Path(destino)
    ruta_destino.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    try:
        meses = tabla["mes"].astype(str).tolist()
        ingresos = tabla["ingresos"].astype(float).tolist()

        barras = ax.bar(meses, ingresos, color="#2563EB", edgecolor="#1E40AF", width=0.6)
        ax.set_title("Ingresos mensuales", fontsize=13, fontweight="bold", pad=12)
        ax.set_xlabel("Mes", fontsize=10)
        ax.set_ylabel("Ingresos (u. m.)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        margen_y = max(ingresos) * 0.14 if max(ingresos) > 0 else 1.0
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


def graficar_productos(tabla: pd.DataFrame, destino: Path) -> Path:
    """Genera y guarda el gráfico de los productos más vendidos en formato PNG."""
    _validar_tabla_grafico(tabla, ("producto", "unidades"), "productos más vendidos")

    ruta_destino = Path(destino)
    ruta_destino.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    try:
        productos = tabla["producto"].astype(str).tolist()
        unidades = tabla["unidades"].astype(int).tolist()

        barras = ax.barh(productos, unidades, color="#0D9488", edgecolor="#115E59", height=0.58)
        ax.invert_yaxis()
        ax.set_title("Productos más vendidos", fontsize=13, fontweight="bold", pad=12)
        ax.set_xlabel("Unidades vendidas", fontsize=10)
        ax.set_ylabel("Producto", fontsize=10)
        ax.grid(axis="x", linestyle="--", alpha=0.4)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        margen_x = max(unidades) * 0.14 if max(unidades) > 0 else 1.0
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


def graficar_categorias(tabla: pd.DataFrame, destino: Path) -> Path:
    """Genera y guarda el gráfico comparativo de ingresos y ganancia por categoría en PNG."""
    _validar_tabla_grafico(tabla, ("categoría", "ingresos", "ganancia"), "categorías")

    ruta_destino = Path(destino)
    ruta_destino.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    try:
        categorias = tabla["categoría"].astype(str).tolist()
        ingresos = tabla["ingresos"].astype(float).tolist()
        ganancias = tabla["ganancia"].astype(float).tolist()

        posiciones = list(range(len(categorias)))
        ancho = 0.36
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

        valores_todos = ingresos + ganancias
        max_val = max(valores_todos) if valores_todos else 1.0
        min_val = min(valores_todos) if valores_todos else 0.0
        rango = max(max_val - min(0.0, min_val), 1.0)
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
