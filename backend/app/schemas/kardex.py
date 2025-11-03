from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List, Literal
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class TipoMovimientoKardex(str, Enum):
    """Tipos de movimiento para el kardex"""
    ENTRADA = "ENTRADA"
    SALIDA = "SALIDA"
    AJUSTE = "AJUSTE"
    TRANSFERENCIA = "TRANSFERENCIA"
    VENTA = "VENTA"
    COMPRA = "COMPRA"


class MovimientoInventarioBase(BaseModel):
    """Schema base para movimientos de inventario"""
    producto_id: int = Field(..., gt=0, description="ID del producto")
    fecha: datetime = Field(..., description="Fecha del movimiento")
    tipo: TipoMovimientoKardex = Field(..., description="Tipo de movimiento")
    doc_tipo: str = Field(..., min_length=1, max_length=50, description="Tipo de documento")
    doc_ref: str = Field(..., min_length=1, max_length=100, description="Referencia del documento")
    cantidad_in: int = Field(0, ge=0, description="Cantidad de entrada")
    cantidad_out: int = Field(0, ge=0, description="Cantidad de salida")
    costo_unitario: Decimal = Field(..., gt=0, description="Costo unitario")
    usuario_id: int = Field(..., gt=0, description="ID del usuario responsable")
    bodega_origen_id: Optional[int] = Field(None, gt=0, description="ID de la bodega origen")
    bodega_destino_id: Optional[int] = Field(None, gt=0, description="ID de la bodega destino")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales")

    @field_validator('doc_tipo')
    @classmethod
    def validate_doc_tipo(cls, v):
        """Normaliza el tipo de documento"""
        return v.strip().upper() if v else v

    @field_validator('doc_ref')
    @classmethod
    def validate_doc_ref(cls, v):
        """Normaliza la referencia del documento"""
        return v.strip().upper() if v else v


class MovimientoInventarioCreate(MovimientoInventarioBase):
    """Schema para crear movimientos de inventario"""
    pass


class MovimientoInventarioUpdate(BaseModel):
    """Schema para actualizar movimientos de inventario (solo campos editables)"""
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales")


class MovimientoInventarioResponse(MovimientoInventarioBase):
    """Schema para respuestas de movimientos de inventario"""
    id: int
    saldo_anterior: Optional[int] = None
    saldo_nuevo: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    class Config:
        from_attributes = True


class KardexItemResponse(BaseModel):
    """Schema para items individuales del kardex"""
    fecha: str = Field(..., description="Fecha en formato YYYY-MM-DD")
    tipo: str = Field(..., description="Tipo de movimiento")
    doc_tipo: str = Field(..., description="Tipo de documento")
    doc_ref: str = Field(..., description="Referencia del documento")
    bodega: Optional[str] = Field(None, description="Nombre de la bodega")
    cantidad_in: int = Field(0, alias="in", description="Cantidad de entrada")
    cantidad_out: int = Field(0, alias="out", description="Cantidad de salida")
    saldo: int = Field(..., description="Saldo después del movimiento")
    costo_unitario: float = Field(..., description="Costo unitario")
    valor_total: float = Field(..., description="Valor total del movimiento")
    observaciones: Optional[str] = Field(None, description="Observaciones")

    class Config:
        populate_by_name = True


class KardexTotalesResponse(BaseModel):
    """Schema para totales del kardex"""
    entradas: int = Field(0, description="Total de entradas")
    salidas: int = Field(0, description="Total de salidas")
    ajustes: int = Field(0, description="Total de ajustes")
    saldo_inicial: int = Field(0, description="Saldo inicial del período")
    saldo_final: int = Field(0, description="Saldo final del período")


class KardexPaginationResponse(BaseModel):
    """Schema para paginación del kardex"""
    page: int = Field(..., description="Página actual")
    page_size: int = Field(..., description="Tamaño de página")
    total: int = Field(..., description="Total de registros")
    pages: int = Field(..., description="Total de páginas")
    has_next: bool = Field(..., description="Tiene página siguiente")
    has_prev: bool = Field(..., description="Tiene página anterior")


class ProductoKardexInfo(BaseModel):
    """Schema para información del producto en el kardex"""
    id: int = Field(..., description="ID del producto")
    codigo: str = Field(..., description="Código del producto")
    nombre: str = Field(..., description="Nombre del producto")
    marca: Optional[str] = Field(None, description="Marca del producto")
    modelo: Optional[str] = Field(None, description="Modelo del producto")
    stock_actual: int = Field(..., description="Stock actual del producto")


class KardexFiltrosResponse(BaseModel):
    """Schema para filtros aplicados en el kardex"""
    bodega_id: Optional[int] = Field(None, description="ID de la bodega filtrada")
    fecha_desde: Optional[str] = Field(None, description="Fecha desde en formato YYYY-MM-DD")
    fecha_hasta: Optional[str] = Field(None, description="Fecha hasta en formato YYYY-MM-DD")
    tipos: Optional[List[str]] = Field(None, description="Tipos de movimiento filtrados")


