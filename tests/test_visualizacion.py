"""Pruebas unitarias de la clase GraficadorVentas."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from ventas.visualizacion import GraficadorVentas


def test_graficador_genera_los_tres_png_y_cierra_figuras(tmp_path: Path) -> None:
    graficador = GraficadorVentas(tmp_path / "graficos")

    tabla_meses = pd.DataFrame({"mes": ["2026-01", "2026-02"], "ingresos": [1200.0, 0.0]})
    tabla_prods = pd.DataFrame({"producto": ["Cuaderno", "Mouse"], "unidades": [20, 10]})
    tabla_cats = pd.DataFrame(
        {
            "categoría": ["Tecnología", "Papelería"],
            "ingresos": [5000.0, 1200.0],
            "ganancia": [2000.0, 500.0],
        }
    )

    plt.close("all")
    ruta_mes = graficador.graficar_ventas_mensuales(tabla_meses)
    ruta_prod = graficador.graficar_productos(tabla_prods)
    ruta_cat = graficador.graficar_categorias(tabla_cats)

    for ruta in (ruta_mes, ruta_prod, ruta_cat):
        assert ruta.exists()
        assert ruta.stat().st_size > 0
        assert ruta.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert plt.get_fignums() == []


def test_graficador_rechaza_tablas_vacias_o_sin_columnas(tmp_path: Path) -> None:
    graficador = GraficadorVentas(tmp_path / "graficos")

    with pytest.raises(ValueError, match="datos"):
        graficador.graficar_ventas_mensuales(
            pd.DataFrame({"mes": pd.Series(dtype="str"), "ingresos": pd.Series(dtype="float64")})
        )
    with pytest.raises(ValueError, match="datos"):
        graficador.graficar_productos(
            pd.DataFrame({"producto": pd.Series(dtype="str"), "unidades": pd.Series(dtype="int64")})
        )
    with pytest.raises(ValueError, match="datos"):
        graficador.graficar_categorias(
            pd.DataFrame(
                {
                    "categoría": pd.Series(dtype="str"),
                    "ingresos": pd.Series(dtype="float64"),
                    "ganancia": pd.Series(dtype="float64"),
                }
            )
        )
    with pytest.raises(ValueError):
        graficador.graficar_productos(pd.DataFrame({"otro": [1]}))
