# Sistema de análisis de ventas y rentabilidad para una tienda

## Estado de la etapa 1

Se han creado las carpetas, los módulos reservados y el diseño. Los archivos
Python contienen docstrings; no contienen todavía carga, limpieza, cálculos,
gráficos ni menú. Las firmas siguientes son contratos propuestos, no código
implementado. Las pruebas con pytest comenzarán en la etapa 3.

Python 3.10 o superior. Dependencias de ejecución: pandas, numpy y matplotlib.
pytest se mantiene en requirements-dev.txt. No se requieren bases de datos,
servicios web ni bibliotecas para crear Word dentro de la aplicación.
Las versiones compatibles se resolverán y registrarán al probar el código;
en esta etapa no se afirma haber instalado o validado las dependencias.

## Estructura creada

```text
sistema_ventas/
|-- main.py
|-- ventas/
|   |-- __init__.py
|   |-- carga.py
|   |-- limpieza.py
|   |-- analisis.py
|   `-- visualizacion.py
|-- scripts/generar_datos.py
|-- tests/
|-- datos/
|-- resultados/graficos/
|-- docs/avance_etapa_1.docx
|-- DISENO.md
|-- requirements.txt
|-- requirements-dev.txt
`-- .gitignore
```

Las rutas del programa se resolverán desde la carpeta del proyecto, no desde
el directorio donde se abra la terminal. Los datos originales no se sobrescribirán.
El README y los archivos de pruebas se agregarán en sus etapas correspondientes.

## Alcance y reglas del dominio

- Cada fila representa una línea de venta, no necesariamente un comprobante.
- CSV UTF-8 (se admitirá BOM), separado por comas y con punto decimal.
- Encabezados obligatorios: fecha, producto, categoría, cantidad, precio, costo.
  Se quitarán espacios externos en encabezados, pero se exigirá la tilde de
  categoría. Los encabezados repetidos provocarán ValueError. Las columnas
  adicionales se informarán y excluirán del análisis.
- Fecha estricta de calendario en formato AAAA-MM-DD, sin hora.
- Producto y categoría: texto no vacío tras quitar espacios externos.
  Se conserva la escritura del nombre; no se fusionan mayúsculas ni variantes.
- Cantidad: entero mayor que cero, sin infinitos ni valores no numéricos.
- Precio y costo: importes unitarios numéricos finitos, mayores o iguales a cero.
  El cero es válido para promociones o productos sin costo de adquisición.
- Se usará una sola moneda, expresada como unidades monetarias (u. m.).
- Ganancia = ingresos menos costo de adquisición; no es utilidad neta contable.
  No se modelan impuestos, devoluciones, descuentos ni gastos operativos.
- Un costo mayor que el precio genera una pérdida válida, no una fila inválida.
- Los productos más vendidos se ordenan por suma de unidades; los empates se
  resuelven por nombre de producto. Se mostrarán los cinco primeros por defecto.

## Flujo y paradigmas

```text
main -> CargadorDatos.cargar_y_limpiar
           |-> cargar CSV
           `-> limpiar_datos -> datos nuevos + incidencias
main -> funciones de análisis -> indicadores y tablas
main -> funciones de visualización -> imágenes PNG
```

La clase CargadorDatos guardará únicamente la ruta del CSV. Tendrá cargar()
para la lectura y cargar_y_limpiar() para usar internamente limpiar_datos().
No guardará copias ocultas del DataFrame ni calculará indicadores.

Las funciones de limpieza y análisis recibirán un DataFrame y devolverán
un DataFrame nuevo o un resultado. No modificarán la entrada ni harán print(),
lectura de archivos o escritura. No se usará inplace=True. Su pureza se
demostrará comparando el DataFrame de entrada antes y después de cada llamada.
No hace falta usar lambda o map de forma artificial para aplicar este paradigma.

La carga, el guardado de gráficos y la interacción con el usuario sí tienen
efectos de entrada/salida. Se mantienen fuera de las funciones puras.
Las dependencias van en una dirección; limpieza no importa carga ni main.

## Contratos previstos

En las firmas, pd es pandas y Path proviene de pathlib. Los nombres y las
columnas de salida se fijan aquí para facilitar la implementación posterior.

```python
class CargadorDatos:
    def __init__(self, ruta: Path) -> None: ...
    def cargar(self) -> pd.DataFrame: ...
    def cargar_y_limpiar(self) -> tuple[pd.DataFrame, pd.DataFrame]: ...

