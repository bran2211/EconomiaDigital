from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field, validator


class TipoMovimientoCuentaEnum(str, Enum):
    DEPOSITO = "deposito"
    RETIRO = "retiro"
    TRANSFERENCIA_INTERNA = "transferencia_interna"
    CARGO = "cargo"
    ABONO = "abono"
    AJUSTE = "ajuste"


class MovimientoCuentaBase(BaseModel):
    cuenta_id: int = Field(..., gt=0, description="ID de la cuenta")
    tipo: TipoMovimientoCuentaEnum = Field(..., description="Tipo de movimiento")
    monto: Decimal = Field(..., gt=0, description="Monto del movimiento")
    descripcion: str = Field(..., min_length=1, max_length=200, description="Descripción del movimiento")
    fecha_valor: date = Field(..., description="Fecha valor del movimiento")
    referencia: Optional[str] = Field(None, max_length=100, description="Referencia del movimiento")
    cuenta_destino_id: Optional[int] = Field(None, gt=0, description="ID cuenta destino (transferencias internas)")

    @validator('descripcion')
    def validate_descripcion(cls, v):
        return v.strip()

    @validator('cuenta_destino_id')
    def validate_cuenta_destino(cls, v, values):
        # For internal transfers, destination account is required and must be different
        if 'tipo' in values and values['tipo'] == TipoMovimientoCuentaEnum.TRANSFERENCIA_INTERNA:
            if not v:
                raise ValueError('La cuenta destino es requerida para transferencias internas')
            if 'cuenta_id' in values and v == values['cuenta_id']:
                raise ValueError('La cuenta destino debe ser diferente a la cuenta origen')
        return v


class MovimientoCuentaCreate(MovimientoCuentaBase):
    usuario_id: int = Field(..., gt=0, description="ID del usuario que registra")


class MovimientoCuentaResponse(MovimientoCuentaBase):
    id: int
    usuario_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    @property
    def is_debit(self) -> bool:
        return self.tipo in [
            TipoMovimientoCuentaEnum.RETIRO,
            TipoMovimientoCuentaEnum.CARGO,
            TipoMovimientoCuentaEnum.TRANSFERENCIA_INTERNA
        ]

    @property
    def is_credit(self) -> bool:
        return self.tipo in [
            TipoMovimientoCuentaEnum.DEPOSITO,
            TipoMovimientoCuentaEnum.ABONO
        ]

    @property
    def affects_balance(self) -> bool:
        return self.tipo != TipoMovimientoCuentaEnum.AJUSTE

    class Config:
        from_attributes = True


class MovimientoCuentaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Movimientos por página")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en descripción y referencia")
    cuenta_id: Optional[int] = Field(None, gt=0, description="Filtrar por cuenta")
    banco: Optional[str] = Field(None, max_length=80, description="Filtrar por banco")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    tipo: Optional[TipoMovimientoCuentaEnum] = Field(None, description="Filtrar por tipo")
    usuario_id: Optional[int] = Field(None, gt=0, description="Filtrar por usuario")
    fecha_desde: Optional[date] = Field(None, description="Fecha desde")
    fecha_hasta: Optional[date] = Field(None, description="Fecha hasta")
    monto_min: Optional[Decimal] = Field(None, ge=0, description="Monto mínimo")
    monto_max: Optional[Decimal] = Field(None, ge=0, description="Monto máximo")
    referencia: Optional[str] = Field(None, max_length=100, description="Filtrar por referencia")
    order_by: str = Field("fecha_valor", pattern="^(id|cuenta_id|tipo|monto|fecha_valor|usuario_id|created_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class MovimientoCuentaPaginatedResponse(BaseModel):
    movimientos: List[MovimientoCuentaResponse]
    pagination: dict


# Extended response with related data
class MovimientoCuentaDetailResponse(MovimientoCuentaResponse):
    banco: Optional[str] = None
    numero_cuenta: Optional[str] = None
    cuenta_titular: Optional[str] = None
    cuenta_destino_banco: Optional[str] = None
    cuenta_destino_numero: Optional[str] = None
    usuario_nombre: Optional[str] = None
    sucursal_nombre: Optional[str] = None


class MovimientoCuentaResumenResponse(BaseModel):
    cuenta_id: int
    banco: Optional[str]
    numero_cuenta: Optional[str]
    total_depositos: Decimal
    total_retiros: Decimal
    total_cargos: Decimal
    total_abonos: Decimal
    saldo_neto: Decimal
    cantidad_movimientos: int
    fecha_desde: Optional[date]
    fecha_hasta: Optional[date]