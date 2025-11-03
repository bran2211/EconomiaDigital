from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from app.domain.entities.base import BaseEntity


class TipoMovimientoEnum(str, Enum):
    INGRESO = "ingreso"
    EGRESO = "egreso"


class OrigenMovimientoEnum(str, Enum):
    VENTA = "venta"
    DEVOLUCION = "devolucion" 
    AJUSTE = "ajuste"
    OTROS = "otros"


@dataclass
class MovimientoCaja(BaseEntity):
    caja_id: int
    tipo: TipoMovimientoEnum
    monto: Decimal
    concepto: str
    usuario_id: int
    fecha_hora: datetime
    origen: OrigenMovimientoEnum
    referencia: Optional[str] = None
    recibo_num: Optional[int] = None
    
    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    
    def __post_init__(self):
        """Validate monto is > 0"""
        if self.monto <= 0:
            raise ValueError("El monto debe ser mayor a 0")
        
        if len(self.concepto.strip()) == 0:
            raise ValueError("El concepto es requerido")