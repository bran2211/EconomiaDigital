from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class CarritoItemResponse(BaseModel):
    """Schema para respuesta de item de carrito"""
    id: int
    carrito_id: int
    producto_id: int
    nombre_producto: str
    codigo_producto: Optional[str] = None
    precio_unitario: float = Field(..., gt=0, description="Precio unitario del producto")
    cantidad: int = Field(..., gt=0, description="Cantidad del producto")
    subtotal: float = Field(..., ge=0, description="Subtotal del item")
    imagen_url: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CarritoResponse(BaseModel):
    """Schema para respuesta de carrito completo"""
    id: int
    cliente_id: int
    items: List[CarritoItemResponse] = []
    subtotal: float = Field(..., ge=0, description="Subtotal del carrito")
    impuestos: float = Field(..., ge=0, description="Impuestos del carrito")
    descuentos: float = Field(..., ge=0, description="Descuentos del carrito")
    total: float = Field(..., ge=0, description="Total del carrito")
    cantidad_total_items: int = Field(..., ge=0, description="Cantidad total de items")
    created_at: datetime
    updated_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AgregarProductoRequest(BaseModel):
    """Schema para agregar producto al carrito"""
    producto_id: int = Field(..., gt=0, description="ID del producto a agregar")
    cantidad: int = Field(1, gt=0, description="Cantidad a agregar")

    @validator('cantidad')
    def cantidad_debe_ser_positiva(cls, v):
        if v <= 0:
            raise ValueError('La cantidad debe ser mayor a 0')
        return v


class ActualizarCantidadRequest(BaseModel):
    """Schema para actualizar cantidad de producto en carrito"""
    nueva_cantidad: int = Field(..., ge=0, description="Nueva cantidad (0 para eliminar)")

    @validator('nueva_cantidad')
    def cantidad_debe_ser_no_negativa(cls, v):
        if v < 0:
            raise ValueError('La cantidad no puede ser negativa')
        return v


class SincronizarCarritoRequest(BaseModel):
    """Schema para sincronizar carrito del frontend"""
    items: List[dict] = Field(
        ...,
        description="Items del frontend",
        example=[
            {"producto_id": 1, "cantidad": 2},
            {"producto_id": 3, "cantidad": 1}
        ]
    )

    @validator('items')
    def validar_items(cls, v):
        for item in v:
            if not isinstance(item, dict):
                raise ValueError('Cada item debe ser un diccionario')

            if 'producto_id' not in item or 'cantidad' not in item:
                raise ValueError('Cada item debe tener producto_id y cantidad')

            if not isinstance(item['producto_id'], int) or item['producto_id'] <= 0:
                raise ValueError('producto_id debe ser un entero positivo')

            if not isinstance(item['cantidad'], int) or item['cantidad'] <= 0:
                raise ValueError('cantidad debe ser un entero positivo')

        return v


class CarritoResumenResponse(BaseModel):
    """Schema para resumen simplificado del carrito"""
    tiene_carrito: bool
    carrito_id: Optional[int] = None
    items: List[dict] = []
    cantidad_total: int = 0
    subtotal: float = 0.0
    impuestos: float = 0.0
    descuentos: float = 0.0
    total: float = 0.0
    created_at: Optional[str] = None
    expires_at: Optional[str] = None


class ValidacionCarritoResponse(BaseModel):
    """Schema para respuesta de validación de carrito"""
    valido: bool
    errores: List[str] = []
    carrito: Optional[CarritoResponse] = None


class EstadisticasCarritosResponse(BaseModel):
    """Schema para estadísticas de carritos"""
    total_carritos_activos: int
    total_items: int
    valor_promedio: float
    carritos_por_expirar_24h: int


class ProductoMasAgregadoResponse(BaseModel):
    """Schema para productos más agregados a carritos"""
    producto_id: int
    nombre_producto: str
    veces_agregado: int
    cantidad_total: int


class OperacionExitosaResponse(BaseModel):
    """Schema para respuestas de operaciones exitosas"""
    success: bool = True
    message: str
    carrito: Optional[CarritoResponse] = None


class ErrorResponse(BaseModel):
    """Schema para respuestas de error"""
    success: bool = False
    error: str
    details: Optional[str] = None