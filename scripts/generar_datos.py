"""Generador reproducible de ventas ficticias con errores intencionales.

Etapa 2: produce entre 500 y 1000 registros de varios meses en formato CSV UTF-8,
documentando las anomalías y casos borde incluidos para validar la limpieza.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import numpy as np

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
DESTINO_POR_DEFECTO = RAIZ_PROYECTO / "datos" / "ventas_ficticias.csv"
ENCABEZADOS = ["fecha", "producto", "categoría", "cantidad", "precio", "costo"]

# Catálogo base: (producto, categoría, precio_unitario, costo_unitario)
CATALOGO_BASE: tuple[tuple[str, str, float, float], ...] = (
    ("Cuaderno A4 Rayado", "Papelería", 12.50, 7.20),
    ("Lapicero Gel Azul", "Papelería", 3.50, 1.40),
    ("Resaltador Pastel", "Papelería", 4.80, 2.10),
    ("Mouse Inalámbrico", "Tecnología", 48.00, 29.00),
    ("Teclado Compacto", "Tecnología", 85.00, 52.50),
    ("Audífonos USB-C", "Tecnología", 62.00, 38.00),
    ("Cable HDMI 2m", "Accesorios", 22.00, 10.50),
    ("Soporte Laptop", "Accesorios", 54.00, 31.00),
    ("Mochila Urbana", "Accesorios", 110.00, 68.00),
    ("Termo Acero 500ml", "Hogar", 39.90, 21.00),
    ("Lámpara LED Escritorio", "Hogar", 74.00, 44.00),
)

# Meses activos (se omite abril intencionalmente para verificar relleno con 0 en ventas_por_mes)
MESES_ACTIVOS: tuple[tuple[int, int, int], ...] = (
    (2026, 1, 31),
    (2026, 2, 28),
    (2026, 3, 31),
    (2026, 5, 31),
    (2026, 6, 30),
)


def _fecha_aleatoria(rng: np.random.Generator) -> str:
    anio, mes, dias_mes = MESES_ACTIVOS[int(rng.integers(0, len(MESES_ACTIVOS)))]
    dia = int(rng.integers(1, dias_mes + 1))
    return date(anio, mes, dia).isoformat()


def _fila_valida(rng: np.random.Generator) -> list[str]:
    producto, categoria, precio_base, costo_base = CATALOGO_BASE[
        int(rng.integers(0, len(CATALOGO_BASE)))
    ]
    cantidad = int(rng.integers(1, 9))
    variacion = float(rng.uniform(0.95, 1.05))
    precio = round(precio_base * variacion, 2)
    costo = round(costo_base, 2)
    return [_fecha_aleatoria(rng), producto, categoria, str(cantidad), f"{precio:.2f}", f"{costo:.2f}"]


def generar_datos_ventas(
    destino: Path | None = None,
    total_registros: int = 750,
    semilla: int = 42,
) -> dict[str, object]:
    """Genera un archivo CSV reproducible con ventas válidas y errores documentados.

    Args:
        destino: Ruta del archivo CSV de salida. Si es None, usa datos/ventas_ficticias.csv.
        total_registros: Cantidad total de filas de datos (entre 500 y 1000).
        semilla: Semilla para el generador aleatorio de NumPy.

    Returns:
        Diccionario con la ruta generada, el total de filas y el conteo por tipo de caso.
    """
    if isinstance(total_registros, bool) or not isinstance(total_registros, int):
        raise ValueError("total_registros debe ser un entero entre 500 y 1000.")
    if not 500 <= total_registros <= 1000:
        raise ValueError("total_registros debe estar entre 500 y 1000.")

    ruta_salida = Path(destino) if destino is not None else DESTINO_POR_DEFECTO
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(semilla)

    # Proporción fija de casos especiales para cubrir todas las reglas del dominio
    conteo_espacios = max(8, round(total_registros * 0.025))
    conteo_vacios = max(6, round(total_registros * 0.016))
    conteo_fechas_inv = max(6, round(total_registros * 0.016))
    conteo_cant_inv = max(6, round(total_registros * 0.016))
    conteo_imp_inv = max(6, round(total_registros * 0.016))
    conteo_multiples = max(5, round(total_registros * 0.012))
    conteo_duplicados = max(6, round(total_registros * 0.016))
    conteo_perdida = max(4, round(total_registros * 0.010))
    conteo_promo = max(3, round(total_registros * 0.008))

    especiales = (
        conteo_espacios
        + conteo_vacios
        + conteo_fechas_inv
        + conteo_cant_inv
        + conteo_imp_inv
        + conteo_multiples
        + conteo_duplicados
        + conteo_perdida
        + conteo_promo
    )
    conteo_base_validas = total_registros - especiales

    filas: list[list[str]] = [_fila_valida(rng) for _ in range(conteo_base_validas)]
    filas_base_referencia = list(filas)

    # Casos borde válidos: precio 0 (promoción) / costo 0 / costo > precio (pérdida válida)
    for idx in range(conteo_promo):
        fila = _fila_valida(rng)
        if idx % 2 == 0:
            fila[4] = "0.00"
        else:
            fila[5] = "0.00"
        filas.append(fila)

    for _ in range(conteo_perdida):
        fila = _fila_valida(rng)
        costo = float(fila[5])
        fila[4] = f"{max(1.0, costo * 0.65):.2f}"
        filas.append(fila)

    # Espacios externos en texto (normalizables y válidas)
    for idx in range(conteo_espacios):
        fila = _fila_valida(rng)
        if idx % 3 == 0:
            fila[1] = f"  {fila[1]}  "
            fila[2] = f" {fila[2]} "
        elif idx % 2 == 0:
            fila[1] = f" {fila[1]}"
        else:
            fila[2] = f"{fila[2]}  "
        filas.append(fila)

    # Campos vacíos o solo espacios
    opciones_vacios = [0, 1, 2, 3, 4, 5]
    for idx in range(conteo_vacios):
        fila = _fila_valida(rng)
        col = opciones_vacios[idx % len(opciones_vacios)]
        fila[col] = "   " if col in (1, 2) and idx % 2 == 0 else ""
        filas.append(fila)

    # Fechas inválidas (imposibles, mal formateadas o con hora)
    fechas_malas = [
        "2026-02-30",
        "2026-13-05",
        "15/03/2026",
        "2026-05-10 14:30:00",
        "2026-01-09T08:00:00",
        "fecha-invalida",
    ]
    for idx in range(conteo_fechas_inv):
        fila = _fila_valida(rng)
        fila[0] = fechas_malas[idx % len(fechas_malas)]
        filas.append(fila)

    # Cantidades inválidas (<= 0, fraccionarias, texto o infinito)
    cantidades_malas = ["0", "-4", "1.5", "2.0", "tres", "inf"]
    for idx in range(conteo_cant_inv):
        fila = _fila_valida(rng)
        fila[3] = cantidades_malas[idx % len(cantidades_malas)]
        filas.append(fila)

    # Importes inválidos (negativos, infinitos, NaN o texto)
    importes_malos = [
        (4, "-15.50"),
        (5, "-8.00"),
        (4, "inf"),
        (5, "-inf"),
        (4, "nan"),
        (5, "gratis"),
    ]
    for idx in range(conteo_imp_inv):
        fila = _fila_valida(rng)
        col, val = importes_malos[idx % len(importes_malos)]
        fila[col] = val
        filas.append(fila)

    # Múltiples errores simultáneos en una misma fila
    for idx in range(conteo_multiples):
        fila = _fila_valida(rng)
        fila[0] = "2026-02-29" if idx % 2 == 0 else "2026-06-31"
        fila[3] = "0" if idx % 2 == 0 else "-2"
        fila[4] = "-10.00"
        if idx % 3 == 0:
            fila[1] = ""
        filas.append(fila)

    # Duplicados exactos y duplicados detectables tras quitar espacios externos
    for idx in range(conteo_duplicados):
        origen = list(filas_base_referencia[idx % len(filas_base_referencia)])
        if idx % 2 == 1:
            origen[1] = f"  {origen[1]}  "
        filas.append(origen)

    indices = rng.permutation(len(filas))
    filas_mezcladas = [filas[int(i)] for i in indices]

    with ruta_salida.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(ENCABEZADOS)
        escritor.writerows(filas_mezcladas)

    return {
        "ruta": ruta_salida,
        "total_registros": len(filas_mezcladas),
        "semilla": semilla,
        "errores_insertados": {
            "espacios_externos": conteo_espacios,
            "campos_vacios": conteo_vacios,
            "fechas_invalidas": conteo_fechas_inv,
            "cantidades_invalidas": conteo_cant_inv,
            "importes_invalidos": conteo_imp_inv,
            "multiples_errores_fila": conteo_multiples,
            "duplicados": conteo_duplicados,
            "perdida_valida": conteo_perdida,
            "promocion_o_costo_cero": conteo_promo,
        },
    }


def main() -> None:
    """Ejecuta el generador por línea de comandos e informa el resumen."""
    resumen = generar_datos_ventas()
    errores = resumen["errores_insertados"]
    print(f"Archivo generado: {resumen['ruta']}")
    print(f"Total de registros: {resumen['total_registros']} (semilla={resumen['semilla']})")
    print("Detalle de casos insertados:")
    for nombre, cantidad in errores.items():
        print(f"  - {nombre}: {cantidad}")


if __name__ == "__main__":
    main()
