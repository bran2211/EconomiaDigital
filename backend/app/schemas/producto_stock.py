from datetime import datetime
from typing import Optional, List, Literal, Dict, Any
from pydantic import BaseModel, Field, field_validator


# ========================
# Schemas para ProductoStock
# ========================

class ProductoStockBase(BaseModel):
    """Schema base para stock de productos"""
    producto_id: int = Field(..., gt=0, description="ID del producto")
    branch_id: int = Field(..., gt=0, description="ID de la sucursal")
    cantidad: int = Field(..., ge=0, description="Cantidad en stock")
    stock_minimo: Optional[int] = Field(None, ge=0, description="Stock mínimo recomendado")
    stock_maximo: Optional[int] = Field(None, ge=0, description="Stock máximo recomendado")

    @field_validator('stock_maximo')
    @classmethod
    def validate_stock_maximo(cls, v, info):
        """Valida que stock_maximo >= stock_minimo"""
        if v is not None:
            stock_minimo = info.data.get('stock_minimo')
            if stock_minimo is not None and v < stock_minimo:
                raise ValueError('El stock máximo debe ser mayor o igual al stock mínimo')
        return v


class ProductoStockCreate(ProductoStockBase):
    """Schema para crear stock de producto"""
    motivo: Optional[str] = Field("Inicialización de stock", description="Motivo del registro inicial")
    

class ProductoStockUpdate(BaseModel):
    """Schema para actualizar stock de producto"""
    cantidad: Optional[int] = Field(None, ge=0, description="Nueva cantidad en stock")
    stock_minimo: Optional[int] = Field(None, ge=0, description="Nuevo stock mínimo")
    stock_maximo: Optional[int] = Field(None, ge=0, description="Nuevo stock máximo")

    @field_validator('stock_maximo')
    @classmethod
    def validate_stock_maximo(cls, v, info):
        if v is not None:
            stock_minimo = info.data.get('stock_minimo')
            if stock_minimo is not None and v < stock_minimo:
                raise ValueError('El stock máximo debe ser mayor o igual al stock mínimo')
        return v


