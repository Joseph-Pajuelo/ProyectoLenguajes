"""Pruebas unitarias de la clase LimpiadorVentas."""

import numpy as np
import pandas as pd
import pytest

from ventas.limpieza import LimpiadorVentas


def _df_base(filas: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(filas, columns=list(LimpiadorVentas.COLUMNAS_OBLIGATORIAS))


def test_limpiador_no_modifica_entrada_y_respeta_casos_validos() -> None:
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
                "costo": "2.50",
            },
            {
                "fecha": "2026-01-17",
                "producto": "Servicio Digital",
                "categoría": "Servicios",
                "cantidad": "3",
                "precio": "5",
                "costo": "0",
            },
        ]
    )
    entrada.index = [100, 200, 300]
    copia_esperada = entrada.copy(deep=True)

    limpiador = LimpiadorVentas()
    limpios, incidencias = limpiador.limpiar(entrada)

    pd.testing.assert_frame_equal(entrada, copia_esperada)
    assert len(limpiador.ventas_validas) == 3
    assert list(limpios.columns) == list(LimpiadorVentas.COLUMNAS_OBLIGATORIAS)
    assert list(limpios.index) == [0, 1, 2]
    assert pd.api.types.is_datetime64_any_dtype(limpios["fecha"])
    assert pd.api.types.is_integer_dtype(limpios["cantidad"])
    assert pd.api.types.is_float_dtype(limpios["precio"])
    assert limpios.loc[0, "producto"] == "Cuaderno A4"
    assert limpios.loc[0, "categoría"] == "Papelería"

    assert list(incidencias.columns) == list(LimpiadorVentas.COLUMNAS_INCIDENCIAS)
    assert len(incidencias) == 2
    assert set(incidencias["registro"]) == {1}
    assert set(incidencias["campo"]) == {"producto", "categoría"}


def test_limpiador_no_fusiona_mayusculas_ni_variantes() -> None:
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

    limpios, incidencias = LimpiadorVentas().limpiar(entrada)
    assert len(limpios) == 2
    assert list(limpios["producto"]) == ["Laptop", "laptop"]
    assert incidencias.empty


def test_limpiador_registra_todos_los_errores_de_una_fila() -> None:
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

    limpiador = LimpiadorVentas()
    limpios, incidencias = limpiador.limpiar(entrada)

    assert limpios.empty
    assert len(incidencias) == 6
    assert set(incidencias["registro"]) == {1}
    assert set(incidencias["campo"]) == set(LimpiadorVentas.COLUMNAS_OBLIGATORIAS)
    assert limpiador.obtener_resumen(total_entrada=1) == {
        "registros_entrada": 1,
        "registros_conservados": 0,
        "registros_descartados": 1,
        "normalizaciones": 0,
    }


@pytest.mark.parametrize(
    "fecha_invalida",
    ["2026-02-30", "2025-02-29", "2026-13-01", "15/03/2026", "2026-01-15 10:00:00", "2026-01-15T00:00:00", ""],
)
def test_limpiador_rechaza_fechas_invalidas(fecha_invalida: str) -> None:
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
    limpios, incidencias = LimpiadorVentas().limpiar(entrada)
    assert limpios.empty
    assert list(incidencias["campo"]) == ["fecha"]


@pytest.mark.parametrize("cantidad_invalida", ["0", "-2", "1.5", "2.0", "dos", "inf", "nan", True, False, None])
def test_limpiador_rechaza_cantidades_invalidas(cantidad_invalida: object) -> None:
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
    limpios, incidencias = LimpiadorVentas().limpiar(entrada)
    assert limpios.empty
    assert list(incidencias["campo"]) == ["cantidad"]


@pytest.mark.parametrize("importe_invalido", ["-0.01", "-10", "inf", "-inf", "nan", "abc", np.inf, -np.inf, np.nan, True])
def test_limpiador_rechaza_precios_y_costos_invalidos(importe_invalido: object) -> None:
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
    limpios, incidencias = LimpiadorVentas().limpiar(entrada)
    assert limpios.empty
    assert list(incidencias["campo"]) == ["precio"]


def test_limpiador_detecta_duplicados_tras_normalizacion_y_conserva_primero() -> None:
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

    limpios, incidencias = LimpiadorVentas().limpiar(entrada)
    assert len(limpios) == 1
    descartes = incidencias[incidencias["accion"] == "Fila descartada"]
    assert set(descartes["registro"]) == {2, 3}


def test_limpiador_valida_esquema_y_soporta_dataframe_vacio() -> None:
    sin_tilde = pd.DataFrame(
        [{"fecha": "2026-01-01", "producto": "A", "categoria": "B", "cantidad": 1, "precio": 10, "costo": 5}]
    )
    with pytest.raises(ValueError):
        LimpiadorVentas().limpiar(sin_tilde)

    vacio = pd.DataFrame(columns=list(LimpiadorVentas.COLUMNAS_OBLIGATORIAS))
    limpios, incidencias = LimpiadorVentas().limpiar(vacio)
    assert limpios.empty
    assert incidencias.empty
