from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any

from app.domain.entities.base import BaseEntity


@dataclass
class CierreCaja(BaseEntity):
    caja_id: int
    usuario_id: int
    monto_teorico: Decimal
    monto_declarado: Decimal
    diferencia: Decimal
    fecha_hora: datetime
    detalle_denom: Optional[Dict[str, Any]] = None
    observaciones: Optional[str] = None
    
    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    
    def __post_init__(self):
        """Calculate difference and validate amounts"""
        if self.monto_teorico < 0:
            raise ValueError("El monto teórico no puede ser negativo")
        if self.monto_declarado < 0:
            raise ValueError("El monto declarado no puede ser negativo")
        
        # Calculate difference: declared - theoretical
        self.diferencia = self.monto_declarado - self.monto_teorico
    
    @property
    def has_difference(self) -> bool:
        """Check if there's a difference between theoretical and declared amounts"""
        return abs(self.diferencia) > Decimal('0.01')  # Consider differences > 1 cent
    
    @property
    def difference_type(self) -> str:
        """Get type of difference"""
        if self.diferencia > 0:
            return "sobrante"
        elif self.diferencia < 0:
            return "faltante"
        else:
            return "exacto"