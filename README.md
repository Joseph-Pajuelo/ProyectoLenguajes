# Sistema de análisis de ventas y rentabilidad para una tienda

Aplicación en Python con interfaz web en **Streamlit**, menú de consola, limpieza y análisis mediante funciones puras, carga orientada a objetos (`CargadorDatos`), gráficos PNG y exportación a Excel.

## Requisitos

- Python 3.10 o superior
- Dependencias en `requirements.txt` (`pandas`, `numpy`, `matplotlib`, `streamlit`, `openpyxl`)
- Dependencias de desarrollo en `requirements-dev.txt` (`pytest`)

## Instalación

```bash
pip install -r requirements-dev.txt
```

## Uso

1. Generar el archivo de ventas ficticias con errores documentados (`datos/ventas_ficticias.csv`):

```bash
python scripts/generar_datos.py
```

2. Abrir la **interfaz web en Streamlit**:

```bash
streamlit run app.py
```

3. Ejecutar el menú interactivo de consola o el flujo completo automático (gráficos PNG en `resultados/graficos/` y reporte Excel en `resultados/reporte_ventas.xlsx`):

```bash
python main.py
python main.py --auto
```

## Pruebas automatizadas

```bash
pytest -v
```
