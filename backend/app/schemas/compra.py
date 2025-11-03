from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator
from enum import Enum

from app.domain.entities.compra import EstadoCompraEnum, TipoCompraEnum


# ========================
# Schemas base
# ========================

class CompraBase(BaseModel):
    """Schema base para Compra con validaciones comunes"""
    proveedor_id: int = Field(
        ...,
        gt=0,
        description="ID del proveedor",
        example=1
    )
    comprador_id: int = Field(
        ...,
        gt=0,
        description="ID del comprador (usuario)",
        example=1
    )
    sucursal_id: int = Field(
        ...,
        gt=0,
        description="ID de la sucursal",
        example=1
    )
    caja_id: int = Field(
        ...,
        gt=0,
        description="ID de la caja",
        example=1
    )
    tipo_compra: TipoCompraEnum = Field(
        TipoCompraEnum.CONTADO,
        description="Tipo de compra"
    )
    porcentaje_impuesto: Optional[Decimal] = Field(
        Decimal('12.00'),
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Porcentaje de impuesto (0-100)",
        example=12.00
    )
    observaciones: Optional[str] = Field(
        None,
        max_length=1000,
        description="Observaciones adicionales de la compra"
    )
    numero_factura_proveedor: Optional[str] = Field(
        None,
        max_length=100,
        description="Número de factura del proveedor"
    )
    fecha_vencimiento: Optional[datetime] = Field(
        None,
        description="Fecha de vencimiento para compras a crédito"
    )

    @validator('porcentaje_impuesto')
    def validate_porcentaje_impuesto(cls, v):
        """Valida que el porcentaje de impuesto esté en el rango correcto"""
        if v is not None:
            if v < Decimal('0.00') or v > Decimal('100.00'):
                raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")
        return v


class DetalleCompraBase(BaseModel):
    """Schema base para DetalleCompra con validaciones comunes"""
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
        description="Descripción del producto al momento de compra",
        example="Laptop Dell Inspiron 15"
    )
    cantidad: Decimal = Field(
        ...,
        gt=Decimal('0.000'),
        description="Cantidad comprada",
        example=10.000
    )
    costo_unitario: Optional[Decimal] = Field(
        None,
        gt=Decimal('0.00'),
        description="Costo unitario del producto",
        example=1500.00
    )
    porcentaje_descuento: Optional[Decimal] = Field(
        Decimal('0.00'),
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Porcentaje de descuento del item (0-100)",
        example=5.00
    )
    porcentaje_impuesto: Optional[Decimal] = Field(
        None,
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Porcentaje de impuesto específico del item",
        example=12.00
    )

    @validator('cantidad')
    def validate_cantidad(cls, v):
        """Valida que la cantidad sea positiva"""
        if v <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return v

    @validator('costo_unitario')
    def validate_costo_unitario(cls, v):
        """Valida que el costo unitario sea positivo"""
        if v is not None and v <= 0:
            raise ValueError("El costo unitario debe ser mayor a 0")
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

class CompraCreate(CompraBase):
    """Schema para crear una nueva compra"""
    pass


class CompraUpdate(BaseModel):
    """Schema para actualizar una compra (solo campos modificables en estado CREADO)"""
    proveedor_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID del proveedor"
    )
    tipo_compra: Optional[TipoCompraEnum] = Field(
        None,
        description="Tipo de compra"
    )
    observaciones: Optional[str] = Field(
        None,
        max_length=1000,
        description="Observaciones adicionales"
    )
    porcentaje_impuesto: Optional[Decimal] = Field(
        None,
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Porcentaje de impuesto"
    )
    numero_factura_proveedor: Optional[str] = Field(
        None,
        max_length=100,
        description="Número de factura del proveedor"
    )
    fecha_vencimiento: Optional[datetime] = Field(
        None,
        description="Fecha de vencimiento"
    )
    detalles: Optional[List['DetalleCompraCreate']] = Field(
        None,
        description="Lista de detalles de compra (reemplaza los existentes)"
    )


class DetalleCompraCreate(DetalleCompraBase):
    """Schema para crear un nuevo detalle de compra"""
    pass


class DetalleCompraUpdate(BaseModel):
    """Schema para actualizar un detalle de compra"""
    cantidad: Optional[Decimal] = Field(
        None,
        gt=Decimal('0.000'),
        description="Nueva cantidad"
    )
    costo_unitario: Optional[Decimal] = Field(
        None,
        gt=Decimal('0.00'),
        description="Nuevo costo unitario"
    )
    porcentaje_descuento: Optional[Decimal] = Field(
        None,
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Nuevo porcentaje de descuento"
    )
    porcentaje_impuesto: Optional[Decimal] = Field(
        None,
        ge=Decimal('0.00'),
        le=Decimal('100.00'),
        description="Nuevo porcentaje de impuesto"
    )

    @validator('cantidad', 'costo_unitario')
    def validate_positive_values(cls, v):
        """Valida que los valores sean positivos"""
        if v is not None and v <= 0:
            raise ValueError("Los valores deben ser mayores a 0")
        return v


# ========================
# Schemas de respuesta
# ========================

class DetalleCompraResponse(BaseModel):
    """Schema de respuesta para detalle de compra"""
    id: int = Field(description="ID del detalle")
    compra_id: int = Field(description="ID de la compra")
    producto_id: int = Field(description="ID del producto")
    descripcion_producto: str = Field(description="Descripción del producto")
    cantidad: Decimal = Field(description="Cantidad comprada")
    costo_unitario: Decimal = Field(description="Costo unitario")
    porcentaje_descuento: Decimal = Field(description="Porcentaje de descuento")
    valor_descuento: Decimal = Field(description="Valor del descuento calculado")
    porcentaje_impuesto: Decimal = Field(description="Porcentaje de impuesto")
    valor_impuesto: Decimal = Field(description="Valor del impuesto calculado")
    subtotal_antes_impuesto: Decimal = Field(description="Subtotal antes de impuesto")
    subtotal_item: Decimal = Field(description="Subtotal final del item")

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class CompraResponse(BaseModel):
    """Schema de respuesta para compra"""
    id: int = Field(description="ID de la compra")
    numero_compra: str = Field(description="Número único de compra")
    proveedor_id: int = Field(description="ID del proveedor")
    proveedor_nombre: Optional[str] = Field(description="Nombre del proveedor")
    comprador_id: int = Field(description="ID del comprador")
    comprador_nombre: Optional[str] = Field(description="Nombre del comprador")
    sucursal_id: int = Field(description="ID de la sucursal")
    sucursal_nombre: Optional[str] = Field(description="Nombre de la sucursal")
    caja_id: int = Field(description="ID de la caja")
    caja_nombre: Optional[str] = Field(description="Nombre de la caja")
    fecha_compra: datetime = Field(description="Fecha y hora de la compra")
    estado: EstadoCompraEnum = Field(description="Estado actual de la compra")
    tipo_compra: TipoCompraEnum = Field(description="Tipo de compra")
    porcentaje_impuesto: Decimal = Field(description="Porcentaje de impuesto aplicado")
    subtotal: Decimal = Field(description="Subtotal antes de impuesto")
    total_descuento: Decimal = Field(description="Total de descuentos")
    total_impuesto: Decimal = Field(description="Total de impuestos")
    total: Decimal = Field(description="Total final de la compra")
    observaciones: Optional[str] = Field(description="Observaciones de la compra")
    numero_factura_proveedor: Optional[str] = Field(description="Número de factura del proveedor")
    fecha_vencimiento: Optional[datetime] = Field(description="Fecha de vencimiento")

    # Campos de procesamiento
    procesado_inventario: bool = Field(description="Si ya se procesó el inventario")
    procesado_caja: bool = Field(description="Si ya se procesó la caja")

    # Auditoría
    created_at: Optional[datetime] = Field(description="Fecha de creación")
    updated_at: Optional[datetime] = Field(description="Fecha de última actualización")
    created_by: Optional[int] = Field(description="ID del usuario que creó")
    updated_by: Optional[int] = Field(description="ID del usuario que actualizó")

    # Propiedades de negocio
    puede_modificar: bool = Field(description="Si la compra se puede modificar")
    puede_validar: bool = Field(description="Si la compra se puede validar")
    puede_autorizar: bool = Field(description="Si la compra se puede autorizar")
    puede_anular: bool = Field(description="Si la compra se puede anular")

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class CompraWithDetalles(BaseModel):
    """Schema de respuesta para compra con sus detalles"""
    compra: CompraResponse = Field(description="Información de la compra")
    detalles: List[DetalleCompraResponse] = Field(description="Detalles de la compra")


