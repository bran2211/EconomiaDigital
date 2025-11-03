from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

from app.domain.entities.base import BaseEntity


@dataclass
class TransferenciaCaja(BaseEntity):
    caja_origen_id: int
    caja_destino_id: int
    monto: Decimal
    usuario_id: int
    fecha_hora: datetime
    inter_sucursal: bool = False
    observaciones: Optional[str] = None
    
    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    
    def __post_init__(self):
        """Validate transfer data"""
        if self.monto <= 0:
            raise ValueError("El monto debe ser mayor a 0")
        
        if self.caja_origen_id == self.caja_destino_id:
            raise ValueError("La caja origen debe ser diferente a la caja destino")
    
    @property
    def is_inter_branch(self) -> bool:
        """Check if this is an inter-branch transfer"""
        return self.inter_sucursal