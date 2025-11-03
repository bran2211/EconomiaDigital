from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from enum import Enum
import re

from pydantic import BaseModel, Field, validator


class MonedaEnum(str, Enum):
    GTQ = "GTQ"
    USD = "USD"


class EstadoCajaEnum(str, Enum):
    CERRADA = "cerrada"
    ABIERTA = "abierta"
    ARQUEO_PENDIENTE = "arqueo_pendiente"
    BLOQUEADA = "bloqueada"


class TipoCajaEnum(str, Enum):
    OPERATIVA = "operativa"
    CUENTA_RECEPTORA = "cuenta_receptora"


class CajaBase(BaseModel):
    codigo: str = Field(..., min_length=1, max_length=20, description="Código único por sucursal")
    nombre: str = Field(..., min_length=3, max_length=100, description="Nombre de la caja")
    sucursal_id: int = Field(..., gt=0, description="ID de la sucursal")
    usuario_id: Optional[int] = Field(None, gt=0, description="ID del usuario (para cuentas de usuario)")
    moneda: MonedaEnum = Field(MonedaEnum.GTQ, description="Moneda de la caja")
    tipo_caja: TipoCajaEnum = Field(TipoCajaEnum.OPERATIVA, description="Tipo de caja (operativa o cuenta receptora)")
    saldo_inicial: Decimal = Field(Decimal('0.00'), ge=0, description="Saldo inicial de la caja")
    limite_efectivo: Optional[Decimal] = Field(None, ge=0, description="Límite de efectivo")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones")

    @validator('codigo')
    def validate_codigo(cls, v):
        v = v.upper().strip()
        if not re.match(r'^[A-Z0-9_-]+$', v):
            raise ValueError('El código solo puede contener letras mayúsculas, números, guiones y guiones bajos')
        return v

    @validator('nombre')
    def validate_nombre(cls, v):
        return v.strip()


class CajaCreate(CajaBase):
    pass


class CajaUpdate(BaseModel):
    codigo: Optional[str] = Field(None, min_length=1, max_length=20)
    nombre: Optional[str] = Field(None, min_length=3, max_length=100)
    usuario_id: Optional[int] = Field(None, gt=0)
    moneda: Optional[MonedaEnum] = None
    tipo_caja: Optional[TipoCajaEnum] = None
    limite_efectivo: Optional[Decimal] = Field(None, ge=0)
    observaciones: Optional[str] = Field(None, max_length=500)

    @validator('codigo')
    def validate_codigo(cls, v):
        if v is not None:
            v = v.upper().strip()
            if not re.match(r'^[A-Z0-9_-]+$', v):
                raise ValueError('El código solo puede contener letras mayúsculas, números, guiones y guiones bajos')
        return v

    @validator('nombre')
    def validate_nombre(cls, v):
        if v is not None:
            return v.strip()
        return v


class CajaResponse(CajaBase):
    id: int
    saldo_actual: Decimal
    estado: EstadoCajaEnum
    correlativo_recibo: int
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
    def can_be_deleted(self) -> bool:
        return self.estado == EstadoCajaEnum.CERRADA

    @property
    def can_operate(self) -> bool:
        return (self.activa and 
                self.estado == EstadoCajaEnum.ABIERTA and 
                not self.is_deleted)

    class Config:
        from_attributes = True


class CajaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Cajas por página")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en código y nombre")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    estado: Optional[EstadoCajaEnum] = Field(None, description="Filtrar por estado")
    moneda: Optional[MonedaEnum] = Field(None, description="Filtrar por moneda")
    tipo_caja: Optional[TipoCajaEnum] = Field(None, description="Filtrar por tipo de caja")
    activa: Optional[bool] = Field(None, description="Filtrar por estado activo")
    include_deleted: bool = Field(False, description="Incluir cajas eliminadas")
    order_by: str = Field("created_at", pattern="^(id|codigo|nombre|sucursal_id|moneda|saldo_actual|estado|created_at|updated_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class CajaPaginatedResponse(BaseModel):
    cajas: List[CajaResponse]
    pagination: dict


class CajaStatusResponse(BaseModel):
    success: bool
    message: str


# Schemas for caja operations
class CajaAbrirRequest(BaseModel):
    monto_apertura: Decimal = Field(..., ge=0, description="Monto inicial para abrir la caja")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones de apertura")


class CajaCerrarRequest(BaseModel):
    monto_declarado: Decimal = Field(..., ge=0, description="Monto contado por el cajero")
    detalle_denom: Optional[dict] = Field(None, description="Desglose por denominaciones")
    caja_destino_id: Optional[int] = Field(None, gt=0, description="ID de la caja destino para transferencia (cuenta receptora)")
    observaciones: Optional[str] = Field(None, max_length=500, description="Observaciones de cierre")


class CajaResumenResponse(BaseModel):
    sucursal_id: Optional[int]
    sucursal_nombre: Optional[str]
    total_cajas: int
    cajas_abiertas: int
    cajas_cerradas: int
    cajas_bloqueadas: int
    saldo_total: Decimal
    fecha_desde: Optional[date]
    fecha_hasta: Optional[date]


class CajaEstadoRequest(BaseModel):
    activa: bool = Field(..., description="Estado activo de la caja")


# ========================
# Schemas para Reportes de Cajas
# ========================

class ReporteCajasFiltros(BaseModel):
    """Filtros para el reporte de cajas"""
    # Rango de fechas (obligatorio)
    fecha_desde: date = Field(..., description="Fecha de inicio del reporte")
    fecha_hasta: date = Field(..., description="Fecha de fin del reporte")

    # Filtros opcionales
    sucursal_id: Optional[int] = Field(None, description="Filtrar por sucursal")
    caja_id: Optional[int] = Field(None, description="Filtrar por caja específica")
    tipo_movimiento: Optional[str] = Field(None, description="Tipo de movimiento: INGRESO, EGRESO")
    origen: Optional[str] = Field(None, description="Origen: VENTA, COMPRA, DEVOLUCION, AJUSTE, TRANSFERENCIA, OTROS")
    incluir_movimientos: bool = Field(True, description="Incluir detalles de movimientos")

    @validator("sucursal_id", "caja_id", pre=True)
    def validate_ids(cls, v):
        """Valida que los IDs sean mayores a 0 si se proporcionan"""
        # Si es None, retornar None
        if v is None:
            return None

        # Si es string vacío, convertir a None
        if v == '':
            return None

        # Si es string "null", convertir a None
        if isinstance(v, str) and v.lower() == 'null':
            return None

        # Intentar convertir a int y validar
        try:
            int_val = int(v)
            if int_val <= 0:
                raise ValueError("El ID debe ser mayor a 0")
            return int_val
        except (ValueError, TypeError) as e:
            raise ValueError(f"ID inválido: {v}")

        return v

    @validator("tipo_movimiento", "origen", pre=True)
    def validate_strings(cls, v):
        """Convierte strings vacíos y 'null' a None"""
        if v == '' or (isinstance(v, str) and v.lower() == 'null'):
            return None
        return v

    @validator("fecha_hasta")
    def validate_fecha_hasta(cls, v, values):
        """Valida que fecha_hasta sea posterior a fecha_desde"""
        if "fecha_desde" in values and v < values["fecha_desde"]:
            raise ValueError("fecha_hasta debe ser posterior o igual a fecha_desde")
        return v

    class Config:
        from_attributes = True


class MovimientoCajaReporteItem(BaseModel):
    """Item de movimiento para el reporte"""
    fecha_hora: datetime
    tipo: str  # INGRESO/EGRESO
    origen: str  # VENTA/DEVOLUCION/AJUSTE/OTROS
    concepto: str
    referencia: Optional[str]
    monto: Decimal
    usuario_nombre: Optional[str]
    recibo_num: Optional[int]

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


class ResumenOrigenItem(BaseModel):
    """Resumen por origen de movimiento"""
    origen: str
    total_ingresos: Decimal
    total_egresos: Decimal
    cantidad_movimientos: int

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class CajaReporteInfo(BaseModel):
    """Información de la caja para el reporte"""
    id: int
    codigo: str
    nombre: str
    sucursal_nombre: str
    estado: str
    saldo_inicial: Decimal
    saldo_actual: Decimal
    moneda: str

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class ReporteCajasEstadisticas(BaseModel):
    """Estadísticas del reporte de cajas"""
    total_ingresos: Decimal
    total_egresos: Decimal
    cantidad_ingresos: int
    cantidad_egresos: int
    saldo_inicial_periodo: Decimal
    saldo_final_periodo: Decimal
    diferencia: Decimal  # saldo_final - saldo_inicial
    resumen_por_origen: List[ResumenOrigenItem]
    fecha_generacion: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }


class ReporteCajasResponse(BaseModel):
    """Respuesta completa del reporte de cajas"""
    filtros_aplicados: ReporteCajasFiltros
    caja_info: Optional[CajaReporteInfo]  # None si es reporte de múltiples cajas
    estadisticas: ReporteCajasEstadisticas
    movimientos: Optional[List[MovimientoCajaReporteItem]]  # None si incluir_movimientos=False

    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: lambda v: float(v),
            datetime: lambda v: v.isoformat()
        }