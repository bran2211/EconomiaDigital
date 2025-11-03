from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field


class AperturaCajaBase(BaseModel):
    caja_id: int = Field(..., gt=0, description="ID de la caja")
    usuario_id: int = Field(..., gt=0, description="ID del usuario que abre")
    monto_apertura: Decimal = Field(..., ge=0, description="Monto de apertura")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones")


class AperturaCajaCreate(AperturaCajaBase):
    fecha_hora: datetime = Field(default_factory=datetime.utcnow, description="Fecha y hora de apertura")


class AperturaCajaResponse(AperturaCajaBase):
    id: int
    fecha_hora: datetime
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    class Config:
        from_attributes = True


class AperturaCajaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Aperturas por página")
    caja_id: Optional[int] = Field(None, gt=0, description="Filtrar por caja")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    usuario_id: Optional[int] = Field(None, gt=0, description="Filtrar por usuario")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    order_by: str = Field("fecha_hora", pattern="^(id|caja_id|usuario_id|fecha_hora|monto_apertura|created_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class AperturaCajaPaginatedResponse(BaseModel):
    aperturas: List[AperturaCajaResponse]
    pagination: dict


# Extended response with related data
class AperturaCajaDetailResponse(AperturaCajaResponse):
    caja_codigo: Optional[str] = None
    caja_nombre: Optional[str] = None
    usuario_nombre: Optional[str] = None
    sucursal_nombre: Optional[str] = None