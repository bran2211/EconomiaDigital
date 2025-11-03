"""
Schemas para el sistema de pedidos.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class DatosEntregaSchema(BaseModel):
    """Schema para datos de entrega del pedido."""
    nombre: str = Field(..., description="Nombre de quien recibe")
    telefono: str = Field(..., description="Teléfono de contacto")
    direccion: str = Field(..., description="Dirección de entrega")
    comentarios: Optional[str] = Field(None, description="Comentarios adicionales")


class PedidoItemResponse(BaseModel):
    """Schema de respuesta para items de pedido."""
    id: int
    producto_id: int
    nombre_producto: str
    codigo_producto: str
    imagen_url: Optional[str] = None
    precio_unitario: int  # En centavos
    cantidad: int
    subtotal: int  # En centavos
    total: int  # En centavos


class PedidoResponse(BaseModel):
    """Schema de respuesta para pedidos."""
    id: int
    numero_pedido: str
    cliente_id: int
    estado: str
    metodo_pago: str
    subtotal: int  # En centavos
    costo_envio: int  # En centavos
    total: int  # En centavos
    fecha_pedido: datetime
    fecha_confirmacion: Optional[datetime] = None
    procesado_por: Optional[int] = None
    datos_entrega: DatosEntregaSchema
    comentarios_cliente: Optional[str] = None
    items: List[PedidoItemResponse] = []

    class Config:
        from_attributes = True


class PedidoListResponse(BaseModel):
    """Schema para lista de pedidos."""
    id: int
    numero_pedido: str
    estado: str
    metodo_pago: str
    total: int
    fecha_pedido: datetime
    datos_entrega: DatosEntregaSchema

    class Config:
        from_attributes = True


class PedidoCreateRequest(BaseModel):
    """Schema para crear pedido (no usado directamente, se usa CheckoutCreate)."""
    metodo_pago: str
    datos_entrega: DatosEntregaSchema
    comentarios_cliente: Optional[str] = None


class PedidoUpdateRequest(BaseModel):
    """Schema para actualizar pedido."""
    estado: Optional[str] = None
    comentarios_admin: Optional[str] = None


class ComprobanteResponse(BaseModel):
    """Schema de respuesta para comprobantes."""
    id: int
    pedido_id: int
    numero_transferencia: str
    fecha_transferencia: datetime
    monto_transferido: int  # En centavos
    nombre_archivo: str
    estado_validacion: str
    comentarios_cliente: Optional[str] = None
    comentarios_validacion: Optional[str] = None
    fecha_subida: datetime
    fecha_validacion: Optional[datetime] = None
    validado_por: Optional[int] = None

    class Config:
        from_attributes = True


class ComprobanteCreateRequest(BaseModel):
    """Schema para crear comprobante."""
    numero_transferencia: str
    fecha_transferencia: datetime
    monto_transferido: int  # En centavos
    comentarios_cliente: Optional[str] = None


class ComprobanteValidacionRequest(BaseModel):
    """Schema para validar comprobante."""
    aprobado: bool
    comentarios: Optional[str] = None
    motivo_rechazo: Optional[str] = None


class PedidoEstadisticasResponse(BaseModel):
    """Schema para estadísticas de pedidos."""
    total_pedidos: int
    pedidos_por_estado: Dict[str, int]
    pedidos_por_metodo_pago: Dict[str, int]
    total_ventas: int  # En centavos
    promedio_por_pedido: int  # En centavos