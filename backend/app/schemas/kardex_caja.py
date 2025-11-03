from typing import Optional, List, Dict, Any
from datetime import datetime, date
from pydantic import BaseModel, Field
from enum import Enum


class TipoMovimientoKardexEnum(str, Enum):
    INGRESO = "INGRESO"
    EGRESO = "EGRESO"


class OrigenMovimientoKardexEnum(str, Enum):
    VENTA = "VENTA"
    DEVOLUCION = "DEVOLUCION"
    AJUSTE = "AJUSTE"
    OTROS = "OTROS"


class KardexMovimientoResponse(BaseModel):
    fecha_hora: str
    referencia: str
    tipo: str
    origen: str
    concepto: str
    monto_mas: float
    monto_menos: float
    saldo: float
    usuario: str
    recibo_num: Optional[int] = None


class KardexTotalesResponse(BaseModel):
    ingresos: float
    egresos: float
    saldo_inicial: float
    saldo_final: float


class KardexPaginationResponse(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int
    has_next: bool
    has_prev: bool


class KardexCajaResponse(BaseModel):
    """Respuesta completa del Kardex de Caja"""
    caja: Dict[str, Any]
    filtros: Dict[str, Any]
    movimientos: List[KardexMovimientoResponse]
    totales: KardexTotalesResponse
    pagination: KardexPaginationResponse

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat() if v else None
        }


class KardexCajaFilter(BaseModel):
    """Filtros para el Kardex de Caja"""
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=100)
    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None
    tipo_movimiento: Optional[TipoMovimientoKardexEnum] = None
    origen: Optional[OrigenMovimientoKardexEnum] = None
    usuario_id: Optional[int] = None
    buscar: Optional[str] = Field(default=None, max_length=100)
    solo_efectivo: bool = False


class ResumenOrigenResponse(BaseModel):
    """Respuesta del resumen por origen/método de pago"""
    origen: str
    total: float
    cantidad: int


class KardexResumenResponse(BaseModel):
    """Respuesta del resumen general de una caja"""
    caja: Dict[str, Any]
    apertura_actual: Optional[Dict[str, Any]]
    resumen_por_origen: List[ResumenOrigenResponse]
    totales: KardexTotalesResponse


class KardexExportRequest(BaseModel):
    """Request para exportación de Kardex"""
    formato: str = Field(..., pattern="^(csv|pdf)$")
    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None
    tipo_movimiento: Optional[TipoMovimientoKardexEnum] = None
    origen: Optional[OrigenMovimientoKardexEnum] = None
    usuario_id: Optional[int] = None
    buscar: Optional[str] = Field(default=None, max_length=100)
    incluir_totales: bool = True


class MovimientoCajaCreateRequest(BaseModel):
    """Request para agregar un movimiento manual"""
    tipo: TipoMovimientoKardexEnum
    origen: OrigenMovimientoKardexEnum
    monto: float = Field(..., gt=0)
    concepto: str = Field(..., min_length=1, max_length=150)
    referencia: Optional[str] = Field(default=None, max_length=100)
    observaciones: Optional[str] = Field(default=None, max_length=255)


class MovimientoCajaResponse(BaseModel):
    """Respuesta después de crear un movimiento"""
    success: bool
    message: str
    movimiento_id: Optional[int] = None
    recibo_num: Optional[int] = None
    saldo_actual: float