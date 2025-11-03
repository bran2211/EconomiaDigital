from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field, validator


class MonedaEnum(str, Enum):
    GTQ = "GTQ"
    USD = "USD"


class TipoCuentaEnum(str, Enum):
    MONETARIA = "monetaria"
    AHORRO = "ahorro"
    CHEQUES = "cheques"


class CuentaBancariaBase(BaseModel):
    banco: str = Field(..., min_length=1, max_length=80, description="Nombre del banco")
    numero_cuenta: str = Field(..., min_length=1, max_length=30, description="Número de cuenta")
    tipo: TipoCuentaEnum = Field(..., description="Tipo de cuenta")
    titular: str = Field(..., min_length=1, max_length=120, description="Titular de la cuenta")
    moneda: MonedaEnum = Field(MonedaEnum.GTQ, description="Moneda de la cuenta")
    sucursal_id: Optional[int] = Field(None, gt=0, description="ID de la sucursal (null para cuentas corporativas)")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones")

    @validator('banco')
    def validate_banco(cls, v):
        return v.strip()

    @validator('numero_cuenta')
    def validate_numero_cuenta(cls, v):
        return v.strip()

    @validator('titular')
    def validate_titular(cls, v):
        return v.strip()


class CuentaBancariaCreate(CuentaBancariaBase):
    pass


class CuentaBancariaUpdate(BaseModel):
    banco: Optional[str] = Field(None, min_length=1, max_length=80)
    numero_cuenta: Optional[str] = Field(None, min_length=1, max_length=30)
    tipo: Optional[TipoCuentaEnum] = None
    titular: Optional[str] = Field(None, min_length=1, max_length=120)
    moneda: Optional[MonedaEnum] = None
    sucursal_id: Optional[int] = Field(None, gt=0)
    observaciones: Optional[str] = Field(None, max_length=500)

    @validator('banco')
    def validate_banco(cls, v):
        if v is not None:
            return v.strip()
        return v

    @validator('numero_cuenta')
    def validate_numero_cuenta(cls, v):
        if v is not None:
            return v.strip()
        return v

    @validator('titular')
    def validate_titular(cls, v):
        if v is not None:
            return v.strip()
        return v


class CuentaBancariaResponse(CuentaBancariaBase):
    id: int
    saldo_actual: Decimal
    activa: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    @property
    def is_corporate(self) -> bool:
        return self.sucursal_id is None

    @property
    def account_identifier(self) -> str:
        return f"{self.banco}-{self.numero_cuenta}"

    class Config:
        from_attributes = True


class CuentaBancariaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Cuentas por página")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en banco, número de cuenta y titular")
    banco: Optional[str] = Field(None, max_length=80, description="Filtrar por banco")
    tipo: Optional[TipoCuentaEnum] = Field(None, description="Filtrar por tipo")
    moneda: Optional[MonedaEnum] = Field(None, description="Filtrar por moneda")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    activa: Optional[bool] = Field(None, description="Filtrar por estado activo")
    is_corporate: Optional[bool] = Field(None, description="Filtrar cuentas corporativas")
    include_deleted: bool = Field(False, description="Incluir cuentas eliminadas")
    order_by: str = Field("created_at", pattern="^(id|banco|numero_cuenta|tipo|titular|moneda|saldo_actual|created_at|updated_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class CuentaBancariaPaginatedResponse(BaseModel):
    cuentas: List[CuentaBancariaResponse]
    pagination: dict


class CuentaBancariaStatusResponse(BaseModel):
    success: bool
    message: str


class CuentaBancariaEstadoRequest(BaseModel):
    activa: bool = Field(..., description="Estado activo de la cuenta")


class CuentaBancariaResumenResponse(BaseModel):
    banco: Optional[str]
    sucursal_id: Optional[int]
    sucursal_nombre: Optional[str]
    total_cuentas: int
    cuentas_activas: int
    saldo_total_gtq: Decimal
    saldo_total_usd: Decimal
    cuentas_por_tipo: dict


class CuentaBancariaEstadoResponse(BaseModel):
    cuenta: CuentaBancariaResponse
    saldo_actual: Decimal
    ultimos_movimientos: List[dict] = []  # Will be populated with movement data