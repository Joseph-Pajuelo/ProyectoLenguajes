"""Punto de entrada de consola multiparadigma (POO + Funcional) mediante MenuConsola."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

RAIZ_PROYECTO = Path(__file__).resolve().parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from scripts.generar_datos import generar_datos_ventas
from ventas.analisis import AnalizadorVentas
from ventas.exportacion import ExportadorExcel
from ventas.gestor import GestorVentas
from ventas.visualizacion import GraficadorVentas

RUTA_CSV_DEFECTO = RAIZ_PROYECTO / "datos" / "ventas_ficticias.csv"
DIR_GRAFICOS_DEFECTO = RAIZ_PROYECTO / "resultados" / "graficos"
RUTA_EXCEL_DEFECTO = RAIZ_PROYECTO / "resultados" / "reporte_ventas.xlsx"


class MenuConsola:
    """Interfaz interactiva en consola que coordina GestorVentas, GraficadorVentas y ExportadorExcel."""

    def __init__(
        self,
        dir_graficos: Path = DIR_GRAFICOS_DEFECTO,
        ruta_excel: Path = RUTA_EXCEL_DEFECTO,
    ) -> None:
        self.gestor: GestorVentas = GestorVentas()
        self.graficador: GraficadorVentas = GraficadorVentas(dir_graficos)
        self.exportador: ExportadorExcel = ExportadorExcel(ruta_excel)

    @staticmethod
    def _resolver_ruta_csv(entrada: str) -> Path:
        texto: str = entrada.strip()
        if not texto:
            return RUTA_CSV_DEFECTO
        candidata = Path(texto)
        if candidata.is_absolute() or candidata.exists():
            return candidata
        return RAIZ_PROYECTO / candidata

    def mostrar_resumen_limpieza(self) -> None:
        resumen: dict[str, int] = self.gestor.obtener_resumen_calidad()
        print("\n=== Resumen de carga y limpieza ===")
        print(f"Fuente:                   {self.gestor.fuente_actual}")
        for aviso in self.gestor.avisos:
            print(f"Aviso: {aviso}")
        print(f"Registros de entrada:     {resumen['registros_entrada']}")
        print(f"Registros conservados:    {resumen['registros_conservados']}")
        print(f"Registros descartados:    {resumen['registros_descartados']}")
        print(f"Normalizaciones de texto: {resumen['normalizaciones']}")

        incidencias: pd.DataFrame = self.gestor.incidencias
        if not incidencias.empty:
            agrupado: pd.DataFrame = (
                incidencias.groupby(["motivo", "accion"], as_index=False)["registro"]
                .count()
                .rename(columns={"registro": "ocurrencias"})
                .sort_values(by="ocurrencias", ascending=False)
            )
            print("\nResumen de motivos y acciones:")
            print(agrupado.to_string(index=False))

    def mostrar_detalle_incidencias(self, limite: int = 30) -> None:
        print("\n=== Detalle de incidencias ===")
        incidencias: pd.DataFrame = self.gestor.incidencias
        if incidencias.empty:
            print("No se registraron incidencias.")
            return
        total: int = len(incidencias)
        print(f"Total de anotaciones en auditoría: {total}")
        print(incidencias.head(limite).to_string(index=False))
        if total > limite:
            print(f"... mostrando {limite} de {total} incidencias.")

    def mostrar_analisis(self) -> None:
        analizador: AnalizadorVentas = self.gestor.obtener_analizador()
        indicadores: dict[str, float] = analizador.calcular_indicadores()
        estadisticas: dict[str, float] = analizador.calcular_estadisticas_avanzadas()
        mensual: pd.DataFrame = analizador.ventas_por_mes()
        top_productos: pd.DataFrame = analizador.productos_mas_vendidos(limite=5)
        categorias: pd.DataFrame = analizador.analisis_por_categoria()

        print("\n=== Indicadores generales ===")
        print(f"Ingresos totales: {indicadores['ingresos_totales']:,.2f} u. m.")
        print(f"Costos totales:   {indicadores['costos_totales']:,.2f} u. m.")
        print(f"Ganancia total:   {indicadores['ganancia_total']:,.2f} u. m.")
        print(f"Margen bruto:     {indicadores['margen_pct']:,.2f} %")

        print("\n=== Estadísticas descriptivas (NumPy) ===")
        print(f"Ticket promedio:     {estadisticas['ticket_promedio']:,.2f} u. m.")
        print(f"Ticket mediana:      {estadisticas['ticket_mediana']:,.2f} u. m.")
        print(f"Desviación estándar: {estadisticas['ticket_desv_std']:,.2f} u. m.")
        print(
            f"Rango de ticket:     [{estadisticas['ticket_min']:,.2f}, "
            f"{estadisticas['ticket_max']:,.2f}] u. m."
        )
        print(
            f"Percentiles P25/P75/P90: {estadisticas['percentil_25']:,.2f} / "
            f"{estadisticas['percentil_75']:,.2f} / {estadisticas['percentil_90']:,.2f} u. m."
        )
        print(
            f"Ventas rentables / pérdida: {estadisticas['ventas_rentables']} / "
            f"{estadisticas['ventas_con_perdida']} "
            f"({estadisticas['tasa_rentabilidad_pct']:,.2f} % rentables)"
        )

        print("\n=== Ventas por mes ===")
        if mensual.empty:
            print("Sin registros válidos para agrupar por mes.")
        else:
            mensual_vista: pd.DataFrame = mensual.copy()
            mensual_vista["ingresos"] = mensual_vista["ingresos"].map(lambda v: f"{v:,.2f}")
            print(mensual_vista.to_string(index=False))

        print("\n=== Productos más vendidos (Top 5) ===")
        if top_productos.empty:
            print("Sin registros válidos para clasificar productos.")
        else:
            print(top_productos.to_string(index=False))

        print("\n=== Análisis por categoría ===")
        if categorias.empty:
            print("Sin registros válidos para analizar categorías.")
        else:
            vista_cat: pd.DataFrame = categorias.copy()
            for col in ("ingresos", "costos", "ganancia", "participacion_pct"):
                vista_cat[col] = vista_cat[col].map(lambda v: f"{v:,.2f}")
            print(vista_cat.to_string(index=False))

    def generar_salidas(self) -> dict[str, object]:
        analizador: AnalizadorVentas = self.gestor.obtener_analizador()
        graficos: list[Path] = []
        if analizador.datos.empty:
            print("\nAdvertencia: No quedaron registros válidos; no se generaron gráficos.")
        else:
            graficos = [
                self.graficador.graficar_ventas_mensuales(analizador.ventas_por_mes()),
                self.graficador.graficar_productos(analizador.productos_mas_vendidos(limite=5)),
                self.graficador.graficar_categorias(analizador.analisis_por_categoria()),
            ]
            print("\n=== Gráficos generados ===")
            for ruta in graficos:
                print(f"- {ruta}")

        ruta_excel: Path = self.exportador.exportar(
            analizador=analizador,
            incidencias=self.gestor.incidencias,
            resumen_calidad=self.gestor.obtener_resumen_calidad(),
        )
        print(f"\n=== Reporte Excel generado ===\n- {ruta_excel}")
        return {"graficos": graficos, "excel": ruta_excel}

    def ingresar_venta_manual(self) -> None:
        print("\n=== Ingreso manual de venta ===")
        try:
            fecha: str = input("Fecha (AAAA-MM-DD): ")
            producto: str = input("Producto: ")
            categoria: str = input("Categoría: ")
            cantidad: str = input("Cantidad (entero > 0): ")
            precio: str = input("Precio unitario: ")
            costo: str = input("Costo unitario: ")
        except (EOFError, KeyboardInterrupt):
            print("\nIngreso cancelado.")
            return

        aceptado: bool = self.gestor.agregar_venta_manual(
            fecha=fecha,
            producto=producto,
            categoria=categoria,
            cantidad=cantidad,
            precio=precio,
            costo=costo,
        )
        if aceptado:
            print("Venta registrada correctamente.")
        else:
            print("El registro fue rechazado en validación. Revisa el detalle de incidencias (opción 3).")

    @staticmethod
    def _mostrar_opciones() -> None:
        print("\n========================================")
        print(" SISTEMA DE ANÁLISIS DE VENTAS")
        print(" Multiparadigma: POO + Funcional")
        print("========================================")
        print("1. Ingresar una venta manual")
        print("2. Cargar y limpiar archivo CSV")
        print("3. Ver detalle de incidencias")
        print("4. Ver indicadores, meses, Top 5 y categorías")
        print("5. Generar gráficos PNG y reporte Excel")
        print("6. Ejecutar flujo completo con CSV de ejemplo")
        print("7. Generar datos ficticios de prueba")
        print("8. Vaciar registros actuales")
        print("0. Salir")

    def ejecutar(self) -> int:
        """Ejecuta el ciclo interactivo del menú en consola."""
        while True:
            self._mostrar_opciones()
            try:
                opcion: str = input("Seleccione una opción: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nSaliendo del sistema.")
                return 0

            if opcion == "0":
                print("Hasta luego.")
                return 0
            if opcion == "1":
                self.ingresar_venta_manual()
            elif opcion == "2":
                try:
                    entrada: str = input(
                        f"Ruta del CSV [Enter para {RUTA_CSV_DEFECTO.relative_to(RAIZ_PROYECTO)}]: "
                    )
                except (EOFError, KeyboardInterrupt):
                    print("\nOperación cancelada.")
                    continue
                ruta_csv: Path = self._resolver_ruta_csv(entrada)
                try:
                    self.gestor.cargar_csv_ruta(ruta_csv)
                    self.mostrar_resumen_limpieza()
                except (FileNotFoundError, PermissionError, ValueError) as exc:
                    print(f"\nError al cargar archivo: {exc}")
            elif opcion == "3":
                self.mostrar_detalle_incidencias()
            elif opcion == "4":
                self.mostrar_analisis()
            elif opcion == "5":
                self.generar_salidas()
            elif opcion == "6":
                try:
                    self.gestor.cargar_csv_ruta(RUTA_CSV_DEFECTO)
                    self.mostrar_resumen_limpieza()
                    self.mostrar_analisis()
                    self.generar_salidas()
                except (FileNotFoundError, PermissionError, ValueError) as exc:
                    print(f"\nError en el flujo completo: {exc}")
            elif opcion == "7":
                resumen_gen = generar_datos_ventas(destino=RUTA_CSV_DEFECTO)
                print(f"\nDatos generados en: {resumen_gen['ruta']}")
                print(f"Total de registros: {resumen_gen['total_registros']}")
            elif opcion == "8":
                self.gestor.vaciar()
                print("\nRegistros vaciados.")
            else:
                print("\nOpción no válida. Elija un número del 0 al 8.")


def ejecutar_flujo_completo(
    ruta_csv: Path | None = None,
    dir_graficos: Path | None = None,
    ruta_excel: Path | None = None,
) -> dict[str, object]:
    """Ejecuta el flujo completo mediante MenuConsola y GestorVentas."""
    csv_objetivo: Path = Path(ruta_csv) if ruta_csv is not None else RUTA_CSV_DEFECTO
    carpeta_graficos: Path = Path(dir_graficos) if dir_graficos is not None else DIR_GRAFICOS_DEFECTO
    excel_objetivo: Path = (
        Path(ruta_excel)
        if ruta_excel is not None
        else (carpeta_graficos.parent / "reporte_ventas.xlsx" if dir_graficos is not None else RUTA_EXCEL_DEFECTO)
    )

    consola = MenuConsola(dir_graficos=carpeta_graficos, ruta_excel=excel_objetivo)
    consola.gestor.cargar_csv_ruta(csv_objetivo)
    consola.mostrar_resumen_limpieza()
    consola.mostrar_analisis()
    salidas: dict[str, object] = consola.generar_salidas()
    resumen: dict[str, int] = consola.gestor.obtener_resumen_calidad()

    return {
        **resumen,
        "datos_limpios": consola.gestor.datos_limpios,
        "incidencias": consola.gestor.incidencias,
        "graficos": salidas["graficos"],
        "excel": salidas["excel"],
    }


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI del sistema de ventas."""
    parser = argparse.ArgumentParser(
        description="Sistema orientado a objetos de análisis de ventas."
    )
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Ejecuta el flujo completo automáticamente sin menú interactivo.",
    )
    parser.add_argument(
        "--csv",
        type=str,
        default="",
        help="Ruta opcional del archivo CSV (por defecto datos/ventas_ficticias.csv).",
    )
    args = parser.parse_args(argv)

    if args.auto:
        ruta: Path = MenuConsola._resolver_ruta_csv(args.csv)
        try:
            ejecutar_flujo_completo(ruta_csv=ruta)
            return 0
        except (FileNotFoundError, PermissionError, ValueError) as exc:
            print(f"Error: {exc}")
            return 1

    return MenuConsola().ejecutar()


if __name__ == "__main__":
    raise SystemExit(main())
