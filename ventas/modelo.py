"""Modelo de dominio para una línea de venta."""

from __future__ import annotations


class Venta:
    """Representa una venta unitaria validada con sus métodos de rentabilidad."""

    def __init__(
        self,
        fecha: str,
        producto: str,
        categoria: str,
        cantidad: int,
        precio: float,
        costo: float,
    ) -> None:
        self.fecha: str = fecha
        self.producto: str = producto
        self.categoria: str = categoria
        self.cantidad: int = cantidad
        self.precio: float = precio
        self.costo: float = costo

    def calcular_ingreso(self) -> float:
        """Retorna el ingreso total de la venta (cantidad * precio)."""
        return float(self.cantidad * self.precio)

    def calcular_costo_total(self) -> float:
        """Retorna el costo total de adquisición (cantidad * costo)."""
        return float(self.cantidad * self.costo)

    def calcular_ganancia(self) -> float:
        """Retorna la ganancia bruta de la venta (ingreso - costo total)."""
        return self.calcular_ingreso() - self.calcular_costo_total()

    def a_diccionario(self) -> dict[str, object]:
        """Convierte la instancia a un diccionario con los encabezados del dominio."""
        return {
            "fecha": self.fecha,
            "producto": self.producto,
            "categoría": self.categoria,
            "cantidad": self.cantidad,
            "precio": self.precio,
            "costo": self.costo,
        }
