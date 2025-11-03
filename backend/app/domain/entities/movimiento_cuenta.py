from dataclasses import dataclass
from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from enum import Enum

from app.domain.entities.base import BaseEntity


class TipoMovimientoCuentaEnum(str, Enum):
    DEPOSITO = "deposito"
    RETIRO = "retiro"
    TRANSFERENCIA_INTERNA = "transferencia_interna"
    CARGO = "cargo"
    ABONO = "abono"
    AJUSTE = "ajuste"


@dataclass
class MovimientoCuenta(BaseEntity):
    cuenta_id: int
    tipo: TipoMovimientoCuentaEnum
    monto: Decimal
    descripcion: str
    fecha_valor: date
    usuario_id: int
    referencia: Optional[str] = None
    cuenta_destino_id: Optional[int] = None  # For internal transfers
    
    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    
    def __post_init__(self):
        """Validate movement data"""
        if self.monto <= 0:
            raise ValueError("El monto debe ser mayor a 0")
        
        if len(self.descripcion.strip()) == 0:
            raise ValueError("La descripción es requerida")
        
        # For internal transfers, destination account is required and must be different
        if self.tipo == TipoMovimientoCuentaEnum.TRANSFERENCIA_INTERNA:
            if not self.cuenta_destino_id:
                raise ValueError("La cuenta destino es requerida para transferencias internas")
            if self.cuenta_destino_id == self.cuenta_id:
                raise ValueError("La cuenta destino debe ser diferente a la cuenta origen")
    
    @property
    def is_debit(self) -> bool:
        """Check if this movement is a debit (decreases balance)"""
        return self.tipo in [
            TipoMovimientoCuentaEnum.RETIRO,
            TipoMovimientoCuentaEnum.CARGO,
            TipoMovimientoCuentaEnum.TRANSFERENCIA_INTERNA
        ]
    
    @property
    def is_credit(self) -> bool:
        """Check if this movement is a credit (increases balance)"""
        return self.tipo in [
            TipoMovimientoCuentaEnum.DEPOSITO,
            TipoMovimientoCuentaEnum.ABONO
        ]
    
    @property
    def affects_balance(self) -> bool:
        """Check if this movement affects the account balance"""
        return self.tipo != TipoMovimientoCuentaEnum.AJUSTE  # Ajustes might have special handling