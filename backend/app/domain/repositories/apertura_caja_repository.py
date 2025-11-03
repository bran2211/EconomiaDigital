from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date

from app.domain.entities.apertura_caja import AperturaCaja
from app.domain.repositories.base import BaseRepository


class AperturaCajaRepository(BaseRepository[AperturaCaja]):
    @abstractmethod
    async def get_by_caja_id(self, caja_id: int, limit: int = 10) -> List[AperturaCaja]:
        """Get aperturas by caja_id, ordered by fecha_hora desc"""
        pass

    @abstractmethod
    async def get_current_apertura(self, caja_id: int) -> Optional[AperturaCaja]:
        """Get current active apertura for caja (if caja is open)"""
        pass

    @abstractmethod
    async def has_active_apertura(self, caja_id: int) -> bool:
        """Check if caja has an active apertura (caja is open)"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        caja_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        usuario_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        order_by: str = "fecha_hora",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated aperturas with filters"""
        pass

    @abstractmethod
    async def get_aperturas_by_usuario(self, usuario_id: int, limit: int = 10) -> List[AperturaCaja]:
        """Get recent aperturas by usuario"""
        pass

    @abstractmethod
    async def get_aperturas_by_date_range(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> List[AperturaCaja]:
        """Get aperturas by date range"""
        pass