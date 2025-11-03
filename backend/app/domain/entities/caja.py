from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from app.domain.entities.base import BaseEntity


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


@dataclass
class Caja(BaseEntity):
    # Required fields
    codigo: str = ""
    nombre: str = ""
    sucursal_id: int = 0

    # Optional fields (with defaults)
    usuario_id: Optional[int] = None  # Para uso como cuenta de usuario
    moneda: MonedaEnum = MonedaEnum.GTQ
    tipo_caja: TipoCajaEnum = TipoCajaEnum.OPERATIVA
    saldo_inicial: Decimal = Decimal('0.00')
    saldo_actual: Decimal = Decimal('0.00')
    limite_efectivo: Optional[Decimal] = None
    estado: EstadoCajaEnum = EstadoCajaEnum.CERRADA
    correlativo_recibo: int = 1
    activa: bool = True
    observaciones: Optional[str] = None
    
    # Auditoría (with defaults)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None

    @property
    def is_deleted(self) -> bool:
        """Verificar si la caja está eliminada (soft delete)"""
        return self.deleted_at is not None
    
    @property
    def can_be_deleted(self) -> bool:
        """Verificar si la caja puede ser eliminada/desactivada"""
        return self.estado == EstadoCajaEnum.CERRADA
    
    @property
    def can_operate(self) -> bool:
        """Verificar si la caja puede realizar operaciones"""
        return (self.activa and
                self.estado == EstadoCajaEnum.ABIERTA and
                not self.is_deleted)
    
    def validate_codigo_format(self) -> bool:
        """Validar formato del código: solo letras mayúsculas, números, _ y -"""
        import re
        pattern = r'^[A-Z0-9_-]+$'
        return bool(re.match(pattern, self.codigo))