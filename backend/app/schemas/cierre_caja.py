from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class CierreCajaBase(BaseModel):
    caja_id: int = Field(..., gt=0, description="ID de la caja")
    usuario_id: int = Field(..., gt=0, description="ID del usuario que cierra")
    monto_teorico: Decimal = Field(..., ge=0, description="Monto teórico calculado por el sistema")
    monto_declarado: Decimal = Field(..., ge=0, description="Monto contado por el cajero")
    detalle_denom: Optional[Dict[str, Any]] = Field(None, description="Desglose por denominaciones")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones")


class CierreCajaCreate(CierreCajaBase):
    fecha_hora: datetime = Field(default_factory=datetime.utcnow, description="Fecha y hora de cierre")


class CierreCajaResponse(CierreCajaBase):
    id: int
    diferencia: Decimal
    fecha_hora: datetime
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    @property
    def has_difference(self) -> bool:
        return abs(self.diferencia) > Decimal('0.01')

    @property
    def difference_type(self) -> str:
        if self.diferencia > 0:
            return "sobrante"
        elif self.diferencia < 0:
            return "faltante"
        else:
            return "exacto"

    class Config:
        from_attributes = True


class CierreCajaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Cierres por página")
    caja_id: Optional[int] = Field(None, gt=0, description="Filtrar por caja")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    usuario_id: Optional[int] = Field(None, gt=0, description="Filtrar por usuario")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    con_diferencia: Optional[bool] = Field(None, description="Filtrar cierres con diferencias")
    order_by: str = Field("fecha_hora", pattern="^(id|caja_id|usuario_id|fecha_hora|monto_teorico|monto_declarado|diferencia|created_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class CierreCajaPaginatedResponse(BaseModel):
    cierres: List[CierreCajaResponse]
    pagination: dict


# Extended response with related data
class CierreCajaDetailResponse(CierreCajaResponse):
    caja_codigo: Optional[str] = None
    caja_nombre: Optional[str] = None
    usuario_nombre: Optional[str] = None
    sucursal_nombre: Optional[str] = None


class CierreCajaResumenDiferenciasResponse(BaseModel):
    sucursal_id: Optional[int]
    sucursal_nombre: Optional[str]
    total_cierres: int
    cierres_con_diferencias: int
    total_sobrantes: Decimal
    total_faltantes: Decimal
    diferencia_neta: Decimal
    fecha_desde: Optional[date]
    fecha_hasta: Optional[date]