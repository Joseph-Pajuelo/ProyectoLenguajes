"""Pruebas unitarias de funciones puras de limpieza y auditoría."""

import numpy as np
import pandas as pd
import pytest

from ventas.limpieza import (
    COLUMNAS_INCIDENCIAS,
    COLUMNAS_OBLIGATORIAS,
    limpiar_datos,
    resumir_limpieza,
)


def _df_base(filas: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(filas, columns=list(COLUMNAS_OBLIGATORIAS))


def test_limpiar_datos_no_modifica_entrada_y_respeta_casos_validos() -> None:
    entrada = _df_base(
        [
            {
                "fecha": "2026-01-15",
                "producto": "  Cuaderno A4  ",
                "categoría": " Papelería ",
                "cantidad": "2",
                "precio": "10.0",
                "costo": "6.0",
            },
            {
                "fecha": "2026-01-16",
                "producto": "Promo Gratis",
                "categoría": "Papelería",
                "cantidad": "1",
                "precio": "0",
                "costo": "2.50",  # costo > precio (pérdida válida) y precio 0
            },
            {
                "fecha": "2026-01-17",
                "producto": "Servicio Digital",
                "categoría": "Servicios",
                "cantidad": "3",
                "precio": "5",
                "costo": "0",  # costo 0 válido
            },
        ]
    )
    entrada.index = [100, 200, 300]
    copia_esperada = entrada.copy(deep=True)

    limpios, incidencias = limpiar_datos(entrada)

    # Pureza estricta: entrada intacta
    pd.testing.assert_frame_equal(entrada, copia_esperada)

    assert list(limpios.columns) == list(COLUMNAS_OBLIGATORIAS)
    assert list(limpios.index) == [0, 1, 2]
    assert pd.api.types.is_datetime64_any_dtype(limpios["fecha"])
    assert pd.api.types.is_string_dtype(limpios["producto"])
    assert pd.api.types.is_string_dtype(limpios["categoría"])
    assert pd.api.types.is_integer_dtype(limpios["cantidad"])
    assert pd.api.types.is_float_dtype(limpios["precio"])
    assert pd.api.types.is_float_dtype(limpios["costo"])

    assert limpios.loc[0, "producto"] == "Cuaderno A4"
    assert limpios.loc[0, "categoría"] == "Papelería"

    assert list(incidencias.columns) == list(COLUMNAS_INCIDENCIAS)
    assert len(incidencias) == 2
    assert set(incidencias["registro"]) == {1}
    assert set(incidencias["campo"]) == {"producto", "categoría"}
    assert "  Cuaderno A4  " in set(incidencias["valor_original"])
    assert " Papelería " in set(incidencias["valor_original"])


def test_limpiar_datos_no_fusiona_mayusculas_ni_variantes() -> None:
    entrada = _df_base(
        [
            {
                "fecha": "2026-01-15",
                "producto": "Laptop",
                "categoría": "Tecnología",
                "cantidad": "1",
                "precio": "1000",
                "costo": "700",
            },
            {
                "fecha": "2026-01-15",
                "producto": "laptop",
                "categoría": "Tecnología",
                "cantidad": "1",
                "precio": "1000",
                "costo": "700",
            },
        ]
    )

    limpios, incidencias = limpiar_datos(entrada)
    assert len(limpios) == 2
    assert list(limpios["producto"]) == ["Laptop", "laptop"]
    assert incidencias.empty


def test_limpiar_datos_registra_todos_los_errores_de_una_fila() -> None:
    entrada = _df_base(
        [
            {
                "fecha": "2026-02-30",
                "producto": "   ",
                "categoría": "",
                "cantidad": "1.5",
                "precio": "-5.0",
                "costo": "inf",
            }
        ]
    )

    limpios, incidencias = limpiar_datos(entrada)

    assert limpios.empty
    assert list(limpios.columns) == list(COLUMNAS_OBLIGATORIAS)
    assert len(incidencias) == 6
    assert set(incidencias["registro"]) == {1}
    assert set(incidencias["campo"]) == set(COLUMNAS_OBLIGATORIAS)


@pytest.mark.parametrize(
    "fecha_invalida",
    ["2026-02-30", "2025-02-29", "2026-13-01", "15/03/2026", "2026-01-15 10:00:00", "2026-01-15T00:00:00", ""],
)
def test_limpiar_datos_rechaza_fechas_invalidas(fecha_invalida: str) -> None:
    entrada = _df_base(
        [
            {
                "fecha": fecha_invalida,
                "producto": "Mouse",
                "categoría": "Tecnología",
                "cantidad": "1",
                "precio": "20",
                "costo": "10",
            }
        ]
    )
    limpios, incidencias = limpiar_datos(entrada)
    assert limpios.empty
    assert list(incidencias["campo"]) == ["fecha"]


@pytest.mark.parametrize("cantidad_invalida", ["0", "-2", "1.5", "2.0", "dos", "inf", "nan", True, False, None])
def test_limpiar_datos_rechaza_cantidades_invalidas(cantidad_invalida: object) -> None:
    entrada = _df_base(
        [
            {
                "fecha": "2026-03-10",
                "producto": "Mouse",
                "categoría": "Tecnología",
                "cantidad": cantidad_invalida,
                "precio": "20",
                "costo": "10",
            }
        ]
    )
    limpios, incidencias = limpiar_datos(entrada)
    assert limpios.empty
    assert list(incidencias["campo"]) == ["cantidad"]


@pytest.mark.parametrize("importe_invalido", ["-0.01", "-10", "inf", "-inf", "nan", "abc", np.inf, -np.inf, np.nan, True])
def test_limpiar_datos_rechaza_precios_y_costos_invalidos(importe_invalido: object) -> None:
    entrada = _df_base(
        [
            {
                "fecha": "2026-03-10",
                "producto": "Mouse",
                "categoría": "Tecnología",
                "cantidad": "2",
                "precio": importe_invalido,
                "costo": "10",
            }
        ]
    )
    limpios, incidencias = limpiar_datos(entrada)
    assert limpios.empty
    assert list(incidencias["campo"]) == ["precio"]


def test_limpiar_datos_detecta_duplicados_tras_normalizacion_y_conserva_primero() -> None:
    entrada = _df_base(
        [
            {
                "fecha": "2026-03-10",
                "producto": "Teclado",
                "categoría": "Tecnología",
                "cantidad": "2",
                "precio": "50.0",
                "costo": "30.0",
            },
            {
                "fecha": "2026-03-10",
                "producto": "  Teclado  ",
                "categoría": " Tecnología ",
                "cantidad": "2",
                "precio": "50",
                "costo": "30",
            },
            {
                "fecha": "2026-03-10",
                "producto": "Teclado",
                "categoría": "Tecnología",
                "cantidad": "2",
                "precio": "50.0",
                "costo": "30.0",
            },
        ]
    )

    limpios, incidencias = limpiar_datos(entrada)

    assert len(limpios) == 1
    # Registro 2 tiene normalizaciones + descarte por duplicado; registro 3 descarte por duplicado
    descartes = incidencias[incidencias["accion"].str.contains("descart", case=False)]
    assert set(descartes["registro"]) == {2, 3}


def test_limpiar_datos_valida_esquema_y_excluye_columnas_extra() -> None:
    sin_tilde = pd.DataFrame(
        [{"fecha": "2026-01-01", "producto": "A", "categoria": "B", "cantidad": 1, "precio": 10, "costo": 5}]
    )
    with pytest.raises(ValueError):
        limpiar_datos(sin_tilde)

    con_extra = pd.DataFrame(
        [
            {
                "fecha": "2026-01-01",
                "producto": "A",
                "categoría": "B",
                "cantidad": 1,
                "precio": 10,
                "costo": 5,
                "nota": "extra",
            }
        ]
    )
    limpios, _ = limpiar_datos(con_extra)
    assert list(limpios.columns) == list(COLUMNAS_OBLIGATORIAS)


def test_limpiar_datos_soporta_dataframe_vacio() -> None:
    vacio = pd.DataFrame(columns=list(COLUMNAS_OBLIGATORIAS))
    limpios, incidencias = limpiar_datos(vacio)

    assert limpios.empty
    assert incidencias.empty
    assert list(limpios.columns) == list(COLUMNAS_OBLIGATORIAS)
    assert list(incidencias.columns) == list(COLUMNAS_INCIDENCIAS)


def test_resumir_limpieza_cuenta_registros_unicos_y_normalizaciones() -> None:
    entrada = _df_base(
        [
            {
                "fecha": "2026-01-10",
                "producto": "  Cuaderno  ",
                "categoría": "Papelería",
                "cantidad": "2",
                "precio": "10",
                "costo": "5",
            },
            {
                "fecha": "2026-02-30",
                "producto": "",
                "categoría": "Papelería",
                "cantidad": "0",
                "precio": "-1",
                "costo": "5",
            },
        ]
    )
    limpios, incidencias = limpiar_datos(entrada)
    resumen = resumir_limpieza(limpios, incidencias)

    assert resumen == {
        "registros_entrada": 2,
        "registros_conservados": 1,
        "registros_descartados": 1,
        "normalizaciones": 1,
    }
