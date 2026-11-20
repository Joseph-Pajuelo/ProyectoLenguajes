"""Punto de entrada y menú de consola del sistema de ventas.

Etapa 5: coordina carga, limpieza, análisis de indicadores y generación
de gráficos resolviendo rutas desde la carpeta del proyecto.
"""

from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import pandas as pd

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
from ventas.exportacion import exportar_excel
from ventas.limpieza import resumir_limpieza
from ventas.visualizacion import (
    graficar_categorias,
    graficar_productos,
    graficar_ventas_mensuales,
)

RUTA_CSV_DEFECTO = RAIZ_PROYECTO / "datos" / "ventas_ficticias.csv"
DIR_GRAFICOS_DEFECTO = RAIZ_PROYECTO / "resultados" / "graficos"
RUTA_EXCEL_DEFECTO = RAIZ_PROYECTO / "resultados" / "reporte_ventas.xlsx"


def _resolver_ruta_csv(entrada: str) -> Path:
    texto = entrada.strip()
    if not texto:
        return RUTA_CSV_DEFECTO
    candidata = Path(texto)
    if candidata.is_absolute() or candidata.exists():
        return candidata
    return RAIZ_PROYECTO / candidata


def _cargar_con_avisos(ruta_csv: Path) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    with warnings.catch_warnings(record=True) as capturados:
        warnings.simplefilter("always")
        datos_limpios, incidencias = CargadorDatos(ruta_csv).cargar_y_limpiar()
    avisos = [str(w.message) for w in capturados]
    return datos_limpios, incidencias, avisos


def _resumen_limpieza(datos_limpios: pd.DataFrame, incidencias: pd.DataFrame) -> dict[str, int]:
    return resumir_limpieza(datos_limpios, incidencias)


def _imprimir_resumen_limpieza(
    ruta_csv: Path,
    resumen: dict[str, int],
    incidencias: pd.DataFrame,
    avisos: list[str],
) -> None:
    print("\n=== Resumen de carga y limpieza ===")
    print(f"Archivo: {ruta_csv}")
    for aviso in avisos:
        print(f"Aviso: {aviso}")
    print(f"Registros de entrada:     {resumen['registros_entrada']}")
    print(f"Registros conservados:    {resumen['registros_conservados']}")
    print(f"Registros descartados:    {resumen['registros_descartados']}")
    print(f"Normalizaciones de texto: {resumen['normalizaciones']}")

    if not incidencias.empty:
        agrupado = (
            incidencias.groupby(["motivo", "accion"], as_index=False)["registro"]
            .count()
            .rename(columns={"registro": "ocurrencias"})
            .sort_values(by="ocurrencias", ascending=False)
        )
        print("\nResumen de motivos y acciones:")
        print(agrupado.to_string(index=False))


def _imprimir_detalle_incidencias(incidencias: pd.DataFrame, limite: int = 30) -> None:
    print("\n=== Detalle de incidencias ===")
    if incidencias.empty:
        print("No se registraron incidencias.")
        return
    total = len(incidencias)
    print(f"Total de anotaciones en auditoría: {total}")
    print(incidencias.head(limite).to_string(index=False))
    if total > limite:
        print(f"... mostrando {limite} de {total} incidencias.")


def _imprimir_indicadores_y_mensual(datos_limpios: pd.DataFrame) -> pd.DataFrame:
    indicadores = calcular_indicadores(datos_limpios)
    mensual = ventas_por_mes(datos_limpios)

    print("\n=== Indicadores generales ===")
    print(f"Ingresos totales: {indicadores['ingresos_totales']:,.2f} u. m.")
    print(f"Costos totales:   {indicadores['costos_totales']:,.2f} u. m.")
    print(f"Ganancia total:   {indicadores['ganancia_total']:,.2f} u. m.")

    print("\n=== Ventas por mes ===")
    if mensual.empty:
        print("Sin registros válidos para agrupar por mes.")
    else:
        mensual_vista = mensual.copy()
        mensual_vista["ingresos"] = mensual_vista["ingresos"].map(lambda v: f"{v:,.2f}")
        print(mensual_vista.to_string(index=False))

    return mensual


def _imprimir_top_productos(datos_limpios: pd.DataFrame) -> pd.DataFrame:
    top_productos = productos_mas_vendidos(datos_limpios, limite=5)
    print("\n=== Productos más vendidos (Top 5) ===")
    if top_productos.empty:
        print("Sin registros válidos para clasificar productos.")
    else:
        print(top_productos.to_string(index=False))
    return top_productos