class CompraListItem(BaseModel):
    """Schema para item de lista de compras (vista resumida)"""
    id: int = Field(description="ID de la compra")
    numero_compra: str = Field(description="Número de compra")
    proveedor_id: int = Field(description="ID del proveedor")
    proveedor_nombre: Optional[str] = Field(description="Nombre del proveedor")
    comprador_id: int = Field(description="ID del comprador")
    sucursal_id: int = Field(description="ID de la sucursal")
    fecha_compra: datetime = Field(description="Fecha de la compra")
    estado: EstadoCompraEnum = Field(description="Estado de la compra")
    tipo_compra: TipoCompraEnum = Field(description="Tipo de compra")
    total: Decimal = Field(description="Total de la compra")
    procesado_inventario: bool = Field(description="Si se procesó inventario")
    procesado_caja: bool = Field(description="Si se procesó caja")
    created_at: Optional[datetime] = Field(description="Fecha de creación")

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


# ========================
# Schemas de parámetros de consulta
# ========================

class CompraListParams(BaseModel):
    """Parámetros para consulta paginada de compras"""
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Elementos por página")
    search: Optional[str] = Field(None, description="Término de búsqueda")
    estado: Optional[EstadoCompraEnum] = Field(None, description="Filtrar por estado")
    tipo_compra: Optional[TipoCompraEnum] = Field(None, description="Filtrar por tipo")
    proveedor_id: Optional[int] = Field(None, gt=0, description="Filtrar por proveedor")
    comprador_id: Optional[int] = Field(None, gt=0, description="Filtrar por comprador")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    caja_id: Optional[int] = Field(None, gt=0, description="Filtrar por caja")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    total_min: Optional[Decimal] = Field(None, ge=0, description="Total mínimo")
    total_max: Optional[Decimal] = Field(None, gt=0, description="Total máximo")
    procesado_inventario: Optional[bool] = Field(None, description="Filtrar por procesamiento de inventario")
    procesado_caja: Optional[bool] = Field(None, description="Filtrar por procesamiento de caja")
    sort_by: str = Field("fecha_compra", description="Campo de ordenamiento")
    order: str = Field("desc", pattern="^(asc|desc)$", description="Dirección del ordenamiento")
    include_deleted: bool = Field(False, description="Incluir compras eliminadas")

    @validator('fecha_hasta')
    def validate_fecha_range(cls, v, values):
        """Valida que fecha_hasta sea mayor o igual a fecha_desde"""
        if v is not None and 'fecha_desde' in values and values['fecha_desde'] is not None:
            if v < values['fecha_desde']:
                raise ValueError("fecha_hasta debe ser mayor o igual a fecha_desde")
        return v

    @validator('total_max')
    def validate_total_range(cls, v, values):
        """Valida que total_max sea mayor a total_min"""
        if v is not None and 'total_min' in values and values['total_min'] is not None:
            if v <= values['total_min']:
                raise ValueError("total_max debe ser mayor a total_min")
        return v


# ========================
# Schemas de operaciones
# ========================

class CompraCambioEstado(BaseModel):
    """Schema para cambio de estado de compra"""
    observaciones: Optional[str] = Field(
        None,
        max_length=500,
        description="Observaciones del cambio de estado"
    )


class CompraCambioEstadoGeneral(BaseModel):
    """Schema para cambio de estado general de compra"""
    estado: EstadoCompraEnum = Field(description="Nuevo estado de la compra")
    observaciones: Optional[str] = Field(
        None,
        max_length=500,
        description="Observaciones del cambio de estado"
    )


class CompraValidacion(BaseModel):
    """Schema para validación de compra"""
    validar_capacidad: bool = Field(
        False,
        description="Si se debe validar capacidad de almacenamiento"
    )
    procesar_inventario: bool = Field(
        True,
        description="Si se debe procesar el inventario automáticamente"
    )
    observaciones: Optional[str] = Field(
        None,
        max_length=500,
        description="Observaciones de la validación"
    )


