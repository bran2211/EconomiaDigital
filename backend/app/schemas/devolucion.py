from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator
from enum import Enum

from app.domain.entities.devolucion import (
    EstadoDevolucionEnum,
    MotivoDevolucionEnum,
    MetodoReembolsoEnum,
    EstadoProductoDevueltoEnum
)


# ========================
# Schemas base
# ========================

class DevolucionBase(BaseModel):
    """Schema base para Devolucion con validaciones comunes"""
    venta_id: int = Field(
        ...,
        gt=0,
        description="ID de la venta original",
        example=1
    )
    cliente_id: int = Field(
        ...,
        gt=0,
        description="ID del cliente",
        example=1
    )
    usuario_registra_id: int = Field(
        ...,
        gt=0,
        description="ID del usuario que registra la devolución",
        example=1
    )
    sucursal_id: int = Field(
        ...,
        gt=0,
        description="ID de la sucursal",
        example=1
    )
    motivo_devolucion: MotivoDevolucionEnum = Field(
        ...,
        description="Motivo de la devolución"
    )
    metodo_reembolso: MetodoReembolsoEnum = Field(
        ...,
        description="Método de reembolso"
    )
    descripcion_motivo: Optional[str] = Field(
        None,
        max_length=2000,
        description="Descripción detallada del motivo de devolución"
    )
    observaciones: Optional[str] = Field(
        None,
        max_length=1000,
        description="Observaciones adicionales"
    )


class DetalleDevolucionBase(BaseModel):
    """Schema base para DetalleDevolucion con validaciones comunes"""
    venta_detalle_id: int = Field(
        ...,
        gt=0,
        description="ID del detalle de venta original",
        example=1
    )
    producto_id: int = Field(
        ...,
        gt=0,
        description="ID del producto",
        example=1
    )
    descripcion_producto: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Descripción del producto devuelto",
        example="Laptop Dell Inspiron 15"
    )
    cantidad: Decimal = Field(
        ...,
        gt=Decimal('0.000'),
        description="Cantidad devuelta",
        example=1.000
    )
    precio_unitario: Decimal = Field(
        ...,
        ge=Decimal('0.00'),
        description="Precio unitario del producto (precio de venta original)",
        example=2500.00
    )
    porcentaje_descuento: Optional[Decimal] = Field(
        Decimal('0.00'),
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Porcentaje de descuento del item (0-100)",
        example=5.00
    )
    porcentaje_impuesto: Optional[Decimal] = Field(
        Decimal('12.00'),
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Porcentaje de impuesto del item",
        example=12.00
    )
    estado_producto: EstadoProductoDevueltoEnum = Field(
        EstadoProductoDevueltoEnum.BUENO,
        description="Estado físico del producto devuelto"
    )
    monto_reembolso_ajustado: Optional[Decimal] = Field(
        None,
        ge=Decimal('0.00'),
        description="Monto de reembolso ajustado manualmente (opcional). Si no se especifica, se calcula automáticamente",
        example=2000.00
    )

    @validator('cantidad')
    def validate_cantidad(cls, v):
        """Valida que la cantidad sea positiva"""
        if v <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return v

    @validator('precio_unitario')
    def validate_precio_unitario(cls, v):
        """Valida que el precio unitario no sea negativo"""
        if v < 0:
            raise ValueError("El precio unitario no puede ser negativo")
        return v

    @validator('porcentaje_descuento', 'porcentaje_impuesto')
    def validate_porcentajes(cls, v):
        """Valida que los porcentajes estén en el rango correcto"""
        if v is not None:
            if v < Decimal('0.00') or v > Decimal('100.00'):
                raise ValueError("Los porcentajes deben estar entre 0 y 100")
        return v


# ========================
# Schemas de entrada (Create/Update)
# ========================

class DevolucionCreate(DevolucionBase):
    """Schema para crear una nueva devolución"""
    detalles: List[DetalleDevolucionBase] = Field(
        ...,
        min_items=1,
        description="Detalles de productos a devolver"
    )

    @validator('detalles')
    def validate_detalles(cls, v):
        """Valida que haya al menos un detalle"""
        if not v or len(v) == 0:
            raise ValueError("Debe incluir al menos un producto para devolver")
        return v


class DevolucionUpdate(BaseModel):
    """Schema para actualizar una devolución (solo campos modificables en estado CREADO)"""
    motivo_devolucion: Optional[MotivoDevolucionEnum] = None
    metodo_reembolso: Optional[MetodoReembolsoEnum] = None
    descripcion_motivo: Optional[str] = Field(None, max_length=2000)
    observaciones: Optional[str] = Field(None, max_length=1000)


