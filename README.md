# Sistema de análisis de ventas y rentabilidad para una tienda

Aplicación en Python **100 % orientada a objetos (POO)** con interfaz web en **Streamlit**, menú de consola, ingesta manual o por archivo CSV, limpieza con auditoría de incidencias, gráficos PNG y exportación a Excel.

## Arquitectura de clases (`ventas/`)

- `Venta` ([ventas/modelo.py](ventas/modelo.py)): representa cada línea de venta validada (`fecha`, `producto`, `categoria`, `cantidad`, `precio`, `costo`) con métodos `calcular_ingreso()`, `calcular_costo_total()` y `calcular_ganancia()`.
- `LimpiadorVentas` ([ventas/limpieza.py](ventas/limpieza.py)): valida formato, valores y duplicados sin modificar el `DataFrame` de entrada, registrando cada anomalía en `incidencias`.
- `CargadorDatos` ([ventas/carga.py](ventas/carga.py)): lee y valida archivos CSV UTF-8 (desde ruta o bytes subidos por el usuario).
- `AnalizadorVentas` ([ventas/analisis.py](ventas/analisis.py)): calcula indicadores financieros, ventas mensuales con ceros intermedios, Top N productos y análisis por categoría.
- `GraficadorVentas` ([ventas/visualizacion.py](ventas/visualizacion.py)): genera los gráficos PNG en `resultados/graficos/`.
- `ExportadorExcel` ([ventas/exportacion.py](ventas/exportacion.py)): construye el libro `.xlsx` con `openpyxl` (en bytes para descarga web o en disco).
- `GestorVentas` ([ventas/gestor.py](ventas/gestor.py)): orquesta la ingesta manual, la carga por CSV, la limpieza y los resúmenes de calidad.

## Instalación

```bash
pip install -r requirements-dev.txt
```

## Uso

```bash
# 1. Abrir la interfaz web en Streamlit (ingesta manual, subida CSV, gráficos y Excel)
python -m streamlit run app.py

# 2. Abrir el menú interactivo en consola o ejecutar flujo automático
python main.py
python main.py --auto

# 3. Ejecutar pruebas automatizadas
pytest -v
```
