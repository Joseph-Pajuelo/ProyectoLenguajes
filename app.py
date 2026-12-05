"""Interfaz web en Streamlit limpia e intuitiva para análisis de ventas."""

from __future__ import annotations

import hashlib
import sys
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ_PROYECTO = Path(__file__).resolve().parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from scripts.generar_datos import generar_datos_ventas
from ventas.analisis import AnalizadorVentas
from ventas.exportacion import ExportadorExcel
from ventas.gestor import GestorVentas
from ventas.visualizacion import GraficadorVentas


class AplicacionWebVentas:
    """Aplicación web Streamlit para cargar, validar y visualizar ventas de una tienda."""

    def __init__(self) -> None:
        self.ruta_csv_defecto: Path = RAIZ_PROYECTO / "datos" / "ventas_ficticias.csv"
        self.dir_graficos: Path = RAIZ_PROYECTO / "resultados" / "graficos"
        self.ruta_excel: Path = RAIZ_PROYECTO / "resultados" / "reporte_ventas.xlsx"

        if "gestor" not in st.session_state:
            st.session_state["gestor"] = GestorVentas()
        self.gestor: GestorVentas = st.session_state["gestor"]

        if "inicializado" not in st.session_state:
            st.session_state["inicializado"] = True
            if self.ruta_csv_defecto.exists():
                self.gestor.cargar_csv_ruta(self.ruta_csv_defecto)

    @staticmethod
    def _aplicar_estilos() -> None:
        st.markdown(
            """
            <style>
            #MainMenu, footer, [data-testid="stToolbar"] {
                visibility: hidden;
            }
            .block-container {
                padding-top: 1.6rem;
                padding-bottom: 2rem;
                max-width: 1220px;
            }
            .fuente-badge {
                display: inline-block;
                background: #EFF6FF;
                color: #1D4ED8;
                border: 1px solid #BFDBFE;
                border-radius: 999px;
                padding: 4px 12px;
                font-size: 0.85rem;
                font-weight: 500;
                margin-bottom: 0.8rem;
            }
            .seccion-titulo {
                font-size: 0.95rem;
                font-weight: 600;
                color: #475569;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                margin: 1rem 0 0.5rem 0;
            }
            div[data-testid="stMetric"] {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                padding: 14px 16px;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
            }
            div[data-testid="stMetricLabel"] > div {
                font-size: 0.82rem;
                color: #64748B;
                font-weight: 500;
            }
            div[data-testid="stMetricValue"] > div {
                font-size: clamp(1.1rem, 1.45vw, 1.48rem);
                font-weight: 700;
                color: #0F172A;
                white-space: nowrap;
                overflow: visible;
                text-overflow: unset;
            }
            .stat-grid {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 12px;
                margin-top: 0.5rem;
            }
            .stat-card {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                padding: 12px 14px;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            }
            .stat-label {
                font-size: 0.78rem;
                color: #64748B;
                margin-bottom: 4px;
            }
            .stat-value {
                font-size: 1.05rem;
                font-weight: 600;
                color: #0F172A;
            }
            div[data-baseweb="tab-list"] {
                gap: 6px;
                border-bottom: 1px solid #E2E8F0;
                margin-top: 0.8rem;
            }
            button[data-baseweb="tab"] {
                border-radius: 8px 8px 0 0;
                padding: 8px 16px;
                font-weight: 500;
            }
            @media (max-width: 900px) {
                .stat-grid {
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

    @staticmethod
    def _generar_png_temporal(metodo_grafico, tabla: pd.DataFrame, nombre_archivo: str) -> bytes:
        with tempfile.TemporaryDirectory() as tmp_dir:
            graficador_tmp = GraficadorVentas(Path(tmp_dir))
            ruta: Path = getattr(graficador_tmp, metodo_grafico)(tabla, nombre_archivo)
            return ruta.read_bytes()

    def _renderizar_sidebar(self) -> tuple[int, list[str] | None]:
        st.sidebar.header("Datos y Filtros")

        st.sidebar.subheader("Cargar datos")
        archivo_subido = st.sidebar.file_uploader(
            "Subir archivo CSV",
            type=["csv"],
            help="Columnas requeridas: fecha, producto, categoría, cantidad, precio, costo.",
        )
        if archivo_subido is not None:
            contenido_bytes: bytes = archivo_subido.getvalue()
            firma: tuple[str, str] = (
                archivo_subido.name,
                hashlib.sha256(contenido_bytes).hexdigest(),
            )
            if st.session_state.get("ultimo_csv_subido") != firma:
                try:
                    self.gestor.cargar_csv_bytes(contenido_bytes, archivo_subido.name)
                    st.session_state["ultimo_csv_subido"] = firma
                    st.sidebar.success(f"Archivo '{archivo_subido.name}' cargado.")
                except ValueError as exc:
                    st.sidebar.error(f"CSV inválido: {exc}")

        col_btn1, col_btn2 = st.sidebar.columns(2)
        with col_btn1:
            if st.button("Cargar ejemplo", width="stretch"):
                if not self.ruta_csv_defecto.exists():
                    generar_datos_ventas(destino=self.ruta_csv_defecto)
                self.gestor.cargar_csv_ruta(self.ruta_csv_defecto)
                st.session_state.pop("ultimo_csv_subido", None)
                st.rerun()
        with col_btn2:
            if st.button("Vaciar datos", width="stretch"):
                self.gestor.vaciar()
                st.session_state.pop("ultimo_csv_subido", None)
                st.rerun()

        st.sidebar.divider()
        with st.sidebar.expander("Agregar venta manual", expanded=False):
            with st.form("form_venta", clear_on_submit=False):
                fecha: str = st.text_input("Fecha (AAAA-MM-DD)", value="2026-06-15")
                producto: str = st.text_input("Producto", placeholder="Ej. Cuaderno A4")
                categoria: str = st.text_input("Categoría", placeholder="Ej. Papelería")
                cantidad: str = st.text_input("Cantidad", value="1")
                precio: str = st.text_input("Precio unitario", value="10.00")
                costo: str = st.text_input("Costo unitario", value="5.00")
                enviado: bool = st.form_submit_button("Agregar venta", type="primary", width="stretch")

        if enviado:
            aceptado: bool = self.gestor.agregar_venta_manual(
                fecha=fecha,
                producto=producto,
                categoria=categoria,
                cantidad=cantidad,
                precio=precio,
                costo=costo,
            )
            if aceptado:
                st.sidebar.success("Venta agregada correctamente.")
            else:
                st.sidebar.warning("Registro rechazado; revisa la pestaña Auditoría.")

        st.sidebar.divider()
        st.sidebar.subheader("Filtros de vista")
        top_n: int = st.sidebar.slider(
            "Productos en el ranking (Top N)",
            min_value=3,
            max_value=15,
            value=5,
            step=1,
        )

        categorias_filtradas: list[str] | None = None
        if not self.gestor.datos_limpios.empty:
            disponibles: list[str] = sorted(
                self.gestor.datos_limpios["categoría"].unique().tolist()
            )
            categorias_filtradas = st.sidebar.multiselect(
                "Filtrar por categoría",
                options=disponibles,
                default=disponibles,
            )

        return top_n, categorias_filtradas

    def _renderizar_metricas(
        self,
        calidad: dict[str, int],
        indicadores: dict[str, float],
    ) -> None:
        st.markdown('<div class="seccion-titulo">Resumen financiero</div>', unsafe_allow_html=True)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Ingresos totales", f"{indicadores['ingresos_totales']:,.2f} u. m.")
        k2.metric("Costos totales", f"{indicadores['costos_totales']:,.2f} u. m.")
        k3.metric("Ganancia total", f"{indicadores['ganancia_total']:,.2f} u. m.")
        k4.metric("Margen bruto", f"{indicadores['margen_pct']:,.2f} %")

        st.markdown('<div class="seccion-titulo">Calidad de los registros</div>', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Registros de entrada", f"{calidad['registros_entrada']:,}")
        c2.metric("Registros conservados", f"{calidad['registros_conservados']:,}")
        c3.metric("Registros descartados", f"{calidad['registros_descartados']:,}")
        c4.metric("Normalizaciones de texto", f"{calidad['normalizaciones']:,}")

    def _renderizar_pestanas(
        self,
        analizador: AnalizadorVentas,
        calidad: dict[str, int],
        top_n: int,
    ) -> None:
        mensual: pd.DataFrame = analizador.ventas_por_mes()
        top_productos: pd.DataFrame = analizador.productos_mas_vendidos(limite=top_n)
        categorias_df: pd.DataFrame = analizador.analisis_por_categoria()

        tab_resumen, tab_categorias, tab_auditoria, tab_datos = st.tabs(
            [
                "Resumen",
                "Categorías",
                "Auditoría",
                "Datos y Exportar",
            ]
        )

        with tab_resumen:
            if analizador.datos.empty or mensual.empty:
                st.info("No hay ventas válidas para mostrar gráficos.")
            else:
                col_izq, col_der = st.columns(2, gap="large")
                with col_izq:
                    with st.container(border=True):
                        st.markdown("#### Ingresos por mes")
                        png_mes: bytes = self._generar_png_temporal(
                            "graficar_ventas_mensuales", mensual, "ventas_mensuales.png"
                        )
                        st.image(png_mes, width="stretch")
                        mensual_fmt: pd.DataFrame = mensual.copy()
                        mensual_fmt["ingresos"] = mensual_fmt["ingresos"].map(
                            lambda v: f"{v:,.2f} u. m."
                        )
                        st.dataframe(mensual_fmt, hide_index=True, width="stretch")

                with col_der:
                    with st.container(border=True):
                        st.markdown(f"#### Top {top_n} productos más vendidos")
                        png_prod: bytes = self._generar_png_temporal(
                            "graficar_productos", top_productos, "top_productos.png"
                        )
                        st.image(png_prod, width="stretch")
                        st.dataframe(top_productos, hide_index=True, width="stretch")

                estadisticas: dict[str, float] = analizador.calcular_estadisticas_avanzadas()
                st.markdown(
                    '<div class="seccion-titulo">Estadísticas por venta</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"""
                    <div class="stat-grid">
                        <div class="stat-card">
                            <div class="stat-label">Venta promedio</div>
                            <div class="stat-value">{estadisticas['ticket_promedio']:,.2f} u. m.</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Mediana por venta</div>
                            <div class="stat-value">{estadisticas['ticket_mediana']:,.2f} u. m.</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Rango (mín. – máx.)</div>
                            <div class="stat-value">{estadisticas['ticket_min']:,.2f} – {estadisticas['ticket_max']:,.2f} u. m.</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Ventas rentables</div>
                            <div class="stat-value">{estadisticas['ventas_rentables']} / {estadisticas['ventas_rentables'] + estadisticas['ventas_con_perdida']} ({estadisticas['tasa_rentabilidad_pct']:,.1f} %)</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with tab_categorias:
            if analizador.datos.empty or categorias_df.empty:
                st.info("No hay ventas válidas para analizar por categoría.")
            else:
                with st.container(border=True):
                    st.markdown("#### Ingresos y ganancia por categoría")
                    png_cat: bytes = self._generar_png_temporal(
                        "graficar_categorias", categorias_df, "ventas_por_categoria.png"
                    )
                    st.image(png_cat, width="stretch")

                    cat_fmt: pd.DataFrame = categorias_df.copy()
                    for col in ("ingresos", "costos", "ganancia"):
                        cat_fmt[col] = cat_fmt[col].map(lambda v: f"{v:,.2f} u. m.")
                    cat_fmt["participacion_pct"] = cat_fmt["participacion_pct"].map(
                        lambda v: f"{v:,.2f} %"
                    )
                    st.dataframe(cat_fmt, hide_index=True, width="stretch")

        with tab_auditoria:
            incidencias: pd.DataFrame = self.gestor.incidencias
            if incidencias.empty:
                st.success("Todos los registros ingresados son válidos; no hay incidencias.")
            else:
                agrupado: pd.DataFrame = (
                    incidencias.groupby(["motivo", "accion"], as_index=False)["registro"]
                    .count()
                    .rename(columns={"registro": "ocurrencias"})
                    .sort_values(by="ocurrencias", ascending=False)
                )
                st.markdown("#### Resumen de errores y correcciones")
                st.dataframe(agrupado, hide_index=True, width="stretch")

                acciones_disp: list[str] = ["Todas"] + sorted(incidencias["accion"].unique().tolist())
                accion_elegida: str = st.selectbox("Filtrar detalle por acción", options=acciones_disp)
                inc_filtradas: pd.DataFrame = (
                    incidencias
                    if accion_elegida == "Todas"
                    else incidencias[incidencias["accion"] == accion_elegida]
                )
                st.markdown(f"#### Detalle por registro ({len(inc_filtradas)} anotaciones)")
                st.dataframe(inc_filtradas, hide_index=True, width="stretch")

        with tab_datos:
            exportador = ExportadorExcel(self.ruta_excel)
            excel_bytes: bytes = exportador.generar_bytes(
                analizador=analizador,
                incidencias=self.gestor.incidencias,
                resumen_calidad=calidad,
                limite_top=top_n,
            )

            c_exp1, c_exp2 = st.columns(2)
            with c_exp1:
                st.download_button(
                    label="Descargar reporte en Excel (.xlsx)",
                    data=excel_bytes,
                    file_name="reporte_ventas.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary",
                    width="stretch",
                )
            with c_exp2:
                if st.button("Guardar gráficos y Excel en carpeta resultados/", width="stretch"):
                    rutas_guardadas: list[Path] = []
                    if not analizador.datos.empty:
                        graficador = GraficadorVentas(self.dir_graficos)
                        rutas_guardadas.append(graficador.graficar_ventas_mensuales(mensual))
                        rutas_guardadas.append(graficador.graficar_productos(top_productos))
                        rutas_guardadas.append(graficador.graficar_categorias(categorias_df))
                    rutas_guardadas.append(
                        exportador.exportar(
                            analizador=analizador,
                            incidencias=self.gestor.incidencias,
                            resumen_calidad=calidad,
                            limite_top=top_n,
                        )
                    )
                    st.success(
                        "Archivos guardados: "
                        + ", ".join(str(r.relative_to(RAIZ_PROYECTO)) for r in rutas_guardadas)
                    )

            if not analizador.datos.empty:
                st.markdown("#### Registros de ventas validados")
                vista_limpia: pd.DataFrame = analizador.datos.copy()
                vista_limpia["fecha"] = pd.to_datetime(vista_limpia["fecha"]).dt.strftime("%Y-%m-%d")
                vista_limpia["precio"] = vista_limpia["precio"].map(lambda v: f"{v:,.2f}")
                vista_limpia["costo"] = vista_limpia["costo"].map(lambda v: f"{v:,.2f}")
                st.dataframe(vista_limpia, hide_index=True, width="stretch")

    def ejecutar(self) -> None:
        """Renderiza la aplicación completa en Streamlit."""
        st.set_page_config(
            page_title="Panel de Ventas y Rentabilidad",
            page_icon="📊",
            layout="wide",
        )
        self._aplicar_estilos()

        top_n, categorias_filtradas = self._renderizar_sidebar()

        st.title("Panel de Ventas y Rentabilidad")
        st.markdown(
            f'<div class="fuente-badge">Fuente activa: {self.gestor.fuente_actual}</div>',
            unsafe_allow_html=True,
        )

        for aviso in self.gestor.avisos:
            st.warning(aviso)

        calidad: dict[str, int] = self.gestor.obtener_resumen_calidad()
        analizador: AnalizadorVentas = self.gestor.obtener_analizador(categorias_filtradas)
        indicadores: dict[str, float] = analizador.calcular_indicadores()

        self._renderizar_metricas(calidad, indicadores)
        if self.gestor.datos_limpios.empty:
            st.warning("No hay ventas válidas; agrega una venta o sube un archivo CSV.")

        self._renderizar_pestanas(analizador, calidad, top_n)


def main() -> None:
    """Punto de entrada de la interfaz web."""
    app = AplicacionWebVentas()
    app.ejecutar()


if __name__ == "__main__":
    main()
