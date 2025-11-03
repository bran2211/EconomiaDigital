from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, List
from uuid import UUID


class TipoTransaccionEnum(str, Enum):
    INGRESO = "ingreso"
    EGRESO = "egreso"
    TRANSFERENCIA = "transferencia"
    VENTA = "venta"
    COMPRA = "compra"
    AJUSTE_INVENTARIO = "ajuste_inventario"
    DEVOLUCION = "devolucion"


class EstadoTransaccionEnum(str, Enum):
    REGISTRADO = "registrado"
    CONFIRMADO = "confirmado"
    ANULADO = "anulado"


class OrigenTransaccionEnum(str, Enum):
    CAJA = "caja"
    BANCO = "banco"
    SISTEMA = "sistema"


class ReferenciaEnum(str, Enum):
    PEDIDO = "pedido"
    FACTURA_COMPRA = "factura_compra"
    FACTURA_VENTA = "factura_venta"
    AJUSTE = "ajuste"
    OTRO = "otro"


class MonedaEnum(str, Enum):
    GTQ = "GTQ"
    USD = "USD"


class MovimientoInventarioEnum(str, Enum):
    INGRESO = "ingreso"
    EGRESO = "egreso"
    NINGUNO = "ninguno"


@dataclass
class TransaccionDetalle:
    """Detalle de una transacción que puede afectar inventario"""
    id: Optional[int]
    transaccion_id: Optional[int]
    concepto: str
    producto_id: Optional[int]
    bodega_id: Optional[int]
    movimiento_inventario: MovimientoInventarioEnum
    cantidad: Decimal
    precio_unitario: Decimal
    subtotal: Decimal
    impuesto: Decimal
    total_linea: Decimal
    notas: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones básicas del detalle"""
        if self.cantidad < 0:
            raise ValueError("La cantidad no puede ser negativa")
        if self.precio_unitario < 0:
            raise ValueError("El precio unitario no puede ser negativo")
        if self.producto_id and self.movimiento_inventario == MovimientoInventarioEnum.NINGUNO:
            raise ValueError("Si hay producto_id, debe especificar movimiento_inventario")


@dataclass
class Transaccion:
    """
    Entidad de dominio para Transacciones económicas y operativas.

    Centraliza todas las operaciones que afectan cajas e inventario,
    con trazabilidad completa y estados controlados.
    """
    # Identificación
    id: Optional[int]
    numero_transaccion: Optional[str]

    # Clasificación
    tipo: TipoTransaccionEnum
    subtipo: Optional[str]
    estado: EstadoTransaccionEnum
    origen: OrigenTransaccionEnum

    # Relaciones principales
    sucursal_id: int
    caja_origen_id: Optional[int]
    caja_destino_id: Optional[int]
    cliente_id: Optional[int]
    proveedor_id: Optional[int]

    # Referencias externas
    referencia_tipo: Optional[ReferenciaEnum]
    referencia_id: Optional[str]

    # Montos
    moneda: MonedaEnum
    tipo_cambio: Optional[Decimal]
    monto_total: Decimal

    # Información adicional
    descripcion: Optional[str]
    comprobante_url: Optional[str]
    metadata: Optional[dict]

    # Control
    fecha: datetime
    is_reconciled: bool = False
    version: int = 1
    idempotency_key: Optional[str] = None

    # Detalles
    detalles: List[TransaccionDetalle] = None

    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    deleted_by: Optional[int] = None

    def __post_init__(self):
        """Validaciones de negocio"""
        if self.detalles is None:
            self.detalles = []

        if self.monto_total <= 0:
            raise ValueError("El monto total debe ser mayor a cero")

        if self.moneda != MonedaEnum.GTQ and not self.tipo_cambio:
            raise ValueError("Tipo de cambio requerido para moneda diferente a GTQ")

        if self.tipo_cambio and self.tipo_cambio <= 0:
            raise ValueError("El tipo de cambio debe ser mayor a cero")

    # Métodos de negocio
    def es_caja(self) -> bool:
        """Verifica si la transacción afecta caja"""
        return self.tipo in [
            TipoTransaccionEnum.INGRESO,
            TipoTransaccionEnum.EGRESO,
            TipoTransaccionEnum.TRANSFERENCIA,
            TipoTransaccionEnum.VENTA
        ]

    def requiere_cliente(self) -> bool:
        """Verifica si requiere cliente_id"""
        return self.tipo in [
            TipoTransaccionEnum.VENTA,
            TipoTransaccionEnum.DEVOLUCION
        ] and self.subtipo != "devolucion_proveedor"

    def requiere_proveedor(self) -> bool:
        """Verifica si requiere proveedor_id"""
        return self.tipo in [
            TipoTransaccionEnum.COMPRA,
            TipoTransaccionEnum.DEVOLUCION
        ] and self.subtipo == "devolucion_proveedor"

    def requiere_cajas_para_transferencia(self) -> bool:
        """Verifica si requiere caja origen y destino diferentes"""
        return self.tipo == TipoTransaccionEnum.TRANSFERENCIA

    def puede_ser_confirmada(self) -> bool:
        """Verifica si puede ser confirmada"""
        return self.estado == EstadoTransaccionEnum.REGISTRADO

    def puede_ser_anulada(self) -> bool:
        """Verifica si puede ser anulada"""
        return self.estado in [
            EstadoTransaccionEnum.REGISTRADO,
            EstadoTransaccionEnum.CONFIRMADO
        ]

    def puede_ser_editada(self) -> bool:
        """Verifica si puede ser editada"""
        return self.estado == EstadoTransaccionEnum.REGISTRADO

    def calcular_total_detalles(self) -> Decimal:
        """Calcula el total de los detalles"""
        if not self.detalles:
            return Decimal('0.00')
        return sum(detalle.total_linea for detalle in self.detalles)

    def validar_consistencia_totales(self, tolerancia: Decimal = Decimal('0.01')) -> bool:
        """Valida que la suma de detalles coincida con monto_total"""
        if not self.detalles:
            return True

        total_detalles = self.calcular_total_detalles()
        diferencia = abs(self.monto_total - total_detalles)
        return diferencia <= tolerancia

    def validar_transferencia(self) -> bool:
        """Valida las reglas específicas de transferencia"""
        if not self.requiere_cajas_para_transferencia():
            return True

        if not self.caja_origen_id or not self.caja_destino_id:
            raise ValueError("Transferencia requiere caja origen y destino")

        if self.caja_origen_id == self.caja_destino_id:
            raise ValueError("Caja origen y destino deben ser diferentes")

        return True

    @classmethod
    def create_new(
        cls,
        tipo: TipoTransaccionEnum,
        sucursal_id: int,
        monto_total: Decimal,
        origen: OrigenTransaccionEnum = OrigenTransaccionEnum.CAJA,
        moneda: MonedaEnum = MonedaEnum.GTQ,
        descripcion: Optional[str] = None,
        caja_origen_id: Optional[int] = None,
        cliente_id: Optional[int] = None,
        proveedor_id: Optional[int] = None,
        created_by: Optional[int] = None,
        idempotency_key: Optional[str] = None
    ) -> 'Transaccion':
        """Factory method para crear nueva transacción con valores por defecto"""
        return cls(
            id=None,
            numero_transaccion=None,
            tipo=tipo,
            subtipo=None,
            estado=EstadoTransaccionEnum.REGISTRADO,
            origen=origen,
            sucursal_id=sucursal_id,
            caja_origen_id=caja_origen_id,
            caja_destino_id=None,
            cliente_id=cliente_id,
            proveedor_id=proveedor_id,
            referencia_tipo=None,
            referencia_id=None,
            moneda=moneda,
            tipo_cambio=None if moneda == MonedaEnum.GTQ else Decimal('1.0'),
            monto_total=monto_total,
            descripcion=descripcion,
            comprobante_url=None,
            metadata=None,
            fecha=datetime.utcnow(),
            is_reconciled=False,
            version=1,
            idempotency_key=idempotency_key,
            detalles=[],
            created_by=created_by
        )