def _imprimir_categorias(datos_limpios: pd.DataFrame) -> pd.DataFrame:
    categorias = analisis_por_categoria(datos_limpios)
    print("\n=== Análisis por categoría ===")
    if categorias.empty:
        print("Sin registros válidos para analizar categorías.")
    else:
        vista = categorias.copy()
        for col in ("ingresos", "costos", "ganancia", "participacion_pct"):
            vista[col] = vista[col].map(lambda v: f"{v:,.2f}")
        print(vista.to_string(index=False))
    return categorias


def _imprimir_analisis(
    datos_limpios: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    mensual = _imprimir_indicadores_y_mensual(datos_limpios)
    top_productos = _imprimir_top_productos(datos_limpios)
    categorias = _imprimir_categorias(datos_limpios)
    return mensual, top_productos, categorias


def _generar_graficos(
    datos_limpios: pd.DataFrame,
    mensual: pd.DataFrame,
    top_productos: pd.DataFrame,
    categorias: pd.DataFrame,
    dir_graficos: Path,
) -> list[Path]:
    if datos_limpios.empty:
        print("\nAdvertencia: No quedaron registros válidos tras la limpieza; no se generaron gráficos.")
        return []

    ruta_mes = graficar_ventas_mensuales(mensual, dir_graficos / "ventas_mensuales.png")
    ruta_prod = graficar_productos(top_productos, dir_graficos / "top_productos.png")
    ruta_cat = graficar_categorias(categorias, dir_graficos / "ventas_por_categoria.png")
    print("\n=== Gráficos generados ===")
    print(f"- {ruta_mes}")
    print(f"- {ruta_prod}")
    print(f"- {ruta_cat}")
    return [ruta_mes, ruta_prod, ruta_cat]


def _exportar_reporte_excel(
    datos_limpios: pd.DataFrame,
    incidencias: pd.DataFrame,
    destino: Path,
) -> Path:
    indicadores = calcular_indicadores(datos_limpios)
    mensual = ventas_por_mes(datos_limpios)
    top_productos = productos_mas_vendidos(datos_limpios, limite=5)
    categorias = analisis_por_categoria(datos_limpios)
    ruta_excel = exportar_excel(
        datos_limpios=datos_limpios,
        incidencias=incidencias,
        indicadores=indicadores,
        ventas_mensuales=mensual,
        top_productos=top_productos,
        categorias=categorias,
        destino=destino,
    )
    print(f"\n=== Reporte Excel generado ===\n- {ruta_excel}")
    return ruta_excel


def ejecutar_flujo_completo(
    ruta_csv: Path | None = None,
    dir_graficos: Path | None = None,
    ruta_excel: Path | None = None,
) -> dict[str, object]:
    """Ejecuta carga, limpieza, análisis, gráficos PNG y reporte Excel."""
    csv_objetivo = Path(ruta_csv) if ruta_csv is not None else RUTA_CSV_DEFECTO
    carpeta_graficos = Path(dir_graficos) if dir_graficos is not None else DIR_GRAFICOS_DEFECTO
    excel_objetivo = (
        Path(ruta_excel)
        if ruta_excel is not None
        else (carpeta_graficos.parent / "reporte_ventas.xlsx" if dir_graficos is not None else RUTA_EXCEL_DEFECTO)
    )

    datos_limpios, incidencias, avisos = _cargar_con_avisos(csv_objetivo)
    resumen = _resumen_limpieza(datos_limpios, incidencias)
    _imprimir_resumen_limpieza(csv_objetivo, resumen, incidencias, avisos)
    mensual, top_productos, categorias = _imprimir_analisis(datos_limpios)
    graficos = _generar_graficos(datos_limpios, mensual, top_productos, categorias, carpeta_graficos)
    reporte_excel = _exportar_reporte_excel(datos_limpios, incidencias, excel_objetivo)

    return {
        **resumen,
        "datos_limpios": datos_limpios,
        "incidencias": incidencias,
        "graficos": graficos,
        "excel": reporte_excel,
    }


def _mostrar_opciones() -> None:
    print("\n========================================")
    print(" SISTEMA DE ANÁLISIS DE VENTAS")
    print("========================================")
    print("1. Cargar y limpiar archivo CSV")
    print("2. Ver detalle de incidencias")
    print("3. Ver indicadores y ventas por mes")
    print("4. Ver productos más vendidos")
    print("5. Generar gráficos PNG")
    print("6. Ejecutar flujo completo")
    print("7. Generar datos ficticios de prueba")
    print("8. Ver análisis por categorías")
    print("9. Exportar reporte a Excel")
    print("0. Salir")


def ejecutar_menu() -> int:
    """Inicia el menú interactivo de consola."""
    datos_limpios: pd.DataFrame | None = None
    incidencias: pd.DataFrame | None = None
    ruta_actual: Path | None = None

    while True:
        _mostrar_opciones()
        try:
            opcion = input("Seleccione una opción: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo del sistema.")
            return 0

        if opcion == "0":
            print("Hasta luego.")
            return 0

        if opcion == "1":
            try:
                entrada = input(
                    f"Ruta del CSV [Enter para {RUTA_CSV_DEFECTO.relative_to(RAIZ_PROYECTO)}]: "
                )
            except (EOFError, KeyboardInterrupt):
                print("\nOperación cancelada.")
                continue
            candidata = _resolver_ruta_csv(entrada)
            try:
                datos_limpios, incidencias, avisos = _cargar_con_avisos(candidata)
                ruta_actual = candidata
                resumen = _resumen_limpieza(datos_limpios, incidencias)
                _imprimir_resumen_limpieza(candidata, resumen, incidencias, avisos)
            except (FileNotFoundError, PermissionError, ValueError) as exc:
                print(f"\nError al cargar archivo: {exc}")

        elif opcion == "2":
            if incidencias is None:
                print("\nPrimero cargue un archivo CSV (opción 1 o 6).")
            else:
                _imprimir_detalle_incidencias(incidencias)

        elif opcion == "3":
            if datos_limpios is None:
                print("\nPrimero cargue un archivo CSV (opción 1 o 6).")
            else:
                _imprimir_indicadores_y_mensual(datos_limpios)

        elif opcion == "4":
            if datos_limpios is None:
                print("\nPrimero cargue un archivo CSV (opción 1 o 6).")
            else:
                _imprimir_top_productos(datos_limpios)

        elif opcion == "5":
            if datos_limpios is None:
                print("\nPrimero cargue un archivo CSV (opción 1 o 6).")
            elif datos_limpios.empty:
                print("\nAdvertencia: No quedaron registros válidos tras la limpieza; no se generaron gráficos.")
            else:
                mensual = ventas_por_mes(datos_limpios)
                top_productos = productos_mas_vendidos(datos_limpios, limite=5)
                categorias = analisis_por_categoria(datos_limpios)
                _generar_graficos(datos_limpios, mensual, top_productos, categorias, DIR_GRAFICOS_DEFECTO)

        elif opcion == "6":
            objetivo = ruta_actual or RUTA_CSV_DEFECTO
            try:
                resultado = ejecutar_flujo_completo(objetivo, DIR_GRAFICOS_DEFECTO)
                datos_limpios = resultado["datos_limpios"]
                incidencias = resultado["incidencias"]
                ruta_actual = objetivo
            except (FileNotFoundError, PermissionError, ValueError) as exc:
                print(f"\nError en el flujo completo: {exc}")

        elif opcion == "7":
            resumen_gen = generar_datos_ventas(destino=RUTA_CSV_DEFECTO)
            print(f"\nDatos generados en: {resumen_gen['ruta']}")
            print(f"Total de registros: {resumen_gen['total_registros']}")

        elif opcion == "8":
            if datos_limpios is None:
                print("\nPrimero cargue un archivo CSV (opción 1 o 6).")
            else:
                _imprimir_categorias(datos_limpios)

        elif opcion == "9":
            if datos_limpios is None or incidencias is None:
                print("\nPrimero cargue un archivo CSV (opción 1 o 6).")
            else:
                _exportar_reporte_excel(datos_limpios, incidencias, RUTA_EXCEL_DEFECTO)

        else:
            print("\nOpción no válida. Elija un número del 0 al 9.")


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI del sistema de ventas."""
    parser = argparse.ArgumentParser(
        description="Sistema de análisis de ventas y rentabilidad para una tienda."
    )
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Ejecuta el flujo completo sin menú interactivo y genera los gráficos.",
    )
    parser.add_argument(
        "--csv",
        type=str,
        default="",
        help="Ruta opcional del archivo CSV de ventas (por defecto datos/ventas_ficticias.csv).",
    )
    args = parser.parse_args(argv)

    if args.auto:
        ruta = _resolver_ruta_csv(args.csv)
        try:
            ejecutar_flujo_completo(ruta_csv=ruta, dir_graficos=DIR_GRAFICOS_DEFECTO)
            return 0
        except (FileNotFoundError, PermissionError, ValueError) as exc:
            print(f"Error: {exc}")
            return 1

    return ejecutar_menu()


if __name__ == "__main__":
    raise SystemExit(main())
