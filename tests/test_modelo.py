"""Pruebas unitarias de la clase de dominio Venta."""

import pytest

from ventas.modelo import Venta


def test_venta_calcula_ingreso_costo_ganancia_y_diccionario() -> None:
    venta = Venta(
        fecha="2026-05-10",
        producto="Cuaderno A4",
        categoria="Papelería",
        cantidad=2,
        precio=10.0,
        costo=6.0,
    )

    assert venta.fecha == "2026-05-10"
    assert venta.producto == "Cuaderno A4"
    assert venta.categoria == "Papelería"
    assert venta.cantidad == 2
    assert venta.calcular_ingreso() == pytest.approx(20.0)
    assert venta.calcular_costo_total() == pytest.approx(12.0)
    assert venta.calcular_ganancia() == pytest.approx(8.0)
    assert venta.a_diccionario() == {
        "fecha": "2026-05-10",
        "producto": "Cuaderno A4",
        "categoría": "Papelería",
        "cantidad": 2,
        "precio": 10.0,
        "costo": 6.0,
    }


def test_venta_soporta_perdida_valida() -> None:
    venta = Venta(
        fecha="2026-05-11",
        producto="Promo",
        categoria="General",
        cantidad=3,
        precio=4.0,
        costo=6.5,
    )
    assert venta.calcular_ganancia() == pytest.approx(-7.5)