class ProductoStockResponse(ProductoStockBase):
    """Schema para respuestas de stock de producto"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    created_by: Optional[int]
    updated_by: Optional[int]

    # Propiedades calculadas
    @property
    def tiene_stock_bajo(self) -> bool:
        """Indica si el stock está por debajo del mínimo"""
        if self.stock_minimo is None:
            return False
        return self.cantidad <= self.stock_minimo

    @property
    def esta_sin_stock(self) -> bool:
        """Indica si no hay stock disponible"""
        return self.cantidad == 0

    @property
    def tiene_stock_alto(self) -> bool:
        """Indica si el stock está por encima del máximo"""
        if self.stock_maximo is None:
            return False
        return self.cantidad > self.stock_maximo

    @property
    def estado_stock(self) -> str:
        """Estado descriptivo del stock"""
        if self.esta_sin_stock:
            return "SIN_STOCK"
        elif self.tiene_stock_bajo:
            return "STOCK_BAJO"
        elif self.tiene_stock_alto:
            return "STOCK_ALTO"
        return "NORMAL"

    class Config:
        from_attributes = True


# ========================
# Schemas para MovimientoStock
# ========================

class MovimientoStockBase(BaseModel):
    """Schema base para movimientos de stock"""
    producto_id: int = Field(..., gt=0, description="ID del producto")
    branch_id: int = Field(..., gt=0, description="ID de la sucursal")
    tipo_movimiento: Literal['ENTRADA', 'SALIDA', 'TRANSFERENCIA_OUT', 'TRANSFERENCIA_IN', 'AJUSTE', 'DEVOLUCION'] = Field(
        ..., description="Tipo de movimiento de stock"
    )
    cantidad: int = Field(..., gt=0, description="Cantidad del movimiento")
    motivo: Optional[str] = Field(None, max_length=200, description="Motivo del movimiento")
    referencia: Optional[str] = Field(None, max_length=100, description="Referencia externa (factura, orden, etc.)")
    observaciones: Optional[str] = Field(None, description="Observaciones adicionales")


class MovimientoStockCreate(MovimientoStockBase):
    """Schema para crear movimientos de stock"""
    branch_destino_id: Optional[int] = Field(None, gt=0, description="ID sucursal destino (para transferencias)")

    @field_validator('branch_destino_id')
    @classmethod
    def validate_branch_destino(cls, v, info):
        """Valida que las transferencias tengan sucursal destino"""
        tipo_movimiento = info.data.get('tipo_movimiento')
        if tipo_movimiento in ('TRANSFERENCIA_OUT', 'TRANSFERENCIA_IN'):
            if v is None:
                raise ValueError('Las transferencias requieren sucursal destino')
            if v == info.data.get('branch_id'):
                raise ValueError('No se puede transferir a la misma sucursal')
        return v


class MovimientoStockResponse(MovimientoStockBase):
    """Schema para respuestas de movimientos de stock"""
    id: int
    cantidad_anterior: int = Field(..., description="Cantidad antes del movimiento")
    cantidad_nueva: int = Field(..., description="Cantidad después del movimiento")
    branch_destino_id: Optional[int] = Field(None, description="ID sucursal destino")
    created_at: datetime
    created_by: Optional[int]

    @property
    def es_entrada(self) -> bool:
        """Indica si el movimiento incrementa el stock"""
        return self.tipo_movimiento in ('ENTRADA', 'TRANSFERENCIA_IN', 'DEVOLUCION')

    @property
    def es_salida(self) -> bool:
        """Indica si el movimiento decrementa el stock"""
        return self.tipo_movimiento in ('SALIDA', 'TRANSFERENCIA_OUT')

    @property
    def es_transferencia(self) -> bool:
        """Indica si el movimiento es una transferencia"""
        return self.tipo_movimiento in ('TRANSFERENCIA_OUT', 'TRANSFERENCIA_IN')

    class Config:
        from_attributes = True


# ========================
# Schemas para operaciones específicas
# ========================

class StockAjusteRequest(BaseModel):
    """Schema para ajustes de stock"""
    nueva_cantidad: int = Field(..., ge=0, description="Nueva cantidad de stock")
    motivo: str = Field(..., min_length=5, max_length=200, description="Motivo del ajuste")
    referencia: Optional[str] = Field(None, max_length=100, description="Referencia del ajuste")
    observaciones: Optional[str] = Field(None, description="Observaciones adicionales")


class StockMovimientoRequest(BaseModel):
    """Schema para movimientos de entrada/salida"""
    cantidad: int = Field(..., gt=0, description="Cantidad del movimiento")
    motivo: str = Field(..., min_length=5, max_length=200, description="Motivo del movimiento")
    referencia: Optional[str] = Field(None, max_length=100, description="Referencia externa")
    observaciones: Optional[str] = Field(None, description="Observaciones adicionales")


class TransferenciaStockRequest(BaseModel):
    """Schema para transferencias de stock entre sucursales"""
    branch_destino_id: int = Field(..., gt=0, description="ID de la sucursal destino")
    cantidad: int = Field(..., gt=0, description="Cantidad a transferir")
    motivo: str = Field("Transferencia entre sucursales", max_length=200, description="Motivo de la transferencia")
    referencia: Optional[str] = Field(None, max_length=100, description="Referencia de la transferencia")
    observaciones: Optional[str] = Field(None, description="Observaciones adicionales")

    @field_validator('branch_destino_id')
    @classmethod
    def validate_branch_destino(cls, v, info):
        """La validación de branch_origen != branch_destino se hace en el caso de uso"""
        return v


# ========================
# Schemas para consultas y filtros
# ========================

class StockFilterParams(BaseModel):
    """Schema para parámetros de filtrado de stock"""
    branch_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    producto_id: Optional[int] = Field(None, gt=0, description="Filtrar por producto")
    tiene_stock_bajo: Optional[bool] = Field(None, description="Filtrar productos con stock bajo")
    esta_sin_stock: Optional[bool] = Field(None, description="Filtrar productos sin stock")
    cantidad_min: Optional[int] = Field(None, ge=0, description="Cantidad mínima de stock")
    cantidad_max: Optional[int] = Field(None, ge=0, description="Cantidad máxima de stock")


class MovimientoFilterParams(BaseModel):
    """Schema para parámetros de filtrado de movimientos"""
    branch_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    producto_id: Optional[int] = Field(None, gt=0, description="Filtrar por producto")
    tipo_movimiento: Optional[str] = Field(None, description="Filtrar por tipo de movimiento")
    fecha_desde: Optional[str] = Field(None, description="Fecha inicio (YYYY-MM-DD)")
    fecha_hasta: Optional[str] = Field(None, description="Fecha fin (YYYY-MM-DD)")
    referencia: Optional[str] = Field(None, max_length=100, description="Filtrar por referencia")


# ========================
# Schemas para respuestas complejas
# ========================

class DisponibilidadResponse(BaseModel):
    """Schema para respuestas de verificación de disponibilidad"""
    disponible: bool
    stock_actual: int
    cantidad_requerida: int
    faltante: int
    stock_minimo: Optional[int] = None
    stock_maximo: Optional[int] = None
    tiene_stock_bajo: bool = False
    mensaje: str


class StockResumenResponse(BaseModel):
    """Schema para resumen de stock de un producto"""
    producto_id: int
    total_stock: int
    sucursales_con_stock: int
    sucursales_sin_stock: int
    stock_por_sucursal: List[Dict]
    alertas: List[str]


class TransferenciaResponse(BaseModel):
    """Schema para respuestas de transferencias"""
    transferencia_exitosa: bool
    stock_origen: ProductoStockResponse
    stock_destino: ProductoStockResponse
    cantidad_transferida: int
    referencia: str
    mensaje: str


class StockOperationResponse(BaseModel):
    """Schema genérico para respuestas de operaciones de stock"""
    success: bool
    mensaje: str
    stock_actualizado: Optional[ProductoStockResponse] = None
    cantidad_anterior: Optional[int] = None
    cantidad_nueva: Optional[int] = None
    diferencia: Optional[int] = None
    tipo_operacion: Optional[str] = None


class StockCriticoResponse(BaseModel):
    """Schema para productos con stock crítico"""
    producto_id: int
    branch_id: int
    cantidad_actual: int
    stock_minimo: Optional[int]
    stock_maximo: Optional[int]
    tipo_alerta: Literal['SIN_STOCK', 'STOCK_BAJO']
    prioridad: Literal['ALTA', 'MEDIA', 'BAJA']
    recomendacion: str


# ========================
# Schemas para listas paginadas
# ========================

class ProductoStockPaginatedResponse(BaseModel):
    """Schema para respuestas paginadas de stock"""
    stocks: List[ProductoStockResponse]
    pagination: Dict[str, Any]

    class Config:
        from_attributes = True


class MovimientoStockPaginatedResponse(BaseModel):
    """Schema para respuestas paginadas de movimientos"""
    movimientos: List[MovimientoStockResponse]
    pagination: Dict[str, Any]

    class Config:
        from_attributes = True


# ========================
# Schemas para validación
# ========================

class ValidacionTransferenciaResponse(BaseModel):
    """Schema para respuestas de validación de transferencias"""
    es_valida: bool
    errores: List[str]
    advertencias: List[str]
    puede_proceder: bool
    recomendaciones: List[str]