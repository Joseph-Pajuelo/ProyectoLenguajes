"""Sistema multiparadigma (POO + Programación Funcional) para análisis de ventas."""

from ventas.analisis import (
    AnalizadorVentas,
    calcular_indicadores,
    productos_mas_vendidos,
    ventas_por_mes,
)
from ventas.carga import CargadorDatos
from ventas.exportacion import ExportadorExcel
from ventas.funcional import (
    analisis_por_categoria_puro,
    aplicar_pipeline,
    calcular_estadisticas_numpy,
    calcular_indicadores_puro,
    componer,
    crear_filtro_categoria,
    crear_filtro_margen_minimo,
    filtrar_ventas,
    productos_mas_vendidos_puro,
    resumir_ventas_funcional,
    ventas_por_mes_puro,
)
from ventas.gestor import GestorVentas
from ventas.limpieza import LimpiadorVentas, limpiar_datos
from ventas.modelo import Venta
from ventas.visualizacion import GraficadorVentas

__all__ = [
    "AnalizadorVentas",
    "CargadorDatos",
    "ExportadorExcel",
    "GestorVentas",
    "LimpiadorVentas",
    "Venta",
    "GraficadorVentas",
    "limpiar_datos",
    "calcular_indicadores",
    "ventas_por_mes",
    "productos_mas_vendidos",
    "analisis_por_categoria_puro",
    "aplicar_pipeline",
    "calcular_estadisticas_numpy",
    "calcular_indicadores_puro",
    "componer",
    "crear_filtro_categoria",
    "crear_filtro_margen_minimo",
    "filtrar_ventas",
    "productos_mas_vendidos_puro",
    "resumir_ventas_funcional",
    "ventas_por_mes_puro",
]
