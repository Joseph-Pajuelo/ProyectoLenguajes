# Sistema de análisis de ventas y rentabilidad para una tienda

Aplicación en Python con arquitectura **multiparadigma (Programación Orientada a Objetos + Programación Funcional)**, interfaz web en **Streamlit**, menú interactivo de consola, ingesta manual o por archivo CSV, limpieza con auditoría de incidencias, análisis estadístico con `pandas` y `numpy`, gráficos PNG con `matplotlib` y exportación a Excel.

## Arquitectura multiparadigma (`ventas/`)

### Capa Orientada a Objetos (POO)
- `Venta` ([ventas/modelo.py](ventas/modelo.py)): representa cada línea de venta validada (`fecha`, `producto`, `categoría`, `cantidad`, `precio`, `costo`) con métodos `calcular_ingreso()`, `calcular_costo_total()` y `calcular_ganancia()`.
- `LimpiadorVentas` ([ventas/limpieza.py](ventas/limpieza.py)): valida formato, valores y duplicados sin modificar el `DataFrame` de entrada, registrando cada anomalía en `incidencias`.
- `CargadorDatos` ([ventas/carga.py](ventas/carga.py)): lee y valida archivos CSV UTF-8 (desde ruta o bytes subidos por el usuario).
- `AnalizadorVentas` ([ventas/analisis.py](ventas/analisis.py)): orquesta indicadores financieros, estadísticas descriptivas con NumPy, ventas mensuales con ceros intermedios, Top N productos y análisis por categoría delegando en las funciones puras de `ventas/funcional.py`.
- `GraficadorVentas` ([ventas/visualizacion.py](ventas/visualizacion.py)): genera los gráficos PNG en `resultados/graficos/`.
- `ExportadorExcel` ([ventas/exportacion.py](ventas/exportacion.py)): construye el libro `.xlsx` con `openpyxl` (6 hojas estilizadas).
- `GestorVentas` ([ventas/gestor.py](ventas/gestor.py)): orquesta la ingesta manual, la carga por CSV, el pipeline funcional de filtrado por categoría, el resumen funcional de objetos `Venta` y los resúmenes de calidad.

### Capa de Programación Funcional y NumPy ([ventas/funcional.py](ventas/funcional.py))
- **Funciones puras e inmutables**: `calcular_indicadores_puro()`, `calcular_estadisticas_numpy()`, `ventas_por_mes_puro()`, `productos_mas_vendidos_puro()`, `analisis_por_categoria_puro()`.
- **Orden superior, closures y composición**: `componer()`, `aplicar_pipeline()`, `crear_filtro_categoria()`, `crear_filtro_margen_minimo()`.
- **Operadores funcionales sobre objetos `Venta`**: `filtrar_ventas()` (con `filter` y salida en tupla inmutable) y `resumir_ventas_funcional()` (con `map` y `functools.reduce`).
- **Estadística descriptiva con NumPy**: media, mediana, desviación estándar, rango min/máx, percentiles (P25, P75, P90) y conteo vectorizado (`np.where`) de ventas rentables vs. ventas con pérdida.

## Documentación del proyecto (`docs/`)
- `docs/informe_final_sistema_ventas.docx` y `docs/INFORME_FINAL.md`: informe técnico completo con portada, introducción, objetivos, diseño multiparadigma, análisis `pandas`/`numpy`, código comentado con capturas, pruebas, gráficos, conclusiones y fuentes.
- `docs/GUIA_EXPOSICION.md`: guion de exposición oral, distribución sugerida y preguntas frecuentes.
- `docs/capturas/`: capturas del código fuente, consola, `pytest` y vistas reales de Streamlit.

## Instalación

```bash
pip install -r requirements-dev.txt
```

## Uso

```bash
# 1. Abrir la interfaz web en Streamlit (ingesta manual, subida CSV, gráficos, NumPy y Excel)
python -m streamlit run app.py

# 2. Abrir el menú interactivo en consola o ejecutar flujo automático
python main.py
python main.py --auto

# 3. Ejecutar pruebas automatizadas
pytest -v
```
