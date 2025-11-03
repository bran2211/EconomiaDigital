from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum

class EstadoPedido(str, Enum):
    PENDIENTE = "PENDIENTE"  # Para transferencias sin comprobante
    PENDIENTE_VALIDACION = "PENDIENTE_VALIDACION"  # Transferencia con comprobante subido
    CONFIRMADO = "CONFIRMADO"  # Contraentrega o transferencia validada
    EN_PREPARACION = "EN_PREPARACION"
    EN_CAMINO = "EN_CAMINO"
    ENTREGADO = "ENTREGADO"
    CANCELADO = "CANCELADO"

class MetodoPago(str, Enum):
    CONTRAENTREGA = "contraentrega"
    TRANSFERENCIA = "transferencia"

class EstadoComprobante(str, Enum):
    PENDIENTE = "PENDIENTE"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"

@dataclass
class DatosEntrega:
    """Datos de entrega del pedido"""
    nombre: str
    telefono: str
    direccion: str
    comentarios: Optional[str] = None

@dataclass
class PedidoItem:
    """Item/producto dentro de un pedido"""
    id: Optional[int] = None
    pedido_id: Optional[int] = None
    producto_id: int = 0
    nombre_producto: str = ""
    codigo_producto: Optional[str] = None
    imagen_url: Optional[str] = None
    descripcion_producto: Optional[str] = None
    precio_unitario: int = 0  # En centavos
    cantidad: int = 0
    subtotal: int = 0  # En centavos
    descuento_unitario: int = 0  # En centavos
    impuesto_unitario: int = 0  # En centavos
    total: int = 0  # En centavos
    created_at: Optional[datetime] = None

    def calcular_totales(self) -> None:
        """Calcular subtotal y total del item"""
        self.subtotal = self.precio_unitario * self.cantidad
        precio_con_descuento = self.precio_unitario - self.descuento_unitario
        precio_con_impuesto = precio_con_descuento + self.impuesto_unitario
        self.total = precio_con_impuesto * self.cantidad

@dataclass
class ComprobanteTransferencia:
    """Comprobante de transferencia bancaria"""
    id: Optional[int] = None
    pedido_id: Optional[int] = None
    numero_transferencia: str = ""
    fecha_transferencia: Optional[date] = None
    monto_transferido: int = 0  # En centavos
    nombre_archivo: str = ""
    ruta_archivo: str = ""
    tipo_archivo: str = ""
    tamaño_archivo: int = 0
    estado_validacion: EstadoComprobante = EstadoComprobante.PENDIENTE
    validado_por: Optional[int] = None
    fecha_validacion: Optional[datetime] = None
    comentarios_validacion: Optional[str] = None
    motivo_rechazo: Optional[str] = None
    comentarios_cliente: Optional[str] = None
    fecha_subida: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

@dataclass
class Pedido:
    """Entidad principal de Pedido"""
    id: Optional[int] = None
    numero_pedido: str = ""
    cliente_id: int = 0
    estado: EstadoPedido = EstadoPedido.PENDIENTE
    metodo_pago: MetodoPago = MetodoPago.CONTRAENTREGA
    datos_entrega: Optional[DatosEntrega] = None
    subtotal: int = 0  # En centavos
    costo_envio: int = 0  # En centavos
    descuentos: int = 0  # En centavos
    impuestos: int = 0  # En centavos
    total: int = 0  # En centavos
    comentarios_cliente: Optional[str] = None
    comentarios_admin: Optional[str] = None
    notas_internas: Optional[str] = None
    fecha_pedido: Optional[datetime] = None
    fecha_confirmacion: Optional[datetime] = None
    fecha_entrega_estimada: Optional[datetime] = None
    fecha_entrega_real: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    procesado_por: Optional[int] = None
    ruta_comprobante: Optional[str] = None  # URL del comprobante en MinIO/S3

    # Relaciones
    items: List[PedidoItem] = None
    comprobantes: List[ComprobanteTransferencia] = None

    def __post_init__(self):
        if self.items is None:
            self.items = []
        if self.comprobantes is None:
            self.comprobantes = []

    def calcular_totales(self) -> None:
        """Calcular totales del pedido basado en sus items"""
        if not self.items:
            self.subtotal = 0
            self.total = self.costo_envio + self.impuestos - self.descuentos
            return

        # Calcular subtotal de todos los items
        self.subtotal = sum(item.subtotal for item in self.items)

        # Calcular total final
        self.total = self.subtotal + self.costo_envio + self.impuestos - self.descuentos

    def agregar_item(self, item: PedidoItem) -> None:
        """Agregar un item al pedido"""
        item.pedido_id = self.id
        item.calcular_totales()
        self.items.append(item)
        self.calcular_totales()

    def puede_ser_cancelado(self) -> bool:
        """Verificar si el pedido puede ser cancelado"""
        estados_cancelables = [
            EstadoPedido.PENDIENTE,
            EstadoPedido.PENDIENTE_VALIDACION,
            EstadoPedido.CONFIRMADO
        ]
        return self.estado in estados_cancelables

    def puede_cambiar_estado(self, nuevo_estado: EstadoPedido) -> bool:
        """Verificar si es válido cambiar al nuevo estado"""
        transiciones_validas = {
            EstadoPedido.PENDIENTE: [
                EstadoPedido.PENDIENTE_VALIDACION,
                EstadoPedido.CONFIRMADO,
                EstadoPedido.CANCELADO
            ],
            EstadoPedido.PENDIENTE_VALIDACION: [
                EstadoPedido.CONFIRMADO,
                EstadoPedido.CANCELADO
            ],
            EstadoPedido.CONFIRMADO: [
                EstadoPedido.EN_PREPARACION,
                EstadoPedido.CANCELADO
            ],
            EstadoPedido.EN_PREPARACION: [
                EstadoPedido.EN_CAMINO
            ],
            EstadoPedido.EN_CAMINO: [
                EstadoPedido.ENTREGADO
            ],
            EstadoPedido.ENTREGADO: [],
            EstadoPedido.CANCELADO: []
        }

        return nuevo_estado in transiciones_validas.get(self.estado, [])

    def requiere_comprobante(self) -> bool:
        """Verificar si el pedido requiere comprobante de transferencia"""
        return self.metodo_pago == MetodoPago.TRANSFERENCIA