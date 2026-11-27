"""Pruebas de interfaz web Streamlit (AplicacionWebVentas) mediante AppTest."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_APP = RAIZ_PROYECTO / "app.py"


def test_app_carga_datos_por_defecto_y_muestra_metricas() -> None:
    at = AppTest.from_file(str(RUTA_APP), default_timeout=15).run()

    assert not at.exception
    assert len(at.title) >= 1

    etiquetas_metricas = [m.label for m in at.metric]
    assert "Ingresos totales" in etiquetas_metricas
    assert "Costos totales" in etiquetas_metricas
    assert "Ganancia total" in etiquetas_metricas
    assert "Registros conservados" in etiquetas_metricas
    assert "Registros descartados" in etiquetas_metricas
    assert len(at.dataframe) >= 4


def test_app_permite_vaciar_e_ingresar_venta_manual_desde_usuario() -> None:
    at = AppTest.from_file(str(RUTA_APP), default_timeout=15).run()
    assert not at.exception

    # Vaciar datos para probar ingesta manual limpia desde cero
    boton_vaciar = next(b for b in at.sidebar.button if b.label == "Vaciar datos")
    boton_vaciar.click().run()
    assert not at.exception

    # Completar formulario manual de venta en la barra lateral
    at.sidebar.text_input[0].set_value("2026-06-15")
    at.sidebar.text_input[1].set_value("Cuaderno Prueba")
    at.sidebar.text_input[2].set_value("Papelería")
    at.sidebar.text_input[3].set_value("2")
    at.sidebar.text_input[4].set_value("15.00")
    at.sidebar.text_input[5].set_value("8.00")

    boton_agregar = next(b for b in at.sidebar.button if b.label == "Agregar venta")
    boton_agregar.click().run()
    assert not at.exception

    metricas = {m.label: m.value for m in at.metric}
    assert metricas["Registros de entrada"] == "1"
    assert metricas["Registros conservados"] == "1"
    assert metricas["Ingresos totales"] == "30.00 u. m."
    assert metricas["Ganancia total"] == "14.00 u. m."


def test_app_permite_cambiar_top_n_productos_y_filtrar_incidencias() -> None:
    at = AppTest.from_file(str(RUTA_APP), default_timeout=15).run()
    assert not at.exception

    at.sidebar.slider[0].set_value(3).run()
    assert not at.exception

    at.selectbox[0].set_value("Fila descartada").run()
    assert not at.exception
