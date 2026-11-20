"""Interfaz web en Streamlit para el sistema de análisis de ventas y rentabilidad.

Entrega final: integra carga orientada a objetos (CargadorDatos), limpieza y análisis
mediante funciones puras, visualización gráfica, auditoría de incidencias, análisis por
categorías y exportación a Excel.
"""

from __future__ import annotations

import sys
import tempfile
import warnings
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ_PROYECTO = Path(__file__).resolve().parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from scripts.generar_datos import generar_datos_ventas
from ventas.analisis import (
    analisis_por_categoria,
    calcular_indicadores,
    productos_mas_vendidos,
    ventas_por_mes,
)
from ventas.carga import CargadorDatos
from ventas.exportacion import exportar_excel, generar_excel_bytes
from ventas.limpieza import resumir_limpieza
from ventas.visualizacion import (
    graficar_categorias,
    graficar_productos,
    graficar_ventas_mensuales,
)

RUTA_CSV_DEFECTO = RAIZ_PROYECTO / "datos" / "ventas_ficticias.csv"
DIR_GRAFICOS_DEFECTO = RAIZ_PROYECTO / "resultados" / "graficos"
RUTA_EXCEL_DEFECTO = RAIZ_PROYECTO / "resultados" / "reporte_ventas.xlsx"


def _cargar_y_auditar_ruta(ruta: Path) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    with warnings.catch_warnings(record=True) as capturados:
        warnings.simplefilter("always")
        datos_limpios, incidencias = CargadorDatos(ruta).cargar_y_limpiar()
    return datos_limpios, incidencias, [str(w.message) for w in capturados]


@st.cache_data(show_spinner=False)
def _cargar_y_auditar_ruta_cacheada(ruta_str: str, mtime_ns: int) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    del mtime_ns
    return _cargar_y_auditar_ruta(Path(ruta_str))


@st.cache_data(show_spinner=False)
def _cargar_desde_bytes(contenido: bytes, nombre_archivo: str) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    with tempfile.TemporaryDirectory() as tmp_dir:
        ruta_temporal = Path(tmp_dir) / Path(nombre_archivo).name
        ruta_temporal.write_bytes(contenido)
        return _cargar_y_auditar_ruta(ruta_temporal)