class KardexResponse(BaseModel):
    """Schema principal para la respuesta del kardex"""
    producto: ProductoKardexInfo = Field(..., description="Información del producto")
    filtros: KardexFiltrosResponse = Field(..., description="Filtros aplicados")
    items: List[KardexItemResponse] = Field(..., description="Items del kardex")
    totales: KardexTotalesResponse = Field(..., description="Totales calculados")
    pagination: KardexPaginationResponse = Field(..., description="Información de paginación")


class KardexFilter(BaseModel):
    """Schema para filtros del kardex"""
    bodega_id: Optional[int] = Field(None, gt=0, description="Filtrar por bodega")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    tipos: Optional[List[TipoMovimientoKardex]] = Field(None, description="Tipos de movimiento")
    page: int = Field(1, ge=1, description="Número de página")
    page_size: int = Field(50, ge=1, le=100, description="Tamaño de página")

    @field_validator('fecha_hasta')
    @classmethod
    def validate_fecha_hasta(cls, v, info):
        """Valida que fecha_hasta sea mayor o igual a fecha_desde"""
        if v and info.data.get('fecha_desde') and v < info.data['fecha_desde']:
            raise ValueError('fecha_hasta debe ser mayor o igual a fecha_desde')
        return v


# Schemas para operaciones específicas

class EntradaInventarioRequest(BaseModel):
    """Schema para registrar entradas de inventario"""
    cantidad: int = Field(..., gt=0, description="Cantidad a ingresar")
    costo_unitario: Decimal = Field(..., gt=0, description="Costo unitario")
    doc_tipo: str = Field(..., min_length=1, max_length=50, description="Tipo de documento")
    doc_ref: str = Field(..., min_length=1, max_length=100, description="Referencia del documento")
    bodega_destino_id: Optional[int] = Field(None, gt=0, description="ID de la bodega destino")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales")


class SalidaInventarioRequest(BaseModel):
    """Schema para registrar salidas de inventario"""
    cantidad: int = Field(..., gt=0, description="Cantidad a sacar")
    costo_unitario: Decimal = Field(..., gt=0, description="Costo unitario")
    doc_tipo: str = Field(..., min_length=1, max_length=50, description="Tipo de documento")
    doc_ref: str = Field(..., min_length=1, max_length=100, description="Referencia del documento")
    bodega_origen_id: Optional[int] = Field(None, gt=0, description="ID de la bodega origen")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales")


class AjusteInventarioRequest(BaseModel):
    """Schema para registrar ajustes de inventario"""
    cantidad_ajuste: int = Field(..., description="Cantidad del ajuste (positivo o negativo)")
    costo_unitario: Decimal = Field(..., gt=0, description="Costo unitario")
    doc_ref: str = Field(..., min_length=1, max_length=100, description="Referencia del documento")
    bodega_id: Optional[int] = Field(None, gt=0, description="ID de la bodega")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales")

    @field_validator('cantidad_ajuste')
    @classmethod
    def validate_cantidad_ajuste(cls, v):
        """Valida que la cantidad de ajuste no sea cero"""
        if v == 0:
            raise ValueError('La cantidad de ajuste no puede ser 0')
        return v


class TransferenciaInventarioRequest(BaseModel):
    """Schema para registrar transferencias de inventario"""
    cantidad: int = Field(..., gt=0, description="Cantidad a transferir")
    costo_unitario: Decimal = Field(..., gt=0, description="Costo unitario")
    doc_ref: str = Field(..., min_length=1, max_length=100, description="Referencia del documento")
    bodega_origen_id: int = Field(..., gt=0, description="ID de la bodega origen")
    bodega_destino_id: int = Field(..., gt=0, description="ID de la bodega destino")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones adicionales")

    @field_validator('bodega_destino_id')
    @classmethod
    def validate_bodegas_diferentes(cls, v, info):
        """Valida que las bodegas origen y destino sean diferentes"""
        if v and info.data.get('bodega_origen_id') and v == info.data['bodega_origen_id']:
            raise ValueError('Las bodegas de origen y destino no pueden ser iguales')
        return v


class MovimientosDocumentoResponse(BaseModel):
    """Schema para movimientos asociados a un documento"""
    doc_tipo: str = Field(..., description="Tipo de documento")
    doc_ref: str = Field(..., description="Referencia del documento")
    movimientos: List[MovimientoInventarioResponse] = Field(..., description="Lista de movimientos")
    total_movimientos: int = Field(..., description="Total de movimientos")


class UltimosMovimientosResponse(BaseModel):
    """Schema para últimos movimientos"""
    movimientos: List[MovimientoInventarioResponse] = Field(..., description="Lista de movimientos")
    total: int = Field(..., description="Total de movimientos retornados")