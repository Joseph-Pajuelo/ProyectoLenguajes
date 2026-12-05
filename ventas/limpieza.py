"""Limpieza, validación y auditoría de registros de ventas con POO."""

from __future__ import annotations

import datetime
import re
from collections import Counter

import numpy as np
import pandas as pd

from ventas.modelo import Venta


class LimpiadorVentas:
    """Valida, normaliza y audita registros de ventas manteniendo intacta la entrada."""

    COLUMNAS_OBLIGATORIAS: tuple[str, ...] = (
        "fecha",
        "producto",
        "categoría",
        "cantidad",
        "precio",
        "costo",
    )

    COLUMNAS_INCIDENCIAS: tuple[str, ...] = (
        "registro",
        "campo",
        "valor_original",
        "motivo",
        "accion",
    )

    _PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    _PATRON_ENTERO = re.compile(r"^[+-]?\d+$")

    def __init__(self) -> None:
        self.incidencias: list[dict[str, object]] = []
        self.ventas_validas: list[Venta] = []

    @classmethod
    def dataframe_limpio_vacio(cls) -> pd.DataFrame:
        """Retorna un DataFrame vacío con el esquema tipado de ventas limpias."""
        return pd.DataFrame(
            {
                "fecha": pd.Series(dtype="datetime64[us]"),
                "producto": pd.Series(dtype="str"),
                "categoría": pd.Series(dtype="str"),
                "cantidad": pd.Series(dtype="int64"),
                "precio": pd.Series(dtype="float64"),
                "costo": pd.Series(dtype="float64"),
            }
        )

    @classmethod
    def dataframe_incidencias_vacio(cls) -> pd.DataFrame:
        """Retorna un DataFrame vacío con el esquema de auditoría de incidencias."""
        return pd.DataFrame(
            {
                "registro": pd.Series(dtype="int64"),
                "campo": pd.Series(dtype="str"),
                "valor_original": pd.Series(dtype="str"),
                "motivo": pd.Series(dtype="str"),
                "accion": pd.Series(dtype="str"),
            }
        )

    @staticmethod
    def _valor_original_texto(valor: object) -> str:
        if valor is None or (not isinstance(valor, (list, dict, tuple, set)) and pd.isna(valor)):
            return ""
        return str(valor)

    def _validar_esquema(self, datos: pd.DataFrame) -> pd.DataFrame:
        if not isinstance(datos, pd.DataFrame):
            raise TypeError("datos debe ser un DataFrame de pandas.")

        encabezados: list[str] = [str(col).strip() for col in datos.columns]
        conteo: Counter[str] = Counter(encabezados)
        repetidos: list[str] = [col for col, n in conteo.items() if n > 1]
        if repetidos:
            raise ValueError(f"Encabezados repetidos en los datos: {', '.join(repetidos)}")

        faltantes: list[str] = [col for col in self.COLUMNAS_OBLIGATORIAS if col not in conteo]
        if faltantes:
            raise ValueError(f"Faltan columnas obligatorias: {', '.join(faltantes)}")

        copia: pd.DataFrame = datos.copy(deep=True)
        copia.columns = encabezados
        return copia.loc[:, list(self.COLUMNAS_OBLIGATORIAS)]

    def _validar_fecha(self, valor: object) -> tuple[str | None, str | None]:
        if valor is None or pd.isna(valor):
            return None, "Fecha vacía"

        if isinstance(valor, datetime.datetime):
            if valor.hour or valor.minute or valor.second or valor.microsecond:
                return None, "Fecha incluye componente horario"
            return valor.date().isoformat(), None

        if isinstance(valor, datetime.date):
            return valor.isoformat(), None

        if isinstance(valor, str):
            texto: str = valor.strip()
            if not texto:
                return None, "Fecha vacía"
            if not self._PATRON_FECHA.fullmatch(texto):
                return None, "Formato de fecha inválido (se requiere AAAA-MM-DD sin hora)"
            try:
                fecha_valida = datetime.date.fromisoformat(texto)
            except ValueError:
                return None, "Fecha de calendario inexistente"
            return fecha_valida.isoformat(), None

        return None, "Tipo de dato inválido para fecha"

    def _validar_texto(self, valor: object, etiqueta: str) -> tuple[str | None, bool, str | None]:
        vacio: str = "vacía" if etiqueta.lower() == "categoría" else "vacío"
        if valor is None or pd.isna(valor):
            return None, False, f"{etiqueta} {vacio}"
        if not isinstance(valor, str):
            return None, False, f"{etiqueta} debe ser texto"

        limpio: str = valor.strip()
        if not limpio:
            return None, False, f"{etiqueta} {vacio} o solo espacios"

        return limpio, limpio != valor, None

    def _validar_cantidad(self, valor: object) -> tuple[int | None, str | None]:
        if valor is None or pd.isna(valor):
            return None, "Cantidad vacía"
        if isinstance(valor, bool):
            return None, "Cantidad booleana no válida"

        if isinstance(valor, (int, np.integer)):
            entero: int = int(valor)
            return (entero, None) if entero > 0 else (None, "Cantidad debe ser mayor que cero")

        if isinstance(valor, (float, np.floating)):
            flotante: float = float(valor)
            if not np.isfinite(flotante):
                return None, "Cantidad no finita"
            if not flotante.is_integer():
                return None, "Cantidad fraccionaria no permitida"
            entero = int(flotante)
            return (entero, None) if entero > 0 else (None, "Cantidad debe ser mayor que cero")

        if isinstance(valor, str):
            texto: str = valor.strip()
            if not texto:
                return None, "Cantidad vacía"
            if not self._PATRON_ENTERO.fullmatch(texto):
                return None, "Cantidad debe ser entero positivo sin decimales ni texto"
            entero = int(texto)
            return (entero, None) if entero > 0 else (None, "Cantidad debe ser mayor que cero")

        return None, "Tipo de dato inválido para cantidad"

    def _validar_importe(self, valor: object, etiqueta: str) -> tuple[float | None, str | None]:
        if valor is None or pd.isna(valor):
            return None, f"{etiqueta} vacío"
        if isinstance(valor, bool):
            return None, f"{etiqueta} booleano no válido"

        numero: float
        if isinstance(valor, (int, float, np.integer, np.floating)):
            numero = float(valor)
        elif isinstance(valor, str):
            texto: str = valor.strip()
            if not texto:
                return None, f"{etiqueta} vacío"
            try:
                numero = float(texto)
            except ValueError:
                return None, f"{etiqueta} no numérico"
        else:
            return None, f"Tipo de dato inválido para {etiqueta.lower()}"

        if not np.isfinite(numero):
            return None, f"{etiqueta} no finito"
        if numero < 0:
            return None, f"{etiqueta} negativo no permitido"

        return numero, None

    def _registrar_incidencia(
        self,
        registro: int,
        campo: str,
        valor_original: object,
        motivo: str,
        accion: str,
    ) -> None:
        self.incidencias.append(
            {
                "registro": registro,
                "campo": campo,
                "valor_original": self._valor_original_texto(valor_original),
                "motivo": motivo,
                "accion": accion,
            }
        )

    def limpiar(self, datos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Valida todas las filas de datos sin modificarlo y retorna (datos_limpios, incidencias)."""
        self.incidencias = []
        self.ventas_validas = []

        trabajo: pd.DataFrame = self._validar_esquema(datos)
        if trabajo.empty:
            return self.dataframe_limpio_vacio(), self.dataframe_incidencias_vacio()

        vistos: set[tuple[object, ...]] = set()
        columnas: dict[str, list[object]] = {
            col: trabajo[col].tolist() for col in self.COLUMNAS_OBLIGATORIAS
        }

        for registro, (v_fecha, v_prod, v_cat, v_cant, v_prec, v_cost) in enumerate(
            zip(
                columnas["fecha"],
                columnas["producto"],
                columnas["categoría"],
                columnas["cantidad"],
                columnas["precio"],
                columnas["costo"],
            ),
            start=1,
        ):
            errores_fila: list[tuple[str, object, str]] = []
            normalizaciones_fila: list[tuple[str, object]] = []

            fecha_limpia, err_fecha = self._validar_fecha(v_fecha)
            if err_fecha is not None:
                errores_fila.append(("fecha", v_fecha, err_fecha))
            elif isinstance(v_fecha, str) and v_fecha != v_fecha.strip():
                normalizaciones_fila.append(("fecha", v_fecha))

            prod_limpio, prod_norm, err_prod = self._validar_texto(v_prod, "Producto")
            if err_prod is not None:
                errores_fila.append(("producto", v_prod, err_prod))
            elif prod_norm:
                normalizaciones_fila.append(("producto", v_prod))

            cat_limpia, cat_norm, err_cat = self._validar_texto(v_cat, "Categoría")
            if err_cat is not None:
                errores_fila.append(("categoría", v_cat, err_cat))
            elif cat_norm:
                normalizaciones_fila.append(("categoría", v_cat))

            cant_limpia, err_cant = self._validar_cantidad(v_cant)
            if err_cant is not None:
                errores_fila.append(("cantidad", v_cant, err_cant))
            elif isinstance(v_cant, str) and v_cant != v_cant.strip():
                normalizaciones_fila.append(("cantidad", v_cant))

            prec_limpio, err_prec = self._validar_importe(v_prec, "Precio")
            if err_prec is not None:
                errores_fila.append(("precio", v_prec, err_prec))
            elif isinstance(v_prec, str) and v_prec != v_prec.strip():
                normalizaciones_fila.append(("precio", v_prec))

            cost_limpio, err_cost = self._validar_importe(v_cost, "Costo")
            if err_cost is not None:
                errores_fila.append(("costo", v_cost, err_cost))
            elif isinstance(v_cost, str) and v_cost != v_cost.strip():
                normalizaciones_fila.append(("costo", v_cost))

            for campo, original in normalizaciones_fila:
                self._registrar_incidencia(
                    registro=registro,
                    campo=campo,
                    valor_original=original,
                    motivo="Espacios externos en valor de entrada",
                    accion="Normalizado (espacios eliminados)",
                )

            if errores_fila:
                for campo, original, motivo in errores_fila:
                    self._registrar_incidencia(
                        registro=registro,
                        campo=campo,
                        valor_original=original,
                        motivo=motivo,
                        accion="Fila descartada",
                    )
                continue

            assert fecha_limpia is not None
            assert prod_limpio is not None
            assert cat_limpia is not None
            assert cant_limpia is not None
            assert prec_limpio is not None
            assert cost_limpio is not None

            clave_duplicado = (
                fecha_limpia,
                prod_limpio,
                cat_limpia,
                cant_limpia,
                prec_limpio,
                cost_limpio,
            )
            if clave_duplicado in vistos:
                resumen_fila: str = (
                    f"{fecha_limpia} | {prod_limpio} | {cat_limpia} | "
                    f"{cant_limpia} | {prec_limpio} | {cost_limpio}"
                )
                self._registrar_incidencia(
                    registro=registro,
                    campo="registro",
                    valor_original=resumen_fila,
                    motivo="Registro duplicado en las seis columnas",
                    accion="Fila descartada",
                )
                continue

            vistos.add(clave_duplicado)
            self.ventas_validas.append(
                Venta(
                    fecha=fecha_limpia,
                    producto=prod_limpio,
                    categoria=cat_limpia,
                    cantidad=cant_limpia,
                    precio=prec_limpio,
                    costo=cost_limpio,
                )
            )

        if self.ventas_validas:
            df_limpio = pd.DataFrame([venta.a_diccionario() for venta in self.ventas_validas])
            df_limpio["fecha"] = pd.to_datetime(df_limpio["fecha"]).astype("datetime64[us]")
            df_limpio["producto"] = df_limpio["producto"].astype("str")
            df_limpio["categoría"] = df_limpio["categoría"].astype("str")
            df_limpio["cantidad"] = df_limpio["cantidad"].astype("int64")
            df_limpio["precio"] = df_limpio["precio"].astype("float64")
            df_limpio["costo"] = df_limpio["costo"].astype("float64")
        else:
            df_limpio = self.dataframe_limpio_vacio()

        if self.incidencias:
            df_incidencias = pd.DataFrame(self.incidencias)
            df_incidencias["registro"] = df_incidencias["registro"].astype("int64")
            for col in ("campo", "valor_original", "motivo", "accion"):
                df_incidencias[col] = df_incidencias[col].astype("str")
        else:
            df_incidencias = self.dataframe_incidencias_vacio()

        return df_limpio, df_incidencias

    def obtener_resumen(self, total_entrada: int) -> dict[str, int]:
        """Retorna el conteo de entrada, conservados, descartados únicos y normalizaciones."""
        conservados: int = len(self.ventas_validas)
        descartados_unicos: set[int] = {
            int(item["registro"])
            for item in self.incidencias
            if item["accion"] == "Fila descartada"
        }
        normalizaciones: int = sum(
            1 for item in self.incidencias if item["accion"] != "Fila descartada"
        )
        return {
            "registros_entrada": total_entrada,
            "registros_conservados": conservados,
            "registros_descartados": len(descartados_unicos),
            "normalizaciones": normalizaciones,
        }


def limpiar_datos(datos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Función pura de limpieza compatible con el contrato de la Etapa 1."""
    return LimpiadorVentas().limpiar(datos)
