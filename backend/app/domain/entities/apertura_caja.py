from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

from app.domain.entities.base import BaseEntity


@dataclass
class AperturaCaja(BaseEntity):
    caja_id: int
    usuario_id: int
    monto_apertura: Decimal
    fecha_hora: datetime
    observaciones: Optional[str] = None
    
    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    
    def __post_init__(self):
        """Validate monto_apertura is >= 0"""
        if self.monto_apertura < 0:
            raise ValueError("El monto de apertura debe ser mayor o igual a 0")