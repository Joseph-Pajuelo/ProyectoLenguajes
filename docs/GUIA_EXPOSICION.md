# Guía de Exposición Oral y Ronda de Preguntas

**Proyecto:** Sistema de Análisis de Ventas y Rentabilidad para una Tienda  
**Duración sugerida:** 7 a 9 minutos (incluyendo demostración breve en Streamlit)  
**Presentación asociada:** `docs/presentacion_sistema_ventas.pptx` (9 diapositivas esenciales)

---

## Reparto sugerido por integrante

### 1. Joseph Pajuelo Cárdenas — Contexto, Arquitectura Multiparadigma y Código (Diapositivas 1, 2 y 3 — ~2.5 min)
- **Diapositiva 1 (Portada):** Presenta al equipo y el objetivo del proyecto.
- **Diapositiva 2 (Problema y Objetivos):** Explica por qué una tienda no puede sumar un CSV sin auditarlo primero (fechas imposibles, negativos, duplicados) y los 4 pilares de la solución.
- **Diapositiva 3 (Arquitectura Multiparadigma):** Explica cómo conviven **POO** (`Venta`, `CargadorDatos`, `LimpiadorVentas`, `AnalizadorVentas`, `GestorVentas`), **Programación Funcional** (`ventas/funcional.py` con funciones puras, inmutabilidad, closures, pipelines y `map`/`filter`/`reduce`) y **Estructurada** (flujos e I/O aislados).

### 2. Fabián Andrés Paredes Huarcaya — Limpieza, Calidad, pandas y NumPy (Diapositivas 4 y 5 — ~2.5 min)
- **Diapositiva 4 (Calidad de Datos):** Explica el flujo de auditoría sobre 750 registros (`680` válidos, `70` descartados únicos, `32` normalizaciones de espacios), destacando que **nunca se inventan precios ni se convierten negativos a positivos**.
- **Diapositiva 5 (Resultados Financieros y NumPy):** Presenta los totales (`150,097.41` ingresos, `89,617.20` costos, `60,480.21` ganancia, `40.29 %` margen), las estadísticas de NumPy (media `220.73`, mediana `158.14`, percentiles y `98.38 %` de ventas rentables) y cómo `pandas` rellena con `0.00` el mes sin ventas (`2026-04`).

### 3. Aldair Yuvenil Campos Ticlavilca — Visualizaciones, Demo Web, Pruebas y Cierre (Diapositivas 6, 7, 8 y 9 — ~3 min)
- **Diapositiva 6 (Productos y Categorías):** Comenta el Top 5 liderado por *Lámpara LED Escritorio* (`392` unidades) y que *Tecnología* (`36.84 %`) y *Accesorios* (`34.82 %`) concentran más del `71 %` de los ingresos.
- **Diapositiva 7 (Demo en vivo en `http://localhost:8501`):** Muestra brevemente las 4 pestañas (`Resumen`, `Categorías`, `Auditoría`, `Datos y Exportar`), el filtro por categoría y la descarga Excel de 6 hojas.
- **Diapositiva 8 (Pruebas):** Destaca las **69 pruebas `pytest` aprobadas** y el caso comprobable a mano (`35 / 18 / 17 u. m.`).
- **Diapositiva 9 (Conclusiones):** Cierra con las conclusiones y abre la ronda de preguntas.

---

## Banco de Preguntas y Respuestas Rápidas (Ronda de Preguntas)

1. **¿Dónde se evidencia exactamente la Programación Funcional?**  
   En `ventas/funcional.py`: todas sus funciones son puras (no mutan el DataFrame ni hacen I/O), implementa composición (`componer`, `aplicar_pipeline`), closures (`crear_filtro_categoria`, `crear_filtro_margen_minimo`) y utiliza `filter`, `map` y `functools.reduce` sobre objetos `Venta`. Además, `AnalizadorVentas` y `GestorVentas` integran directamente esas funciones.
2. **¿Cómo garantizan que el DataFrame original no se modifica?**  
   No se usa `inplace=True` en todo el proyecto; `AnalizadorVentas.__init__` y `aplicar_pipeline` realizan `copy(deep=True)`, y `tests/test_funcional.py` y `tests/test_analisis.py` lo verifican con `pd.testing.assert_frame_equal`.
3. **¿Para qué se usa NumPy si ya tienen pandas?**  
   `numpy` se usa para generación reproducible (`np.random.default_rng(42)`), validación de números finitos (`np.isfinite`), operaciones vectorizadas (`np.multiply`, `np.sum`) y estadística descriptiva (`np.mean`, `np.median`, `np.std`, `np.percentile`, `np.where`).
4. **¿Por qué un registro con `costo > precio` o `precio = 0` no se descarta?**  
   Porque en el dominio comercial una promoción gratuita (`precio = 0`) o una venta a pérdida (`costo > precio`) es válida contablemente; en la muestra de 680 filas válidas existen 11 ventas con pérdida legítima.
5. **¿Cómo detectan duplicados y qué limitación reconocen?**  
   Se detectan por coincidencia exacta de las seis columnas **después** de eliminar espacios externos; se conserva la primera ocurrencia. Su limitación académica es que dos ventas reales idénticas requieren un ID de transacción único en producción.
6. **¿Por qué abril (`2026-04`) aparece con `0.00` en el gráfico mensual?**  
   Porque `ventas_por_mes_puro` construye un rango continuo de meses con `pd.period_range` y aplica `reindex(..., fill_value=0.0)` para no ocultar meses sin actividad.
7. **¿Por qué hay 70 filas descartadas pero 123 anotaciones en Auditoría?**  
   Porque una sola fila inválida puede tener varios errores simultáneos (por ejemplo fecha inválida + cantidad 0 + precio negativo) y además existen 32 normalizaciones de espacios en filas válidas; `obtener_resumen()` cuenta registros descartados únicos por número de registro.
8. **¿Qué pasa si se sube un CSV donde todas las filas son inválidas?**  
   No falla: `LimpiadorVentas` retorna DataFrames vacíos con su esquema tipado, `AnalizadorVentas` retorna ceros y tablas vacías, y tanto la consola como la web advierten al usuario evitando generar gráficos vacíos.
9. **¿Cómo mantienen idéntica la lógica entre consola y web?**  
   Ambas interfaces (`MenuConsola` en `main.py` y `AplicacionWebVentas` en `app.py`) delegan toda la ingesta, limpieza y análisis en la misma clase `GestorVentas`.
10. **¿Cómo verificaron el funcionamiento antes de entregar?**  
    Con `python -m pytest -v` (69 pruebas aprobadas incluyendo `AppTest` de Streamlit), `python main.py --auto` y revisión visual en navegador sobre `http://localhost:8501`.