class CompraAutorizacion(BaseModel):
    """Schema para autorización de compra"""
    procesar_caja: bool = Field(
        True,
        description="Si se debe procesar la caja automáticamente"
    )
    observaciones: Optional[str] = Field(
        None,
        max_length=500,
        description="Observaciones de la autorización"
    )


# ========================
# Schemas de respuesta paginada
# ========================

class CompraPaginatedResponse(BaseModel):
    """Schema de respuesta paginada para compras"""
    items: List[CompraListItem] = Field(description="Lista de compras")
    total: int = Field(description="Total de registros")
    page: int = Field(description="Página actual")
    limit: int = Field(description="Elementos por página")
    pages: int = Field(description="Total de páginas")
    has_next: bool = Field(description="Si hay página siguiente")
    has_prev: bool = Field(description="Si hay página anterior")

    class Config:
        from_attributes = True


# ========================
# Schemas de validación y errores
# ========================

class CompraValidationError(BaseModel):
    """Schema para errores de validación de compra"""
    field: str = Field(description="Campo con error")
    message: str = Field(description="Mensaje de error")
    code: str = Field(description="Código de error")


class CompraOperationResult(BaseModel):
    """Schema para resultado de operaciones de compra"""
    success: bool = Field(description="Si la operación fue exitosa")
    message: str = Field(description="Mensaje descriptivo")
    compra_id: Optional[int] = Field(description="ID de la compra afectada")
    errors: Optional[List[CompraValidationError]] = Field(
        None,
        description="Lista de errores si los hay"
    )


# ========================
# Schemas de estadísticas y reportes
# ========================

class CompraEstadisticas(BaseModel):
    """Schema para estadísticas de compras"""
    total_compras: int = Field(description="Total de compras en el período")
    monto_total: Decimal = Field(description="Monto total comprado")
    promedio_compra: Decimal = Field(description="Promedio por compra")
    fecha_desde: date = Field(description="Fecha inicio del período")
    fecha_hasta: date = Field(description="Fecha fin del período")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class CompraReportePorEstado(BaseModel):
    """Schema para reporte de compras por estado"""
    estado: EstadoCompraEnum = Field(description="Estado de la compra")
    cantidad: int = Field(description="Cantidad de compras en este estado")
    monto_total: Decimal = Field(description="Monto total en este estado")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class CompraReportePorTipo(BaseModel):
    """Schema para reporte de compras por tipo"""
    tipo_compra: TipoCompraEnum = Field(description="Tipo de compra")
    cantidad: int = Field(description="Cantidad de compras de este tipo")
    monto_total: Decimal = Field(description="Monto total de este tipo")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ProductoMasComprado(BaseModel):
    """Schema para productos más comprados"""
    producto_id: int = Field(description="ID del producto")
    descripcion_producto: str = Field(description="Descripción del producto")
    cantidad_comprada: Decimal = Field(description="Cantidad total comprada")
    monto_total: Decimal = Field(description="Monto total comprado del producto")
    numero_compras: int = Field(description="Número de compras que incluyen el producto")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ProveedorTopCompras(BaseModel):
    """Schema para proveedores con más compras"""
    proveedor_id: int = Field(description="ID del proveedor")
    nombre_proveedor: str = Field(description="Nombre del proveedor")
    total_compras: int = Field(description="Total de compras realizadas")
    monto_total: Decimal = Field(description="Monto total comprado")
    promedio_compra: Decimal = Field(description="Promedio por compra")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class CompraResumen(BaseModel):
    """Schema para resumen de compra"""
    compra_id: int = Field(description="ID de la compra")
    numero_compra: str = Field(description="Número de compra")
    proveedor_nombre: str = Field(description="Nombre del proveedor")
    comprador_nombre: str = Field(description="Nombre del comprador")
    fecha_compra: datetime = Field(description="Fecha de la compra")
    estado: EstadoCompraEnum = Field(description="Estado actual")
    total_items: int = Field(description="Total de items en la compra")
    subtotal: Decimal = Field(description="Subtotal de la compra")
    total_descuento: Decimal = Field(description="Total de descuentos")
    total_impuesto: Decimal = Field(description="Total de impuestos")
    total: Decimal = Field(description="Total final")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }
