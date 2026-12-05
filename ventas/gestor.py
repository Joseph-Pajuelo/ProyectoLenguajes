"""Orquestador principal de ingesta, limpieza y análisis de ventas."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ventas.analisis import AnalizadorVentas
from ventas.carga import CargadorDatos
from ventas.funcional import (
    aplicar_pipeline,
    crear_filtro_categoria,
    resumir_ventas_funcional,
)
from ventas.limpieza import LimpiadorVentas


class GestorVentas:
    """Coordina la ingesta manual o por CSV y mantiene el estado validado del sistema."""

    def __init__(self) -> None:
        self.cargador: CargadorDatos = CargadorDatos()
        self.limpiador: LimpiadorVentas = LimpiadorVentas()
        self.registros_crudos: list[dict[str, object]] = []
        self.datos_limpios: pd.DataFrame = LimpiadorVentas.dataframe_limpio_vacio()
        self.incidencias: pd.DataFrame = LimpiadorVentas.dataframe_incidencias_vacio()
        self.avisos: list[str] = []
        self.fuente_actual: str = "Sin datos"

    def _reprocesar_registros(self) -> None:
        if not self.registros_crudos:
            self.datos_limpios = LimpiadorVentas.dataframe_limpio_vacio()
            self.incidencias = LimpiadorVentas.dataframe_incidencias_vacio()
            self.limpiador = LimpiadorVentas()
            return

        df_crudo: pd.DataFrame = pd.DataFrame(
            self.registros_crudos,
            columns=list(LimpiadorVentas.COLUMNAS_OBLIGATORIAS),
        )
        self.datos_limpios, self.incidencias = self.limpiador.limpiar(df_crudo)

    def agregar_venta_manual(
        self,
        fecha: str,
        producto: str,
        categoria: str,
        cantidad: object,
        precio: object,
        costo: object,
    ) -> bool:
        """Agrega un registro ingresado por el usuario, lo valida y actualiza el análisis.

        Retorna True si el registro fue aceptado como venta válida; False si fue descartado.
        """
        nuevo_registro: dict[str, object] = {
            "fecha": fecha,
            "producto": producto,
            "categoría": categoria,
            "cantidad": cantidad,
            "precio": precio,
            "costo": costo,
        }
        self.registros_crudos.append(nuevo_registro)
        if self.fuente_actual == "Sin datos":
            self.fuente_actual = "Ingreso manual"
        elif "Ingreso manual" not in self.fuente_actual:
            self.fuente_actual = f"{self.fuente_actual} + Ingreso manual"

        self._reprocesar_registros()
        numero_registro: int = len(self.registros_crudos)
        if self.incidencias.empty:
            return True

        descartado: bool = bool(
            (
                (self.incidencias["registro"] == numero_registro)
                & (self.incidencias["accion"] == "Fila descartada")
            ).any()
        )
        return not descartado

    def cargar_csv_ruta(self, ruta: Path) -> None:
        """Carga y limpia un archivo CSV desde disco reemplazando los registros actuales."""
        df_crudo: pd.DataFrame = self.cargador.cargar_csv(ruta)
        self.registros_crudos = df_crudo.to_dict(orient="records")
        self.avisos = list(self.cargador.avisos)
        self.fuente_actual = Path(ruta).name
        self._reprocesar_registros()

    def cargar_csv_bytes(self, contenido: bytes, nombre: str) -> None:
        """Carga y limpia un archivo CSV subido por el usuario desde memoria."""
        df_crudo: pd.DataFrame = self.cargador.cargar_desde_bytes(contenido, nombre)
        self.registros_crudos = df_crudo.to_dict(orient="records")
        self.avisos = list(self.cargador.avisos)
        self.fuente_actual = nombre
        self._reprocesar_registros()

    def vaciar(self) -> None:
        """Limpia todos los registros y reinicia el estado del gestor."""
        self.registros_crudos = []
        self.datos_limpios = LimpiadorVentas.dataframe_limpio_vacio()
        self.incidencias = LimpiadorVentas.dataframe_incidencias_vacio()
        self.limpiador = LimpiadorVentas()
        self.avisos = []
        self.fuente_actual = "Sin datos"

    def obtener_analizador(self, categorias_filtradas: list[str] | None = None) -> AnalizadorVentas:
        """Retorna un AnalizadorVentas aplicando un pipeline funcional inmutable si hay filtro."""
        if categorias_filtradas is None or self.datos_limpios.empty:
            return AnalizadorVentas(self.datos_limpios)
        # Uso explícito de pipeline funcional + closure de filtrado por categorías
        filtrado: pd.DataFrame = aplicar_pipeline(
            self.datos_limpios,
            crear_filtro_categoria(categorias_filtradas),
        )
        return AnalizadorVentas(filtrado)

    def obtener_resumen_funcional_objetos(self) -> dict[str, float]:
        """Resume las instancias Venta válidas usando map y functools.reduce."""
        return resumir_ventas_funcional(self.limpiador.ventas_validas)

    def obtener_resumen_calidad(self) -> dict[str, int]:
        """Retorna los conteos de calidad de los registros procesados."""
        return self.limpiador.obtener_resumen(total_entrada=len(self.registros_crudos))
