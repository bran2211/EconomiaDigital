from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from app.domain.entities.base import BaseEntity


class MonedaEnum(str, Enum):
    GTQ = "GTQ"
    USD = "USD"


class TipoCuentaEnum(str, Enum):
    MONETARIA = "monetaria"
    AHORRO = "ahorro"
    CHEQUES = "cheques"


@dataclass
class CuentaBancaria(BaseEntity):
    banco: str
    numero_cuenta: str
    tipo: TipoCuentaEnum
    titular: str
    moneda: MonedaEnum = MonedaEnum.GTQ
    sucursal_id: Optional[int] = None  # Optional for corporate accounts
    saldo_actual: Decimal = Decimal('0.00')  # Read-only, updated by movements
    activa: bool = True
    observaciones: Optional[str] = None
    
    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None

    @property
    def is_deleted(self) -> bool:
        """Check if account is soft deleted"""
        return self.deleted_at is not None
    
    @property
    def is_corporate(self) -> bool:
        """Check if this is a corporate account (no specific branch)"""
        return self.sucursal_id is None
    
    @property
    def account_identifier(self) -> str:
        """Get unique account identifier"""
        return f"{self.banco}-{self.numero_cuenta}"
    
    def __post_init__(self):
        """Validate account data"""
        if len(self.banco.strip()) == 0:
            raise ValueError("El banco es requerido")
        
        if len(self.numero_cuenta.strip()) == 0:
            raise ValueError("El número de cuenta es requerido")
        
        if len(self.titular.strip()) == 0:
            raise ValueError("El titular es requerido")