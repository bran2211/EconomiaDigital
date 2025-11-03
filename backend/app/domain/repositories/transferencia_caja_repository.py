from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date

from app.domain.entities.transferencia_caja import TransferenciaCaja
from app.domain.repositories.base import BaseRepository


class TransferenciaCajaRepository(BaseRepository[TransferenciaCaja]):
    @abstractmethod
    async def get_by_caja_origen(self, caja_origen_id: int, limit: int = 10) -> List[TransferenciaCaja]:
        """Get transferencias where caja is origen"""
        pass

    @abstractmethod
    async def get_by_caja_destino(self, caja_destino_id: int, limit: int = 10) -> List[TransferenciaCaja]:
        """Get transferencias where caja is destino"""
        pass

    @abstractmethod
    async def get_by_caja(self, caja_id: int, limit: int = 10) -> List[TransferenciaCaja]:
        """Get transferencias where caja is either origen or destino"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        caja_origen_id: Optional[int] = None,
        caja_destino_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        usuario_id: Optional[int] = None,
        inter_sucursal: Optional[bool] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        order_by: str = "fecha_hora",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated transferencias with filters"""
        pass

    @abstractmethod
    async def get_transferencias_by_usuario(self, usuario_id: int, limit: int = 10) -> List[TransferenciaCaja]:
        """Get recent transferencias by usuario"""
        pass

    @abstractmethod
    async def get_transferencias_by_date_range(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        inter_sucursal: Optional[bool] = None
    ) -> List[TransferenciaCaja]:
        """Get transferencias by date range"""
        pass

    @abstractmethod
    async def get_inter_branch_transfers(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[TransferenciaCaja]:
        """Get inter-branch transfers"""
        pass

    @abstractmethod
    async def get_resumen_transferencias(
        self,
        sucursal_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Get resumen of transfers by sucursal and date range"""
        pass