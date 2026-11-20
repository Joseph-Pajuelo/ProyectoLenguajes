"""Pruebas unitarias de generación de gráficos con matplotlib."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from ventas.visualizacion import (
    graficar_categorias,
    graficar_productos,
    graficar_ventas_mensuales,
)


def test_graficar_ventas_mensuales_genera_png_no_vacio_y_cierra_figura(tmp_path: Path) -> None:
    tabla = pd.DataFrame(
        {
            "mes": ["2026-01", "2026-02", "2026-03"],
            "ingresos": [1250.5, 0.0, 980.25],
        }
    )
    destino = tmp_path / "graficos" / "ventas_mensuales.png"

    plt.close("all")
    ruta_resultado = graficar_ventas_mensuales(tabla, destino)

    assert ruta_resultado == destino
    assert destino.exists()
    assert destino.stat().st_size > 0
    assert destino.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert plt.get_fignums() == []


def test_graficar_productos_genera_png_no_vacio_y_cierra_figura(tmp_path: Path) -> None:
    tabla = pd.DataFrame(
        {
            "producto": ["Cuaderno", "Lapicero", "Mouse"],
            "unidades": [25, 18, 12],
        }
    )
    destino = tmp_path / "graficos" / "top_productos.png"

    plt.close("all")
    ruta_resultado = graficar_productos(tabla, destino)

    assert ruta_resultado == destino
    assert destino.exists()
    assert destino.stat().st_size > 0
    assert destino.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert plt.get_fignums() == []


def test_graficar_rechaza_tabla_vacia_o_columnas_faltantes(tmp_path: Path) -> None:
    vacio_meses = pd.DataFrame({"mes": pd.Series(dtype="str"), "ingresos": pd.Series(dtype="float64")})
    vacio_prods = pd.DataFrame({"producto": pd.Series(dtype="str"), "unidades": pd.Series(dtype="int64")})

    with pytest.raises(ValueError, match="vacía|datos"):
        graficar_ventas_mensuales(vacio_meses, tmp_path / "m.png")
    assert not (tmp_path / "m.png").exists()

    with pytest.raises(ValueError, match="vacía|datos"):
        graficar_productos(vacio_prods, tmp_path / "p.png")
    assert not (tmp_path / "p.png").exists()

    with pytest.raises(ValueError, match="mes|ingresos"):
        graficar_ventas_mensuales(pd.DataFrame({"otro": [1]}), tmp_path / "m2.png")

    with pytest.raises(ValueError, match="producto|unidades"):
        graficar_productos(pd.DataFrame({"otro": [1]}), tmp_path / "p2.png")

    vacio_cats = pd.DataFrame(
        {
            "categoría": pd.Series(dtype="str"),
            "ingresos": pd.Series(dtype="float64"),
            "ganancia": pd.Series(dtype="float64"),
        }
    )
    with pytest.raises(ValueError, match="vacía|datos"):
        graficar_categorias(vacio_cats, tmp_path / "c.png")

    with pytest.raises(ValueError, match="categoría|ingresos|ganancia"):
        graficar_categorias(pd.DataFrame({"otro": [1]}), tmp_path / "c2.png")


def test_graficar_categorias_genera_png_no_vacio_y_cierra_figura(tmp_path: Path) -> None:
    tabla = pd.DataFrame(
        {
            "categoría": ["Tecnología", "Accesorios", "Papelería"],
            "ingresos": [5200.0, 3100.5, 1450.25],
            "ganancia": [1950.0, 1200.5, 620.25],
        }
    )
    destino = tmp_path / "graficos" / "ventas_por_categoria.png"

    plt.close("all")
    ruta_resultado = graficar_categorias(tabla, destino)

    assert ruta_resultado == destino
    assert destino.exists()
    assert destino.stat().st_size > 0
    assert destino.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert plt.get_fignums() == []
