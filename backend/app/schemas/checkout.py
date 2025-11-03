from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, validator

class MetodoPagoEnum(str, Enum):
    CONTRAENTREGA = "contraentrega"
    TRANSFERENCIA = "transferencia"

class EstadoPedidoEnum(str, Enum):
    PENDIENTE = "PENDIENTE"  # Para transferencias sin comprobante
    PENDIENTE_VALIDACION = "PENDIENTE_VALIDACION"  # Transferencia con comprobante subido
    CONFIRMADO = "CONFIRMADO"  # Contraentrega o transferencia validada
    EN_PREPARACION = "EN_PREPARACION"
    EN_CAMINO = "EN_CAMINO"
    ENTREGADO = "ENTREGADO"
    CANCELADO = "CANCELADO"

# ========================
# SCHEMAS DE ENTRADA
# ========================

class CheckoutCreate(BaseModel):
    """Schema para crear un checkout/pedido"""

    # Datos del cliente/entrega
    nombre: str = Field(..., min_length=2, max_length=100)
    telefono: str = Field(..., min_length=8, max_length=15)
    direccion: str = Field(..., min_length=10, max_length=500)
    comentarios: Optional[str] = Field(None, max_length=1000)

    # Método de pago
    metodo_pago: MetodoPagoEnum

    @validator('telefono')
    def validar_telefono(cls, v):
        # Permitir solo números, espacios, guiones, paréntesis y el símbolo +
        import re
        if not re.match(r'^[\d\s\-\(\)\+]+$', v):
            raise ValueError('El teléfono solo puede contener números, espacios, guiones, paréntesis y el símbolo +')
        return v.strip()

    @validator('nombre', 'direccion')
    def validar_texto_requerido(cls, v):
        if not v or not v.strip():
            raise ValueError('Este campo es requerido')
        return v.strip()

class ComprobanteTransferencia(BaseModel):
    """Schema para datos del comprobante de transferencia"""

    numero_transferencia: str = Field(..., min_length=1, max_length=100)
    fecha_transferencia: str = Field(...)  # En formato "YYYY-MM-DD"
    monto_transferido: float = Field(..., gt=0)
    comentarios: Optional[str] = Field(None, max_length=500)

    @validator('fecha_transferencia')
    def validar_fecha(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d')
            return v
        except ValueError:
            raise ValueError('La fecha debe tener formato YYYY-MM-DD')

# ========================
# SCHEMAS DE RESPUESTA
# ========================

class CheckoutValidationResponse(BaseModel):
    """Respuesta de validación de checkout"""

    valid: bool
    errors: List[str] = []
    subtotal: int  # En centavos
    shipping_cost: int  # En centavos
    total: int  # En centavos
    free_shipping_eligible: Optional[bool] = False

    class Config:
        json_encoders = {
            # Los enteros se mantienen como están (centavos)
        }

class ProductoPedido(BaseModel):
    """Schema para productos en un pedido"""

    id: int
    nombre: str
    cantidad: int
    precio_unitario: int  # En centavos
    total: int  # En centavos

class PedidoResponse(BaseModel):
    """Respuesta completa de un pedido"""

    id: int
    numero_pedido: str
    cliente_id: int
    metodo_pago: MetodoPagoEnum
    estado: str

    # Montos en centavos
    subtotal: int
    costo_envio: int
    total: int

    # Datos de entrega
    datos_entrega: Dict[str, Any]

    # Productos
    productos: List[ProductoPedido]

    # Datos de comprobante (si existe)
    comprobante: Optional[Dict[str, Any]] = None

    # Fechas
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None

    # Mensaje para el usuario
    mensaje: Optional[str] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class CheckoutResponse(BaseModel):
    """Respuesta genérica de operaciones de checkout"""

    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None

# ========================
# SCHEMAS PARA ADMINISTRACIÓN
# ========================

class PedidoUpdate(BaseModel):
    """Schema para actualizar estado de pedido (admin)"""

    estado: EstadoPedidoEnum
    comentarios_admin: Optional[str] = Field(None, max_length=1000)

class ComprobanteValidation(BaseModel):
    """Schema para validar comprobante (admin)"""

    aprobado: bool
    comentarios_validacion: Optional[str] = Field(None, max_length=500)

    # Si se rechaza, se puede especificar el motivo
    motivo_rechazo: Optional[str] = Field(None, max_length=500)

# ========================
# SCHEMAS DE LISTADO
# ========================

class PedidoSummary(BaseModel):
    """Resumen de pedido para listados"""

    id: int
    numero_pedido: str
    cliente_nombre: str
    metodo_pago: MetodoPagoEnum
    estado: str
    total: int  # En centavos
    fecha_creacion: datetime

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class PedidoPaginatedResponse(BaseModel):
    """Respuesta paginada de pedidos"""

    pedidos: List[PedidoSummary]
    total: int
    page: int
    limit: int
    total_pages: int

# ========================
# SCHEMAS DE ESTADÍSTICAS
# ========================

class PedidoEstadisticas(BaseModel):
    """Estadísticas de pedidos por período"""

    total_pedidos: int
    pedidos_por_estado: Dict[str, int]
    pedidos_por_metodo_pago: Dict[str, int]
    total_ventas: int  # En centavos
    promedio_por_pedido: int  # En centavos

    fecha_desde: str
    fecha_hasta: str