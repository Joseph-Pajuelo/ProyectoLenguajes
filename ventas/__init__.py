"""Sistema de análisis de ventas y rentabilidad para una tienda."""

from ventas.analisis import (
    analisis_por_categoria,
    calcular_indicadores,
    productos_mas_vendidos,
    ventas_por_mes,
)
from ventas.carga import CargadorDatos
from ventas.exportacion import exportar_excel, generar_excel_bytes
from ventas.limpieza import (
    COLUMNAS_INCIDENCIAS,
    COLUMNAS_OBLIGATORIAS,
    limpiar_datos,
    resumir_limpieza,
)
from ventas.visualizacion import (
    graficar_categorias,
    graficar_productos,
    graficar_ventas_mensuales,
)

__all__ = [
    "COLUMNAS_INCIDENCIAS",
    "COLUMNAS_OBLIGATORIAS",
    "CargadorDatos",
    "analisis_por_categoria",
    "calcular_indicadores",
    "exportar_excel",
    "generar_excel_bytes",
    "graficar_categorias",
    "graficar_productos",
    "graficar_ventas_mensuales",
    "limpiar_datos",
    "productos_mas_vendidos",
    "resumir_limpieza",
    "ventas_por_mes",
]
