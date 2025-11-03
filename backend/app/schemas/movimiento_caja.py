from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field, validator


class TipoMovimientoEnum(str, Enum):
    INGRESO = "ingreso"
    EGRESO = "egreso"


class OrigenMovimientoEnum(str, Enum):
    VENTA = "venta"
    DEVOLUCION = "devolucion"
    AJUSTE = "ajuste"
    OTROS = "otros"


class MovimientoCajaBase(BaseModel):
    caja_id: int = Field(..., gt=0, description="ID de la caja")
    tipo: TipoMovimientoEnum = Field(..., description="Tipo de movimiento")
    monto: Decimal = Field(..., gt=0, description="Monto del movimiento")
    concepto: str = Field(..., min_length=1, max_length=150, description="Concepto del movimiento")
    origen: OrigenMovimientoEnum = Field(..., description="Origen del movimiento")
    referencia: Optional[str] = Field(None, max_length=100, description="Referencia (número de pedido, etc.)")

    @validator('concepto')
    def validate_concepto(cls, v):
        return v.strip()


class MovimientoCajaCreate(MovimientoCajaBase):
    usuario_id: int = Field(..., gt=0, description="ID del usuario que registra")
    fecha_hora: datetime = Field(default_factory=datetime.utcnow, description="Fecha y hora del movimiento")


class MovimientoCajaResponse(MovimientoCajaBase):
    id: int
    usuario_id: int
    fecha_hora: datetime
    recibo_num: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    class Config:
        from_attributes = True


class MovimientoCajaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Movimientos por página")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en concepto y referencia")
    caja_id: Optional[int] = Field(None, gt=0, description="Filtrar por caja")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    tipo: Optional[TipoMovimientoEnum] = Field(None, description="Filtrar por tipo")
    origen: Optional[OrigenMovimientoEnum] = Field(None, description="Filtrar por origen")
    usuario_id: Optional[int] = Field(None, gt=0, description="Filtrar por usuario")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    monto_min: Optional[Decimal] = Field(None, ge=0, description="Monto mínimo")
    monto_max: Optional[Decimal] = Field(None, ge=0, description="Monto máximo")
    order_by: str = Field("fecha_hora", pattern="^(id|caja_id|tipo|monto|fecha_hora|usuario_id|created_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class MovimientoCajaPaginatedResponse(BaseModel):
    movimientos: List[MovimientoCajaResponse]
    pagination: dict


# Extended response with related data
class MovimientoCajaDetailResponse(MovimientoCajaResponse):
    caja_codigo: Optional[str] = None
    caja_nombre: Optional[str] = None
    usuario_nombre: Optional[str] = None
    sucursal_nombre: Optional[str] = None


class MovimientoCajaResumenResponse(BaseModel):
    caja_id: int
    caja_codigo: Optional[str]
    caja_nombre: Optional[str]
    total_ingresos: Decimal
    total_egresos: Decimal
    saldo_neto: Decimal
    cantidad_movimientos: int
    fecha_desde: Optional[date]
    fecha_hasta: Optional[date]