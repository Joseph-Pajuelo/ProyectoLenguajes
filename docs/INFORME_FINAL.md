# Sistema de Análisis de Ventas y Rentabilidad para una Tienda

**Informe Final del Proyecto — Arquitectura Multiparadigma, Análisis de Datos y Visualización**

- **Integrantes:**
  - Joseph Pajuelo Cárdenas
  - Fabián Andrés Paredes Huarcaya
  - Aldair Yuvenil Campos Ticlavilca
- **Fecha:** Diciembre de 2026
- **Tecnologías:** Python 3.14 (compatible >= 3.10), `pandas`, `numpy`, `matplotlib`, `streamlit`, `openpyxl`, `pytest`

---

## 1. Introducción
Una tienda que registra sus ventas en CSV necesita transformar esas filas en indicadores reales de ingresos, costos y rentabilidad. Antes de sumar, es indispensable auditar la calidad de los datos: fechas imposibles, precios negativos, cantidades decimales o duplicados distorsionan los resultados. Este proyecto implementa de extremo a extremo la solución diseñada en la Etapa 1 e integra las capacidades de entrega final: interfaz web intuitiva en Streamlit, menú de consola, capa funcional con estadística en NumPy, tres gráficos PNG y exportación a Excel de seis hojas.

## 2. Objetivos
- **Objetivo general:** Desarrollar un sistema multiparadigma en Python (POO + Funcional + Estructurada) que cargue, limpie, analice, grafique y exporte ventas comerciales con trazabilidad y pruebas automatizadas.
- **Objetivos específicos:** Modularizar el dominio en `ventas/`, generar un dataset reproducible (`750` filas, `semilla=42`), auditar incidencias sin alterar la entrada, analizar datos con `pandas` y `numpy`, exponer resultados en web/consola/Excel y validar todo mediante `pytest`.

## 3. Diseño del Sistema y Paradigmas
- **Programación Orientada a Objetos (POO):** 9 clases cohesivas (`Venta`, `LimpiadorVentas`, `CargadorDatos`, `AnalizadorVentas`, `GraficadorVentas`, `ExportadorExcel`, `GestorVentas`, `AplicacionWebVentas`, `MenuConsola`).
- **Programación Funcional (`ventas/funcional.py`):** funciones puras sin mutación (`calcular_indicadores_puro`, `calcular_estadisticas_numpy`, `ventas_por_mes_puro`, `productos_mas_vendidos_puro`, `analisis_por_categoria_puro`), orden superior y closures (`componer`, `aplicar_pipeline`, `crear_filtro_categoria`, `crear_filtro_margen_minimo`) y operadores `map`, `filter` y `functools.reduce` sobre objetos `Venta`.
- **Compatibilidad Etapa 1:** se exponen además `limpiar_datos`, `calcular_indicadores`, `ventas_por_mes` y `productos_mas_vendidos`.

## 4. Análisis y Tratamiento de Datos (`pandas` y `numpy`)
- **Calidad de datos (`datos/ventas_ficticias.csv`):** `750` registros de entrada → **`680` conservados**, **`70` descartados únicos**, **`32` normalizaciones de texto**.
- **`pandas`:** validación de esquemas, conversión temporal (`to_datetime`, `to_period("M")`), relleno de meses sin ventas (`2026-04` en `0.00`), agrupaciones y trazabilidad (`123` anotaciones de auditoría).
- **`numpy`:** generación reproducible (`default_rng(42)`), validación de valores finitos (`np.isfinite`) y estadística descriptiva (`np.mean`, `np.median`, `np.std`, `np.min`, `np.max`, `np.percentile`, `np.where`).

## 5. Código Comentado (Capturas)
- `Venta`: ![codigo_modelo](capturas/codigo_modelo.png)
- `ventas/funcional.py`: ![codigo_funcional](capturas/codigo_funcional.png)
- `LimpiadorVentas`: ![codigo_limpieza](capturas/codigo_limpieza.png)
- `CargadorDatos`: ![codigo_carga](capturas/codigo_carga.png)
- `AnalizadorVentas`: ![codigo_analisis](capturas/codigo_analisis.png)
- `GestorVentas`: ![codigo_gestor](capturas/codigo_gestor.png)
- `GraficadorVentas`: ![codigo_visualizacion](capturas/codigo_visualizacion.png)
- `ExportadorExcel`: ![codigo_exportacion](capturas/codigo_exportacion.png)
- `AplicacionWebVentas`: ![codigo_app](capturas/codigo_app.png)
- `MenuConsola`: ![codigo_main](capturas/codigo_main.png)

## 6. Resultados, Visualizaciones y Ejecución
- **Indicadores generales:** Ingresos **`150,097.41 u. m.`**, Costos **`89,617.20 u. m.`**, Ganancia **`60,480.21 u. m.`**, Margen bruto **`40.29 %`**.
- **Estadísticas NumPy:** Venta promedio **`220.73 u. m.`**, Mediana **`158.14 u. m.`**, Desv. estándar **`201.62 u. m.`**, Rango `[0.00, 922.64]`, Percentiles P25/P75/P90 = `49.51 / 345.38 / 508.81 u. m.`, Rentables **`669 / 680 (98.38 %)`**.

| Vista / Gráfico | Evidencia |
|---|---|
| Ingresos mensuales | ![ventas_mensuales](../resultados/graficos/ventas_mensuales.png) |
| Top 5 productos | ![top_productos](../resultados/graficos/top_productos.png) |
| Ventas por categoría | ![ventas_por_categoria](../resultados/graficos/ventas_por_categoria.png) |
| Web — Resumen | ![app_resumen](capturas/app_resumen.png) |
| Web — Categorías | ![app_categorias](capturas/app_categorias.png) |
| Web — Auditoría | ![app_auditoria](capturas/app_auditoria.png) |
| Web — Datos y Exportar | ![app_datos](capturas/app_datos.png) |
| Consola (`--auto`) | ![terminal_auto](capturas/terminal_auto.png) |

## 7. Pruebas Automatizadas
- **69 pruebas aprobadas en 6.51s** (`python -m pytest -v`) distribuidas en 10 módulos de prueba.
- ![terminal_pytest](capturas/terminal_pytest.png)

## 8. Conclusiones y Fuentes
El enfoque multiparadigma separa limpiamente la lógica matemática pura (POO + Funcional) de la infraestructura de I/O, garantizando resultados reproducibles y auditables. Fuentes: documentación oficial de Python, pandas, NumPy, Matplotlib, Streamlit, OpenPyXL y pytest.
