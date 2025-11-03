from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field, validator


class TransferenciaCajaBase(BaseModel):
    caja_origen_id: int = Field(..., gt=0, description="ID de la caja origen")
    caja_destino_id: int = Field(..., gt=0, description="ID de la caja destino")
    monto: Decimal = Field(..., gt=0, description="Monto a transferir")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones")

    @validator('caja_destino_id')
    def validate_different_cajas(cls, v, values):
        if 'caja_origen_id' in values and v == values['caja_origen_id']:
            raise ValueError('La caja destino debe ser diferente a la caja origen')
        return v


class TransferenciaCajaCreate(TransferenciaCajaBase):
    usuario_id: int = Field(..., gt=0, description="ID del usuario que ejecuta")
    fecha_hora: datetime = Field(default_factory=datetime.utcnow, description="Fecha y hora de la transferencia")


class TransferenciaCajaResponse(TransferenciaCajaBase):
    id: int
    usuario_id: int
    fecha_hora: datetime
    inter_sucursal: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    @property
    def is_inter_branch(self) -> bool:
        return self.inter_sucursal

    class Config:
        from_attributes = True


class TransferenciaCajaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Transferencias por página")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en observaciones")
    caja_origen_id: Optional[int] = Field(None, gt=0, description="Filtrar por caja origen")
    caja_destino_id: Optional[int] = Field(None, gt=0, description="Filtrar por caja destino")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    usuario_id: Optional[int] = Field(None, gt=0, description="Filtrar por usuario")
    inter_sucursal: Optional[bool] = Field(None, description="Filtrar transferencias inter-sucursal")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    order_by: str = Field("fecha_hora", pattern="^(id|caja_origen_id|caja_destino_id|monto|fecha_hora|usuario_id|created_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class TransferenciaCajaPaginatedResponse(BaseModel):
    transferencias: List[TransferenciaCajaResponse]
    pagination: dict


# Extended response with related data
class TransferenciaCajaDetailResponse(TransferenciaCajaResponse):
    caja_origen_codigo: Optional[str] = None
    caja_origen_nombre: Optional[str] = None
    caja_destino_codigo: Optional[str] = None
    caja_destino_nombre: Optional[str] = None
    usuario_nombre: Optional[str] = None
    sucursal_origen_nombre: Optional[str] = None
    sucursal_destino_nombre: Optional[str] = None


class TransferenciaCajaResumenResponse(BaseModel):
    sucursal_id: Optional[int]
    sucursal_nombre: Optional[str]
    total_transferencias: int
    total_enviadas: Decimal
    total_recibidas: Decimal
    saldo_neto: Decimal
    transferencias_inter_sucursal: int
    fecha_desde: Optional[date]
    fecha_hasta: Optional[date]