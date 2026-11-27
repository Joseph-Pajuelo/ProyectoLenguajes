"""Interfaz web en Streamlit orientada a objetos con ingesta de datos del usuario."""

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
    """Aplicación web Streamlit basada en clases para ingesta, limpieza y análisis de ventas."""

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
            div[data-testid="stMetric"] {
                border: 1px solid rgba(128, 128, 128, 0.25);
                border-radius: 10px;
                padding: 12px 16px;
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
        st.sidebar.header("Ingesta de datos")

        with st.sidebar.form("form_venta", clear_on_submit=False):
            st.subheader("Agregar venta manual")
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
                st.sidebar.success("Venta válida agregada y procesada.")
            else:
                st.sidebar.warning("Registro rechazado en validación; revisa Auditoría.")

        st.sidebar.divider()
        archivo_subido = st.sidebar.file_uploader(
            "Subir archivo CSV (UTF-8)",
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

        st.sidebar.divider()
        st.sidebar.caption(
            "Arquitectura POO: `Venta`, `LimpiadorVentas`, `CargadorDatos`, "
            "`AnalizadorVentas`, `GraficadorVentas`, `ExportadorExcel` y `GestorVentas`."
        )
        return top_n, categorias_filtradas

    def _renderizar_metricas(
        self,
        calidad: dict[str, int],
        indicadores: dict[str, float],
    ) -> None:
        st.subheader(f"Calidad de datos — Fuente: {self.gestor.fuente_actual}")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Registros de entrada", f"{calidad['registros_entrada']:,}")
        c2.metric("Registros conservados", f"{calidad['registros_conservados']:,}")
        c3.metric("Registros descartados", f"{calidad['registros_descartados']:,}")
        c4.metric("Normalizaciones de texto", f"{calidad['normalizaciones']:,}")

        st.subheader("Indicadores generales")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Ingresos totales", f"{indicadores['ingresos_totales']:,.2f} u. m.")
        k2.metric("Costos totales", f"{indicadores['costos_totales']:,.2f} u. m.")
        k3.metric("Ganancia total", f"{indicadores['ganancia_total']:,.2f} u. m.")
        k4.metric("Margen bruto", f"{indicadores['margen_pct']:,.2f} %")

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
                "Resumen y gráficos",
                "Análisis por categorías",
                "Auditoría e incidencias",
                "Datos limpios y exportación",
            ]
        )

        with tab_resumen:
            if analizador.datos.empty or mensual.empty:
                st.info("No hay filas válidas para mostrar gráficos de resumen.")
            else:
                col_izq, col_der = st.columns(2)
                with col_izq:
                    st.markdown("#### Ingresos mensuales")
                    png_mes: bytes = self._generar_png_temporal(
                        "graficar_ventas_mensuales", mensual, "ventas_mensuales.png"
                    )
                    st.image(png_mes, width="stretch")
                    mensual_fmt: pd.DataFrame = mensual.copy()
                    mensual_fmt["ingresos"] = mensual_fmt["ingresos"].map(lambda v: f"{v:,.2f} u. m.")
                    st.dataframe(mensual_fmt, hide_index=True, width="stretch")

                with col_der:
                    st.markdown(f"#### Top {top_n} productos más vendidos")
                    png_prod: bytes = self._generar_png_temporal(
                        "graficar_productos", top_productos, "top_productos.png"
                    )
                    st.image(png_prod, width="stretch")
                    st.dataframe(top_productos, hide_index=True, width="stretch")

        with tab_categorias:
            if analizador.datos.empty or categorias_df.empty:
                st.info("No hay filas válidas para analizar categorías.")
            else:
                st.markdown("#### Rentabilidad y participación por categoría")
                png_cat: bytes = self._generar_png_temporal(
                    "graficar_categorias", categorias_df, "ventas_por_categoria.png"
                )
                st.image(png_cat, width="stretch")

                cat_fmt: pd.DataFrame = categorias_df.copy()
                for col in ("ingresos", "costos", "ganancia"):
                    cat_fmt[col] = cat_fmt[col].map(lambda v: f"{v:,.2f} u. m.")
                cat_fmt["participacion_pct"] = cat_fmt["participacion_pct"].map(lambda v: f"{v:,.2f} %")
                st.dataframe(cat_fmt, hide_index=True, width="stretch")

        with tab_auditoria:
            incidencias: pd.DataFrame = self.gestor.incidencias
            if incidencias.empty:
                st.success("No se registraron incidencias ni descartes.")
            else:
                agrupado: pd.DataFrame = (
                    incidencias.groupby(["motivo", "accion"], as_index=False)["registro"]
                    .count()
                    .rename(columns={"registro": "ocurrencias"})
                    .sort_values(by="ocurrencias", ascending=False)
                )
                st.markdown("#### Resumen de motivos y acciones")
                st.dataframe(agrupado, hide_index=True, width="stretch")

                acciones_disp: list[str] = ["Todas"] + sorted(incidencias["accion"].unique().tolist())
                accion_elegida: str = st.selectbox("Filtrar detalle por acción", options=acciones_disp)
                inc_filtradas: pd.DataFrame = (
                    incidencias
                    if accion_elegida == "Todas"
                    else incidencias[incidencias["accion"] == accion_elegida]
                )
                st.markdown(f"#### Detalle de incidencias ({len(inc_filtradas)} anotaciones)")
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
                vista_limpia: pd.DataFrame = analizador.datos.copy()
                vista_limpia["fecha"] = pd.to_datetime(vista_limpia["fecha"]).dt.strftime("%Y-%m-%d")
                vista_limpia["precio"] = vista_limpia["precio"].map(lambda v: f"{v:,.2f}")
                vista_limpia["costo"] = vista_limpia["costo"].map(lambda v: f"{v:,.2f}")
                st.dataframe(vista_limpia, hide_index=True, width="stretch")

    def ejecutar(self) -> None:
        """Renderiza la aplicación completa en Streamlit."""
        st.set_page_config(
            page_title="Sistema de Análisis de Ventas",
            page_icon="📊",
            layout="wide",
        )
        self._aplicar_estilos()

        st.title("Sistema de Análisis de Ventas y Rentabilidad")
        st.caption(
            "Ingesta manual o por CSV, auditoría de calidad, indicadores de rentabilidad, "
            "análisis por categorías y exportación a Excel con arquitectura POO."
        )

        top_n, categorias_filtradas = self._renderizar_sidebar()

        for aviso in self.gestor.avisos:
            st.warning(aviso)

        calidad: dict[str, int] = self.gestor.obtener_resumen_calidad()
        analizador: AnalizadorVentas = self.gestor.obtener_analizador(categorias_filtradas)
        indicadores: dict[str, float] = analizador.calcular_indicadores()

        self._renderizar_metricas(calidad, indicadores)
        if self.gestor.datos_limpios.empty:
            st.warning("No hay registros válidos para graficar; agrega una venta o sube un CSV.")

        self._renderizar_pestanas(analizador, calidad, top_n)


def main() -> None:
    """Punto de entrada de la interfaz web."""
    app = AplicacionWebVentas()
    app.ejecutar()


if __name__ == "__main__":
    main()