@st.cache_data(show_spinner=False)
def _generar_png_bytes(_funcion_grafico, tabla: pd.DataFrame, nombre_archivo: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmp_dir:
        ruta = Path(tmp_dir) / nombre_archivo
        _funcion_grafico(tabla, ruta)
        return ruta.read_bytes()


def _aplicar_estilos() -> None:
    st.markdown(
        """
        <style>
        div[data-testid="stMetric"] {
            border: 1px solid rgba(128, 128, 128, 0.25);
            border-radius: 10px;
            padding: 12px 16px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _construir_sidebar() -> tuple[str, object, int]:
    st.sidebar.header("Origen de datos")
    origen = st.sidebar.radio(
        "Selecciona el archivo a analizar",
        options=("Archivo del proyecto", "Subir archivo CSV"),
        index=0,
    )

    archivo_subido = None
    if origen == "Archivo del proyecto":
        st.sidebar.caption(f"Ruta: `{RUTA_CSV_DEFECTO.relative_to(RAIZ_PROYECTO)}`")
        if st.sidebar.button("Regenerar datos de prueba (750 filas)", width="stretch"):
            resumen = generar_datos_ventas(destino=RUTA_CSV_DEFECTO)
            st.sidebar.success(f"Generados {resumen['total_registros']} registros.")
    else:
        archivo_subido = st.sidebar.file_uploader(
            "Sube un archivo CSV (UTF-8)",
            type=["csv"],
            help="Columnas requeridas: fecha, producto, categoría, cantidad, precio, costo.",
        )

    st.sidebar.divider()
    top_n = st.sidebar.slider(
        "Productos en el ranking (Top N)",
        min_value=3,
        max_value=15,
        value=5,
        step=1,
    )

    st.sidebar.divider()
    st.sidebar.caption(
        "Arquitectura: `CargadorDatos` (POO) + `limpiar_datos` y `analisis` "
        "(funciones puras) + exportación Excel e imágenes PNG."
    )
    return origen, archivo_subido, top_n


def _mostrar_tarjetas_calidad(calidad: dict[str, int]) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registros de entrada", f"{calidad['registros_entrada']:,}")
    c2.metric("Registros conservados", f"{calidad['registros_conservados']:,}")
    c3.metric("Registros descartados", f"{calidad['registros_descartados']:,}")
    c4.metric("Normalizaciones de texto", f"{calidad['normalizaciones']:,}")


def _mostrar_kpis_financieros(indicadores: dict[str, float]) -> None:
    ingresos = indicadores["ingresos_totales"]
    costos = indicadores["costos_totales"]
    ganancia = indicadores["ganancia_total"]
    margen = (ganancia / ingresos * 100.0) if ingresos > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Ingresos totales", f"{ingresos:,.2f} u. m.")
    k2.metric("Costos totales", f"{costos:,.2f} u. m.")
    k3.metric("Ganancia total", f"{ganancia:,.2f} u. m.")
    k4.metric("Margen bruto", f"{margen:,.2f} %")


def main() -> None:
    st.set_page_config(
        page_title="Sistema de Análisis de Ventas",
        page_icon="📊",
        layout="wide",
    )
    _aplicar_estilos()

    st.title("Sistema de Análisis de Ventas y Rentabilidad")
    st.caption(
        "Validación de calidad CSV, auditoría de incidencias, indicadores financieros, "
        "análisis por categorías y exportación a Excel."
    )

    origen, archivo_subido, top_n = _construir_sidebar()

    try:
        if origen == "Archivo del proyecto":
            if not RUTA_CSV_DEFECTO.exists():
                st.info(
                    "No existe todavía `datos/ventas_ficticias.csv`. "
                    "Pulsa el botón para generarlo o sube tu propio CSV desde el panel lateral."
                )
                if st.button("Generar datos ficticios ahora", type="primary"):
                    generar_datos_ventas(destino=RUTA_CSV_DEFECTO)
                    st.rerun()
                st.stop()
            datos_limpios, incidencias, avisos = _cargar_y_auditar_ruta_cacheada(
                str(RUTA_CSV_DEFECTO),
                RUTA_CSV_DEFECTO.stat().st_mtime_ns,
            )
            nombre_fuente = RUTA_CSV_DEFECTO.name
        else:
            if archivo_subido is None:
                st.info("Sube un archivo CSV en el panel izquierdo para iniciar el análisis.")
                st.stop()
            datos_limpios, incidencias, avisos = _cargar_desde_bytes(
                archivo_subido.getvalue(),
                archivo_subido.name,
            )
            nombre_fuente = archivo_subido.name
    except (FileNotFoundError, PermissionError, ValueError) as exc:
        st.error(f"Error al procesar el archivo CSV: {exc}")
        st.stop()

    for aviso in avisos:
        st.warning(aviso)

    calidad = resumir_limpieza(datos_limpios, incidencias)
    st.subheader(f"Calidad del archivo: {nombre_fuente}")
    _mostrar_tarjetas_calidad(calidad)

    if datos_limpios.empty:
        st.warning("No quedaron registros válidos tras la limpieza; no se generan gráficos.")
        indicadores = calcular_indicadores(datos_limpios)
        mensual = ventas_por_mes(datos_limpios)
        top_productos = productos_mas_vendidos(datos_limpios, limite=top_n)
        categorias_df = analisis_por_categoria(datos_limpios)
        _mostrar_kpis_financieros(indicadores)
    else:
        categorias_disponibles = sorted(datos_limpios["categoría"].unique().tolist())
        seleccion_cats = st.sidebar.multiselect(
            "Filtrar por categoría",
            options=categorias_disponibles,
            default=categorias_disponibles,
        )
        datos_vista = (
            datos_limpios[datos_limpios["categoría"].isin(seleccion_cats)].reset_index(drop=True)
            if seleccion_cats
            else datos_limpios.iloc[0:0].copy()
        )

        indicadores = calcular_indicadores(datos_vista)
        mensual = ventas_por_mes(datos_vista)
        top_productos = productos_mas_vendidos(datos_vista, limite=top_n)
        categorias_df = analisis_por_categoria(datos_vista)

        st.subheader("Indicadores generales")
        _mostrar_kpis_financieros(indicadores)

    tab_resumen, tab_categorias, tab_auditoria, tab_datos = st.tabs(
        [
            "Resumen y gráficos",
            "Análisis por categorías",
            "Auditoría e incidencias",
            "Datos limpios y exportación",
        ]
    )

    with tab_resumen:
        if datos_limpios.empty or mensual.empty:
            st.info("No hay filas válidas seleccionadas para mostrar gráficos de resumen.")
        else:
            col_izq, col_der = st.columns(2)
            with col_izq:
                st.markdown("#### Ingresos mensuales")
                png_mes = _generar_png_bytes(graficar_ventas_mensuales, mensual, "ventas_mensuales.png")
                st.image(png_mes, width="stretch")
                mensual_fmt = mensual.copy()
                mensual_fmt["ingresos"] = mensual_fmt["ingresos"].map(lambda v: f"{v:,.2f} u. m.")
                st.dataframe(mensual_fmt, hide_index=True, width="stretch")

            with col_der:
                st.markdown(f"#### Top {top_n} productos más vendidos")
                png_prod = _generar_png_bytes(graficar_productos, top_productos, "top_productos.png")
                st.image(png_prod, width="stretch")
                st.dataframe(top_productos, hide_index=True, width="stretch")

    with tab_categorias:
        if datos_limpios.empty or categorias_df.empty:
            st.info("No hay filas válidas seleccionadas para analizar categorías.")
        else:
            st.markdown("#### Rentabilidad y participación por categoría")
            png_cat = _generar_png_bytes(graficar_categorias, categorias_df, "ventas_por_categoria.png")
            st.image(png_cat, width="stretch")

            cat_fmt = categorias_df.copy()
            for col in ("ingresos", "costos", "ganancia"):
                cat_fmt[col] = cat_fmt[col].map(lambda v: f"{v:,.2f} u. m.")
            cat_fmt["participacion_pct"] = cat_fmt["participacion_pct"].map(lambda v: f"{v:,.2f} %")
            st.dataframe(cat_fmt, hide_index=True, width="stretch")

    with tab_auditoria:
        if incidencias.empty:
            st.success("El archivo no registró incidencias ni descartes.")
        else:
            agrupado = (
                incidencias.groupby(["motivo", "accion"], as_index=False)["registro"]
                .count()
                .rename(columns={"registro": "ocurrencias"})
                .sort_values(by="ocurrencias", ascending=False)
            )
            st.markdown("#### Resumen de motivos y acciones")
            st.dataframe(agrupado, hide_index=True, width="stretch")

            acciones_disp = ["Todas"] + sorted(incidencias["accion"].unique().tolist())
            accion_elegida = st.selectbox("Filtrar detalle por acción", options=acciones_disp)
            inc_filtradas = (
                incidencias
                if accion_elegida == "Todas"
                else incidencias[incidencias["accion"] == accion_elegida]
            )
            st.markdown(f"#### Detalle de incidencias ({len(inc_filtradas)} anotaciones)")
            st.dataframe(inc_filtradas, hide_index=True, width="stretch")

    with tab_datos:
        datos_para_exportar = datos_limpios if datos_limpios.empty else datos_vista
        excel_bytes = generar_excel_bytes(
            datos_limpios=datos_para_exportar,
            incidencias=incidencias,
            indicadores=indicadores,
            ventas_mensuales=mensual,
            top_productos=top_productos,
            categorias=categorias_df,
        )

        c_exp1, c_exp2 = st.columns(2)
        with c_exp1:
            st.download_button(
                label="Descargar reporte completo en Excel (.xlsx)",
                data=excel_bytes,
                file_name="reporte_ventas.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                width="stretch",
            )
        with c_exp2:
            if st.button("Guardar PNGs y Excel en carpeta resultados/", width="stretch"):
                rutas_guardadas: list[Path] = []
                if not datos_para_exportar.empty:
                    rutas_guardadas.append(
                        graficar_ventas_mensuales(mensual, DIR_GRAFICOS_DEFECTO / "ventas_mensuales.png")
                    )
                    rutas_guardadas.append(
                        graficar_productos(top_productos, DIR_GRAFICOS_DEFECTO / "top_productos.png")
                    )
                    rutas_guardadas.append(
                        graficar_categorias(categorias_df, DIR_GRAFICOS_DEFECTO / "ventas_por_categoria.png")
                    )
                rutas_guardadas.append(
                    exportar_excel(
                        datos_limpios=datos_para_exportar,
                        incidencias=incidencias,
                        indicadores=indicadores,
                        ventas_mensuales=mensual,
                        top_productos=top_productos,
                        categorias=categorias_df,
                        destino=RUTA_EXCEL_DEFECTO,
                    )
                )
                st.success(
                    "Archivos guardados: "
                    + ", ".join(str(r.relative_to(RAIZ_PROYECTO)) for r in rutas_guardadas)
                )

        if not datos_para_exportar.empty:
            vista_limpia = datos_para_exportar.copy()
            vista_limpia["fecha"] = pd.to_datetime(vista_limpia["fecha"]).dt.strftime("%Y-%m-%d")
            vista_limpia["precio"] = vista_limpia["precio"].map(lambda v: f"{v:,.2f}")
            vista_limpia["costo"] = vista_limpia["costo"].map(lambda v: f"{v:,.2f}")
            st.dataframe(vista_limpia, hide_index=True, width="stretch")


if __name__ == "__main__":
    main()
