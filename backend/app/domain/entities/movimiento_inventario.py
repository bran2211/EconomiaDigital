from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum


class TipoMovimientoInventario(str, Enum):
    ENTRADA = "ENTRADA"
    SALIDA = "SALIDA"
    AJUSTE = "AJUSTE"
    TRANSFERENCIA = "TRANSFERENCIA"
    VENTA = "VENTA"
    COMPRA = "COMPRA"


@dataclass
class MovimientoInventario:
    """
    Entidad de dominio para movimientos de inventario (Kardex).

    Registra todos los movimientos de productos (entradas, salidas, ajustes,
    transferencias, ventas, compras) para mantener trazabilidad completa.
    """
    producto_id: int
    fecha: datetime
    tipo: TipoMovimientoInventario
    doc_tipo: str
    doc_ref: str
    cantidad_in: int
    cantidad_out: int
    costo_unitario: Decimal
    usuario_id: int

    # Campos opcionales
    id: Optional[int] = None
    bodega_origen_id: Optional[int] = None
    bodega_destino_id: Optional[int] = None
    observaciones: Optional[str] = None
    saldo_anterior: Optional[int] = None
    saldo_nuevo: Optional[int] = None

    # Metadatos de auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    def __post_init__(self):
        """Validaciones post-inicialización"""
        # Validar que al menos una cantidad sea mayor a 0
        if self.cantidad_in <= 0 and self.cantidad_out <= 0:
            raise ValueError("Al menos una cantidad (entrada o salida) debe ser mayor a 0")

        # Validar que no se registre entrada y salida simultáneamente
        if self.cantidad_in > 0 and self.cantidad_out > 0:
            raise ValueError("No se puede registrar entrada y salida simultáneamente")

        # Validar costo unitario positivo
        if self.costo_unitario <= 0:
            raise ValueError("El costo unitario debe ser mayor a 0")

    @property
    def cantidad_neta(self) -> int:
        """Cantidad neta del movimiento (entrada - salida)"""
        return self.cantidad_in - self.cantidad_out

    @property
    def es_entrada(self) -> bool:
        """Verifica si es un movimiento de entrada"""
        return self.cantidad_in > 0 and self.cantidad_out == 0

    @property
    def es_salida(self) -> bool:
        """Verifica si es un movimiento de salida"""
        return self.cantidad_out > 0 and self.cantidad_in == 0

    @property
    def valor_total(self) -> Decimal:
        """Valor total del movimiento"""
        cantidad = self.cantidad_in if self.es_entrada else self.cantidad_out
        return self.costo_unitario * Decimal(str(cantidad))

    def calcular_saldo_nuevo(self, saldo_anterior: int) -> int:
        """Calcula el nuevo saldo basado en el saldo anterior"""
        return saldo_anterior + self.cantidad_neta

    def __str__(self) -> str:
        direccion = "ENTRADA" if self.es_entrada else "SALIDA"
        cantidad = self.cantidad_in if self.es_entrada else self.cantidad_out
        return f"MovimientoInventario({self.tipo}: {direccion} {cantidad} - {self.doc_ref})"

    def __repr__(self) -> str:
        return (f"MovimientoInventario(id={self.id}, producto_id={self.producto_id}, "
                f"tipo={self.tipo}, fecha={self.fecha}, cantidad_in={self.cantidad_in}, "
                f"cantidad_out={self.cantidad_out}, doc_ref='{self.doc_ref}')")