def limpiar_datos(datos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]: ...
def calcular_indicadores(datos: pd.DataFrame) -> dict[str, float]: ...
def ventas_por_mes(datos: pd.DataFrame) -> pd.DataFrame: ...
def productos_mas_vendidos(datos: pd.DataFrame, limite: int = 5) -> pd.DataFrame: ...
def graficar_ventas_mensuales(tabla: pd.DataFrame, destino: Path) -> Path: ...
def graficar_productos(tabla: pd.DataFrame, destino: Path) -> Path: ...
```

| Elemento | Resultado previsto |
|---|---|
| limpiar_datos | Tupla con datos limpios e incidencias; el original no cambia. |
| Datos limpios | fecha como datetime, producto y categoría como texto, cantidad entera, precio y costo numéricos; índice nuevo. |
| Incidencias | registro, campo, valor_original, motivo, accion; un registro puede tener varias incidencias. |
| calcular_indicadores | Diccionario: ingresos_totales, costos_totales, ganancia_total. |
| ventas_por_mes | Tabla con mes (AAAA-MM) e ingresos, orden cronológico; meses sin ventas entre el primero y último se muestran con cero. |
| productos_mas_vendidos | Tabla con producto y unidades, orden descendente por unidades. |
| Funciones de gráficos | Ruta de imagen PNG; validan que haya datos antes de guardar. |

## Política de limpieza y trazabilidad

1. Verificar el esquema; los errores estructurales detienen la carga.
2. Identificar cada fila con registro: posición original desde 1, sin contar
   encabezado. No es un número de línea física del archivo ni un ID de venta.
3. Trabajar en una copia. Quitar espacios externos del texto e informar las
   normalizaciones. Conservar valor_original para la auditoría.
4. Validar todas las celdas y registrar todos los motivos de una fila inválida.
   Los valores vacíos, fechas imposibles, cantidades fraccionarias o no positivas,
   importes negativos, infinitos y texto en campos numéricos descartan la fila.
   No se imputan precios ni fechas y no se convierten negativos a positivos.
5. Entre las filas válidas ya normalizadas, detectar duplicados por las seis
   columnas; conservar la primera y registrar el descarte de las posteriores.
6. Devolver datos limpios e incidencias. El menú mostrará registros de entrada,
   conservados y descartados, además de los motivos y acciones. Los descartes
   se cuentan por registros únicos para no duplicar filas con varios errores.

La detección de duplicados es una simplificación académica: dos ventas reales
pueden coincidir en las seis columnas. Se asume que las coincidencias del archivo
ficticio son duplicados insertados. Un identificador de venta quedará como mejora
posible antes de usar el sistema con datos reales.

Si ninguna fila sobrevive, se devuelve una tabla vacía con su esquema y las
incidencias. El menú advertirá la situación y no generará gráficos. Las funciones
de análisis devolverán totales cero y tablas vacías con sus columnas; no fallarán.

## Errores de carga previstos

- Archivo inexistente: FileNotFoundError con la ruta.
- Archivo sin contenido, solo espacios o solo encabezados: ValueError indicando
  que el CSV no contiene registros. No se confunde con un archivo sin filas válidas.
- Columnas obligatorias ausentes o encabezados repetidos: ValueError que los enumere.
- CSV mal formado o codificación incompatible: ValueError con explicación y causa
  original encadenada. Los permisos insuficientes se informan como PermissionError.

## Indicadores y bibliotecas

Para cada fila: ingreso = cantidad * precio; costo de venta = cantidad * costo;
ganancia = ingreso - costo de venta. Los indicadores suman cada importe por fila.
Se conservará precisión de cálculo y se mostrarán dos decimales. En las pruebas
se usarán tolerancias para números en coma flotante.

pandas se usará para tablas, conversión de tipos y agrupaciones; numpy para
generación con semilla y validación de números finitos; matplotlib para guardar
ventas_mensuales.png y top_productos.png. Las figuras se cerrarán tras guardarse.
pytest se utilizará únicamente como herramienta de desarrollo.

## Verificación planificada

En la etapa 3 se probarán errores de archivo, esquema, nulos, espacios, fechas,
duplicados, múltiples errores en una misma fila y conservación del original.
En la etapa 4 se verificarán cálculos manuales, agrupaciones, desempates,
tablas vacías y archivos de gráficos no vacíos. Se incluirá al menos un caso
integrado que cargue un CSV pequeño, lo limpie y calcule sus indicadores.

Ejemplo previsto para los cálculos: 2 unidades a precio 10 y costo 6, más 3
unidades a precio 5 y costo 2. Resultado esperado: ingresos 35, costos 18 y
ganancia 17 u. m. Es un caso de prueba diseñado; aún no se ha ejecutado.

## Etapas pendientes

2. Generador de entre 500 y 1000 registros, varios meses y errores documentados.
3. Carga y limpieza con pruebas.
4. Análisis y visualización con pruebas.
5. Menú y README con instrucciones de instalación y ejecución.
6. Documento actualizado con resultados reales, pruebas y conclusiones.

Fuera del avance: exportación Excel, análisis avanzado por categorías y Streamlit.

## Fuentes oficiales consultadas

Las decisiones del dominio son propias de este proyecto. Para el papel de las
bibliotecas se consultaron las siguientes páginas oficiales, también citadas
en el documento Word. No se atribuyen resultados experimentales a estas fuentes.

- pandas: https://pandas.pydata.org/docs/user_guide/dsintro.html
- NumPy: https://numpy.org/doc/stable/user/whatisnumpy.html
- Matplotlib: https://matplotlib.org/stable/users/explain/quick_start.html
- pytest: https://docs.pytest.org/en/stable/
