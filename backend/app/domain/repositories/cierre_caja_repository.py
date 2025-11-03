from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date

from app.domain.entities.cierre_caja import CierreCaja
from app.domain.repositories.base import BaseRepository


class CierreCajaRepository(BaseRepository[CierreCaja]):
    @abstractmethod
    async def get_by_caja_id(self, caja_id: int, limit: int = 10) -> List[CierreCaja]:
        """Get cierres by caja_id, ordered by fecha_hora desc"""
        pass

    @abstractmethod
    async def get_last_cierre(self, caja_id: int) -> Optional[CierreCaja]:
        """Get last cierre for caja"""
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
        con_diferencia: Optional[bool] = None,  # Filter cierres with differences
        order_by: str = "fecha_hora",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated cierres with filters"""
        pass

    @abstractmethod
    async def get_cierres_by_usuario(self, usuario_id: int, limit: int = 10) -> List[CierreCaja]:
        """Get recent cierres by usuario"""
        pass

    @abstractmethod
    async def get_cierres_by_date_range(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> List[CierreCaja]:
        """Get cierres by date range"""
        pass

    @abstractmethod
    async def get_cierres_with_differences(
        self,
        sucursal_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[CierreCaja]:
        """Get cierres with differences (sobrantes/faltantes)"""
        pass

    @abstractmethod
    async def get_resumen_diferencias(
        self,
        sucursal_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Get summary of differences by date range"""
        pass