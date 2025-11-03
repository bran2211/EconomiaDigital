from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator
from enum import Enum

from app.domain.entities.venta import EstadoVentaEnum, TipoVentaEnum, OrigenVentaEnum


# ========================
# Schemas base
# ========================

class VentaBase(BaseModel):
    """Schema base para Venta con validaciones comunes"""
    cliente_id: int = Field(
        ...,
        gt=0,
        description="ID del cliente",
        example=1
    )
    vendedor_id: int = Field(
        ...,
        gt=0,
        description="ID del vendedor (usuario)",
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
    tipo_venta: TipoVentaEnum = Field(
        TipoVentaEnum.CONTADO,
        description="Tipo de venta"
    )
    origen_venta: Optional[OrigenVentaEnum] = Field(
        OrigenVentaEnum.PRESENCIAL,
        description="Origen de la venta: ONLINE, PRESENCIAL, TELEFONO"
    )
    pedido_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID del pedido origen (solo para ventas online)"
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
        description="Observaciones adicionales de la venta"
    )

    @validator('porcentaje_impuesto')
    def validate_porcentaje_impuesto(cls, v):
        """Valida que el porcentaje de impuesto esté en el rango correcto"""
        if v is not None:
            if v < Decimal('0.00') or v > Decimal('100.00'):
                raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")
        return v


