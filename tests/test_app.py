"""Pruebas de interfaz web en Streamlit mediante AppTest."""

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


def test_app_permite_cambiar_top_n_productos_y_filtrar_incidencias() -> None:
    at = AppTest.from_file(str(RUTA_APP), default_timeout=15).run()
    assert not at.exception

    assert len(at.sidebar.slider) >= 1
    at.sidebar.slider[0].set_value(3).run()
    assert not at.exception

    # El selector de acción de incidencias permite filtrar sin errores
    assert len(at.selectbox) >= 1
    at.selectbox[0].set_value("Fila descartada").run()
    assert not at.exception