class DetalleDevolucionCreate(DetalleDevolucionBase):
    """Schema para crear un nuevo detalle de devolución"""
    pass


class DetalleDevolucionUpdate(BaseModel):
    """Schema para actualizar un detalle de devolución"""
    cantidad: Optional[Decimal] = Field(None, gt=Decimal('0.000'))
    estado_producto: Optional[EstadoProductoDevueltoEnum] = None

    @validator('cantidad')
    def validate_cantidad(cls, v):
        """Valida que la cantidad sea positiva"""
        if v is not None and v <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return v


# ========================
# Schemas de salida (Response)
# ========================

class DetalleDevolucionResponse(DetalleDevolucionBase):
    """Schema de respuesta para DetalleDevolucion"""
    id: int = Field(..., description="ID del detalle de devolución")
    devolucion_id: int = Field(..., description="ID de la devolución")
    valor_descuento: Decimal = Field(..., description="Valor del descuento")
    subtotal_antes_impuesto: Decimal = Field(..., description="Subtotal antes de impuesto")
    valor_impuesto: Decimal = Field(..., description="Valor del impuesto")
    subtotal_item: Decimal = Field(..., description="Subtotal del item")

    # Campos adicionales
    producto_nombre: Optional[str] = Field(None, description="Nombre del producto")

    class Config:
        from_attributes = True


class DevolucionResponse(DevolucionBase):
    """Schema de respuesta para Devolucion"""
    id: int = Field(..., description="ID de la devolución")
    numero_devolucion: str = Field(..., description="Número único de la devolución")
    estado: EstadoDevolucionEnum = Field(..., description="Estado de la devolución")
    fecha_devolucion: datetime = Field(..., description="Fecha de la devolución")

    # Totales
    subtotal: Decimal = Field(..., description="Subtotal")
    total_descuento: Decimal = Field(..., description="Total descuentos")
    total_impuesto: Decimal = Field(..., description="Total impuestos")
    total: Decimal = Field(..., description="Total de la devolución")

    # Procesamiento
    procesado_inventario: bool = Field(..., description="Si ya se procesó inventario")
    procesado_reembolso: bool = Field(..., description="Si ya se procesó reembolso")

    # Evidencias
    evidencias_urls: Optional[List[str]] = Field(default_factory=list, description="URLs de evidencias")

    # Nombres de entidades relacionadas (poblados por joins)
    venta_numero: Optional[str] = Field(None, description="Número de la venta original")
    cliente_nombre: Optional[str] = Field(None, description="Nombre del cliente")
    usuario_registra_nombre: Optional[str] = Field(None, description="Nombre del usuario que registra")
    sucursal_nombre: Optional[str] = Field(None, description="Nombre de la sucursal")
    fecha_validacion: Optional[datetime] = Field(None, description="Fecha de validación")
    fecha_autorizacion: Optional[datetime] = Field(None, description="Fecha de autorización")
    fecha_aprobacion: Optional[datetime] = Field(None, description="Fecha de aprobación")
    usuario_valida_nombre: Optional[str] = Field(None, description="Nombre del usuario que valida")
    usuario_autoriza_nombre: Optional[str] = Field(None, description="Nombre del usuario que autoriza")
    usuario_aprueba_nombre: Optional[str] = Field(None, description="Nombre del usuario que aprueba")

    # Auditoría
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: Optional[datetime] = Field(None, description="Fecha de actualización")
    created_by: Optional[int] = Field(None, description="Usuario que creó")
    updated_by: Optional[int] = Field(None, description="Usuario que actualizó")
    deleted_at: Optional[datetime] = Field(None, description="Fecha de eliminación")
    deleted_by: Optional[int] = Field(None, description="Usuario que eliminó")

    class Config:
        from_attributes = True


class DevolucionWithDetallesResponse(DevolucionResponse):
    """Schema de respuesta para Devolucion con sus detalles"""
    detalles: List[DetalleDevolucionResponse] = Field(
        default_factory=list,
        description="Detalles de la devolución"
    )


# ========================
# Schemas para cambios de estado
# ========================

class DevolucionEstadoChange(BaseModel):
    """Schema para cambiar el estado de una devolución"""
    observaciones: Optional[str] = Field(
        None,
        max_length=1000,
        description="Observaciones sobre el cambio de estado"
    )


class DevolucionValidar(DevolucionEstadoChange):
    """Schema para validar una devolución"""
    pass


class DevolucionAutorizar(DevolucionEstadoChange):
    """Schema para autorizar una devolución"""
    pass


class DevolucionAprobar(DevolucionEstadoChange):
    """Schema para aprobar una devolución"""
    pass


class DevolucionRechazar(BaseModel):
    """Schema para rechazar una devolución"""
    motivo: str = Field(
        ...,
        min_length=10,
        max_length=500,
        description="Motivo del rechazo"
    )


# ========================
# Schemas para evidencias
# ========================

class EvidenciaCreate(BaseModel):
    """Schema para agregar una evidencia"""
    url: str = Field(
        ...,
        min_length=10,
        max_length=500,
        description="URL de la evidencia en MinIO"
    )


class EvidenciaDelete(BaseModel):
    """Schema para eliminar una evidencia"""
    url: str = Field(
        ...,
        description="URL de la evidencia a eliminar"
    )


# ========================
# Schemas para filtros
# ========================

class DevolucionFilter(BaseModel):
    """Schema para filtros de búsqueda de devoluciones"""
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Elementos por página")
    search: Optional[str] = Field(None, description="Búsqueda en numero_devolucion, observaciones")
    estado: Optional[EstadoDevolucionEnum] = None
    motivo: Optional[MotivoDevolucionEnum] = None
    metodo_reembolso: Optional[MetodoReembolsoEnum] = None
    cliente_id: Optional[int] = Field(None, gt=0)
    usuario_registra_id: Optional[int] = Field(None, gt=0)
    sucursal_id: Optional[int] = Field(None, gt=0)
    venta_id: Optional[int] = Field(None, gt=0)
    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None
    total_min: Optional[Decimal] = Field(None, ge=Decimal('0.00'))
    total_max: Optional[Decimal] = Field(None, ge=Decimal('0.00'))
    procesado_inventario: Optional[bool] = None
    procesado_reembolso: Optional[bool] = None
    sort_by: str = Field("fecha_devolucion", description="Campo de ordenamiento")
    order: str = Field("desc", pattern="^(asc|desc)$", description="Orden: asc o desc")
    include_deleted: bool = Field(False, description="Incluir eliminados")


# ========================
# Schemas de respuesta paginada
# ========================

class DevolucionPaginatedResponse(BaseModel):
    """Schema de respuesta paginada para devoluciones"""
    items: List[DevolucionResponse] = Field(..., description="Devoluciones")
    total: int = Field(..., description="Total de registros")
    page: int = Field(..., description="Página actual")
    limit: int = Field(..., description="Límite por página")
    pages: int = Field(..., description="Total de páginas")
    has_next: bool = Field(..., description="Si hay página siguiente")
    has_prev: bool = Field(..., description="Si hay página anterior")


class DevolucionWithDetallesPaginatedResponse(BaseModel):
    """Schema de respuesta paginada para devoluciones con detalles"""
    items: List[DevolucionWithDetallesResponse] = Field(..., description="Devoluciones con detalles")
    total: int = Field(..., description="Total de registros")
    page: int = Field(..., description="Página actual")
    limit: int = Field(..., description="Límite por página")
    pages: int = Field(..., description="Total de páginas")
    has_next: bool = Field(..., description="Si hay página siguiente")
    has_prev: bool = Field(..., description="Si hay página anterior")


# ========================
# Schemas de estadísticas
# ========================

class DevolucionEstadisticas(BaseModel):
    """Schema para estadísticas de devoluciones"""
    total_devoluciones: int = Field(..., description="Total de devoluciones")
    monto_total: Decimal = Field(..., description="Monto total devuelto")
    promedio_devolucion: Decimal = Field(..., description="Promedio por devolución")
    devoluciones_por_estado: Dict[str, int] = Field(..., description="Devoluciones agrupadas por estado")
    devoluciones_por_motivo: Dict[str, int] = Field(..., description="Devoluciones agrupadas por motivo")
    devoluciones_por_metodo_reembolso: Dict[str, int] = Field(..., description="Devoluciones por método de reembolso")


class ProductoMasDevuelto(BaseModel):
    """Schema para productos más devueltos"""
    producto_id: int = Field(..., description="ID del producto")
    nombre_producto: str = Field(..., description="Nombre del producto")
    cantidad_devuelta: Decimal = Field(..., description="Cantidad total devuelta")
    monto_total: Decimal = Field(..., description="Monto total devuelto")
    numero_devoluciones: int = Field(..., description="Número de devoluciones")