class DetalleVentaBase(BaseModel):
    """Schema base para DetalleVenta con validaciones comunes"""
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
        description="Descripción del producto al momento de venta",
        example="Laptop Dell Inspiron 15"
    )
    cantidad: Decimal = Field(
        ...,
        gt=Decimal('0.000'),
        description="Cantidad vendida",
        example=2.000
    )
    precio_unitario: Optional[Decimal] = Field(
        None,
        gt=Decimal('0.00'),
        description="Precio unitario del producto",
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

    @validator('precio_unitario')
    def validate_precio_unitario(cls, v):
        """Valida que el precio unitario sea positivo"""
        if v is not None and v <= 0:
            raise ValueError("El precio unitario debe ser mayor a 0")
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

class VentaCreate(VentaBase):
    """Schema para crear una nueva venta"""
    pass


class VentaUpdate(BaseModel):
    """Schema para actualizar una venta (solo campos modificables en estado CREADO)"""
    cliente_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID del cliente"
    )
    tipo_venta: Optional[TipoVentaEnum] = Field(
        None,
        description="Tipo de venta"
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
    detalles: Optional[List['DetalleVentaCreate']] = Field(
        None,
        description="Lista de detalles de venta (reemplaza los existentes)"
    )


class DetalleVentaCreate(DetalleVentaBase):
    """Schema para crear un nuevo detalle de venta"""
    pass


class DetalleVentaUpdate(BaseModel):
    """Schema para actualizar un detalle de venta"""
    cantidad: Optional[Decimal] = Field(
        None,
        gt=Decimal('0.000'),
        description="Nueva cantidad"
    )
    precio_unitario: Optional[Decimal] = Field(
        None,
        gt=Decimal('0.00'),
        description="Nuevo precio unitario"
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

    @validator('cantidad', 'precio_unitario')
    def validate_positive_values(cls, v):
        """Valida que los valores sean positivos"""
        if v is not None and v <= 0:
            raise ValueError("Los valores deben ser mayores a 0")
        return v


# ========================
# Schemas de respuesta
# ========================

class DetalleVentaResponse(BaseModel):
    """Schema de respuesta para detalle de venta"""
    id: int = Field(description="ID del detalle")
    venta_id: int = Field(description="ID de la venta")
    producto_id: int = Field(description="ID del producto")
    descripcion_producto: str = Field(description="Descripción del producto")
    cantidad: Decimal = Field(description="Cantidad vendida")
    precio_unitario: Decimal = Field(description="Precio unitario")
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


class VentaResponse(BaseModel):
    """Schema de respuesta para venta"""
    id: int = Field(description="ID de la venta")
    numero_venta: str = Field(description="Número único de venta")
    cliente_id: int = Field(description="ID del cliente")
    cliente_nombre: Optional[str] = Field(description="Nombre del cliente")
    vendedor_id: int = Field(description="ID del vendedor")
    vendedor_nombre: Optional[str] = Field(description="Nombre del vendedor")
    sucursal_id: int = Field(description="ID de la sucursal")
    sucursal_nombre: Optional[str] = Field(description="Nombre de la sucursal")
    caja_id: int = Field(description="ID de la caja")
    caja_nombre: Optional[str] = Field(description="Nombre de la caja")
    fecha_venta: datetime = Field(description="Fecha y hora de la venta")
    estado: EstadoVentaEnum = Field(description="Estado actual de la venta")
    tipo_venta: TipoVentaEnum = Field(description="Tipo de venta")
    origen_venta: OrigenVentaEnum = Field(description="Origen de la venta")
    pedido_id: Optional[int] = Field(None, description="ID del pedido origen (ventas online)")
    porcentaje_impuesto: Decimal = Field(description="Porcentaje de impuesto aplicado")
    subtotal: Decimal = Field(description="Subtotal antes de impuesto")
    total_descuento: Decimal = Field(description="Total de descuentos")
    total_impuesto: Decimal = Field(description="Total de impuestos")
    total: Decimal = Field(description="Total final de la venta")
    observaciones: Optional[str] = Field(description="Observaciones de la venta")

    # Campos fiscales
    serie_factura: Optional[str] = Field(description="Serie de factura fiscal")
    numero_factura: Optional[str] = Field(description="Número de factura fiscal")
    uuid_factura: Optional[str] = Field(description="UUID de factura SAT")
    fecha_autorizacion_sat: Optional[datetime] = Field(description="Fecha de autorización SAT")

    # Campos de procesamiento
    procesado_inventario: bool = Field(description="Si ya se procesó el inventario")
    procesado_caja: bool = Field(description="Si ya se procesó la caja")

    # Auditoría
    created_at: Optional[datetime] = Field(description="Fecha de creación")
    updated_at: Optional[datetime] = Field(description="Fecha de última actualización")
    created_by: Optional[int] = Field(description="ID del usuario que creó")
    updated_by: Optional[int] = Field(description="ID del usuario que actualizó")

    # Propiedades de negocio
    puede_modificar: bool = Field(description="Si la venta se puede modificar")
    puede_validar: bool = Field(description="Si la venta se puede validar")
    puede_autorizar: bool = Field(description="Si la venta se puede autorizar")
    puede_anular: bool = Field(description="Si la venta se puede anular")

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class VentaWithDetalles(BaseModel):
    """Schema de respuesta para venta con sus detalles"""
    venta: VentaResponse = Field(description="Información de la venta")
    detalles: List[DetalleVentaResponse] = Field(description="Detalles de la venta")


class VentaListItem(BaseModel):
    """Schema para item de lista de ventas (vista resumida)"""
    id: int = Field(description="ID de la venta")
    numero_venta: str = Field(description="Número de venta")
    cliente_id: int = Field(description="ID del cliente")
    cliente_nombre: Optional[str] = Field(description="Nombre del cliente")
    vendedor_id: int = Field(description="ID del vendedor")
    sucursal_id: int = Field(description="ID de la sucursal")
    fecha_venta: datetime = Field(description="Fecha de la venta")
    estado: EstadoVentaEnum = Field(description="Estado de la venta")
    tipo_venta: TipoVentaEnum = Field(description="Tipo de venta")
    total: Decimal = Field(description="Total de la venta")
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

class VentaListParams(BaseModel):
    """Parámetros para consulta paginada de ventas"""
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Elementos por página")
    search: Optional[str] = Field(None, description="Término de búsqueda")
    estado: Optional[EstadoVentaEnum] = Field(None, description="Filtrar por estado")
    tipo_venta: Optional[TipoVentaEnum] = Field(None, description="Filtrar por tipo")
    origen_venta: Optional[OrigenVentaEnum] = Field(None, description="Filtrar por origen")
    cliente_id: Optional[int] = Field(None, gt=0, description="Filtrar por cliente")
    vendedor_id: Optional[int] = Field(None, gt=0, description="Filtrar por vendedor")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    caja_id: Optional[int] = Field(None, gt=0, description="Filtrar por caja")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    total_min: Optional[Decimal] = Field(None, ge=0, description="Total mínimo")
    total_max: Optional[Decimal] = Field(None, gt=0, description="Total máximo")
    procesado_inventario: Optional[bool] = Field(None, description="Filtrar por procesamiento de inventario")
    procesado_caja: Optional[bool] = Field(None, description="Filtrar por procesamiento de caja")
    sort_by: str = Field("fecha_venta", description="Campo de ordenamiento")
    order: str = Field("desc", pattern="^(asc|desc)$", description="Dirección del ordenamiento")
    include_deleted: bool = Field(False, description="Incluir ventas eliminadas")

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

class VentaCambioEstado(BaseModel):
    """Schema para cambio de estado de venta"""
    observaciones: Optional[str] = Field(
        None,
        max_length=500,
        description="Observaciones del cambio de estado"
    )


class VentaCambioEstadoGeneral(BaseModel):
    """Schema para cambio de estado general de venta"""
    estado: EstadoVentaEnum = Field(description="Nuevo estado de la venta")
    observaciones: Optional[str] = Field(
        None,
        max_length=500,
        description="Observaciones del cambio de estado"
    )


class VentaValidacion(BaseModel):
    """Schema para validación de venta"""
    validar_stock: bool = Field(
        True,
        description="Si se debe validar stock disponible"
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


class VentaAutorizacion(BaseModel):
    """Schema para autorización de venta"""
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

class VentaPaginatedResponse(BaseModel):
    """Schema de respuesta paginada para ventas"""
    items: List[VentaListItem] = Field(description="Lista de ventas")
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

class VentaValidationError(BaseModel):
    """Schema para errores de validación de venta"""
    field: str = Field(description="Campo con error")
    message: str = Field(description="Mensaje de error")
    code: str = Field(description="Código de error")


class VentaOperationResult(BaseModel):
    """Schema para resultado de operaciones de venta"""
    success: bool = Field(description="Si la operación fue exitosa")
    message: str = Field(description="Mensaje descriptivo")
    venta_id: Optional[int] = Field(description="ID de la venta afectada")
    errors: Optional[List[VentaValidationError]] = Field(
        None,
        description="Lista de errores si los hay"
    )


# ========================
# Schemas de estadísticas y reportes
# ========================

class VentaEstadisticas(BaseModel):
    """Schema para estadísticas de ventas"""
    total_ventas: int = Field(description="Total de ventas en el período")
    monto_total: Decimal = Field(description="Monto total vendido")
    promedio_venta: Decimal = Field(description="Promedio por venta")
    fecha_desde: date = Field(description="Fecha inicio del período")
    fecha_hasta: date = Field(description="Fecha fin del período")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class VentaReportePorEstado(BaseModel):
    """Schema para reporte de ventas por estado"""
    estado: EstadoVentaEnum = Field(description="Estado de la venta")
    cantidad: int = Field(description="Cantidad de ventas en este estado")
    monto_total: Decimal = Field(description="Monto total en este estado")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class VentaReportePorTipo(BaseModel):
    """Schema para reporte de ventas por tipo"""
    tipo_venta: TipoVentaEnum = Field(description="Tipo de venta")
    cantidad: int = Field(description="Cantidad de ventas de este tipo")
    monto_total: Decimal = Field(description="Monto total de este tipo")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ProductoMasVendido(BaseModel):
    """Schema para productos más vendidos"""
    producto_id: int = Field(description="ID del producto")
    descripcion_producto: str = Field(description="Descripción del producto")
    cantidad_vendida: Decimal = Field(description="Cantidad total vendida")
    monto_total: Decimal = Field(description="Monto total vendido del producto")
    numero_ventas: int = Field(description="Número de ventas que incluyen el producto")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class VendedorTopVentas(BaseModel):
    """Schema para vendedores con mejores ventas"""
    vendedor_id: int = Field(description="ID del vendedor")
    nombre_vendedor: str = Field(description="Nombre del vendedor")
    total_ventas: int = Field(description="Total de ventas realizadas")
    monto_total: Decimal = Field(description="Monto total vendido")
    promedio_venta: Decimal = Field(description="Promedio por venta")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


# ========================
# Schemas de consultas específicas
# ========================

class VentasPendientesResponse(BaseModel):
    """Schema para consultas de ventas pendientes"""
    ventas_pendientes_validacion: List[VentaListItem] = Field(
        description="Ventas pendientes de validación"
    )
    ventas_pendientes_autorizacion: List[VentaListItem] = Field(
        description="Ventas pendientes de autorización"
    )
    ventas_pendientes_inventario: List[VentaListItem] = Field(
        description="Ventas pendientes de procesamiento de inventario"
    )
    ventas_pendientes_caja: List[VentaListItem] = Field(
        description="Ventas pendientes de procesamiento de caja"
    )


class VentaResumen(BaseModel):
    """Schema para resumen de venta"""
    venta_id: int = Field(description="ID de la venta")
    numero_venta: str = Field(description="Número de venta")
    cliente_nombre: str = Field(description="Nombre del cliente")
    vendedor_nombre: str = Field(description="Nombre del vendedor")
    fecha_venta: datetime = Field(description="Fecha de la venta")
    estado: EstadoVentaEnum = Field(description="Estado actual")
    total_items: int = Field(description="Total de items en la venta")
    subtotal: Decimal = Field(description="Subtotal de la venta")
    total_descuento: Decimal = Field(description="Total de descuentos")
    total_impuesto: Decimal = Field(description="Total de impuestos")
    total: Decimal = Field(description="Total final")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


# ========================
# Schemas para Reportes
# ========================

class ReporteVentasFiltros(BaseModel):
    """Filtros para el reporte de ventas"""
    # Rango de fechas (obligatorio)
    fecha_desde: date = Field(
        ...,
        description="Fecha de inicio del reporte"
    )
    fecha_hasta: date = Field(
        ...,
        description="Fecha de fin del reporte"
    )

    # Filtros opcionales
    estado: Optional[EstadoVentaEnum] = Field(
        None,
        description="Filtrar por estado de venta"
    )
    tipo_venta: Optional[TipoVentaEnum] = Field(
        None,
        description="Filtrar por tipo de venta"
    )
    origen_venta: Optional[OrigenVentaEnum] = Field(
        None,
        description="Filtrar por origen de venta"
    )
    sucursal_id: Optional[int] = Field(
        None,
        gt=0,
        description="Filtrar por sucursal"
    )
    vendedor_id: Optional[int] = Field(
        None,
        gt=0,
        description="Filtrar por vendedor"
    )
    incluir_detalles: bool = Field(
        False,
        description="Incluir detalles de productos en el reporte"
    )

    # Agrupación
    agrupar_por: str = Field(
        "fecha",
        description="Criterio de agrupación: fecha, mes, vendedor, sucursal, tipo, estado, ninguno",
        pattern="^(fecha|mes|vendedor|sucursal|tipo|estado|ninguno)$"
    )

    @validator("fecha_hasta")
    def validate_fecha_hasta(cls, v, values):
        """Valida que fecha_hasta sea posterior a fecha_desde"""
        if "fecha_desde" in values and v < values["fecha_desde"]:
            raise ValueError("fecha_hasta debe ser posterior o igual a fecha_desde")
        return v

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "fecha_desde": "2025-01-01",
                "fecha_hasta": "2025-10-08",
                "estado": "autorizado",
                "tipo_venta": "contado",
                "origen_venta": "presencial",
                "incluir_detalles": False,
                "agrupar_por": "fecha"
            }
        }


class DetalleVentaReporteItem(BaseModel):
    """Item de detalle de venta para reportes"""
    producto_nombre: str
    cantidad: int
    precio_unitario: Decimal
    descuento: Decimal
    subtotal: Decimal

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class VentaReporteItem(BaseModel):
    """Item de venta para el reporte"""
    numero_venta: str
    fecha_venta: datetime
    cliente_nombre: str
    vendedor_nombre: str
    sucursal_nombre: str
    estado: str
    tipo_venta: str
    subtotal: Decimal
    total_descuento: Decimal
    total_impuesto: Decimal
    total: Decimal
    detalles: Optional[List[DetalleVentaReporteItem]] = None

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ReporteVentasEstadisticas(BaseModel):
    """Estadísticas del reporte de ventas"""
    total_ventas: int
    monto_total: Decimal
    monto_descuentos: Decimal
    monto_impuestos: Decimal
    promedio_venta: Decimal

    # Desglose por estado
    ventas_por_estado: Dict[str, int]

    # Desglose por tipo
    ventas_por_tipo: Dict[str, int]

    fecha_generacion: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ReporteVentasGrupo(BaseModel):
    """Grupo de ventas en el reporte"""
    nombre_grupo: str
    total_ventas: int
    monto_total: Decimal
    ventas: List[VentaReporteItem]

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ReporteVentasResponse(BaseModel):
    """Respuesta completa del reporte de ventas"""
    filtros_aplicados: ReporteVentasFiltros
    estadisticas: ReporteVentasEstadisticas
    grupos: List[ReporteVentasGrupo]

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }

