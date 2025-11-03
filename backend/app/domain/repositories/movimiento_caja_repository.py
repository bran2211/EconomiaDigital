from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from decimal import Decimal

from app.domain.entities.movimiento_caja import MovimientoCaja, TipoMovimientoEnum, OrigenMovimientoEnum
from app.domain.repositories.base import BaseRepository


class MovimientoCajaRepository(BaseRepository[MovimientoCaja]):
    @abstractmethod
    async def get_by_caja_id(
        self,
        caja_id: int,
        limit: int = 50,
        offset: int = 0,
        tipo: Optional[TipoMovimientoEnum] = None
    ) -> List[MovimientoCaja]:
        """Get movements by caja_id"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        caja_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        tipo: Optional[TipoMovimientoEnum] = None,
        origen: Optional[OrigenMovimientoEnum] = None,
        usuario_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        monto_min: Optional[Decimal] = None,
        monto_max: Optional[Decimal] = None,
        order_by: str = "fecha_hora",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated movements with filters"""
        pass

    @abstractmethod
    async def get_movements_by_date_range(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        caja_id: Optional[int] = None,
        tipo: Optional[TipoMovimientoEnum] = None
    ) -> List[MovimientoCaja]:
        """Get movements by date range"""
        pass

    @abstractmethod
    async def get_saldo_by_caja(self, caja_id: int) -> Decimal:
        """Calculate current saldo for caja based on movements"""
        pass

    @abstractmethod
    async def get_resumen_by_caja(
        self,
        caja_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Get resumen (ingresos, egresos, neto) for caja"""
        pass

    @abstractmethod
    async def get_movements_by_recibo(self, caja_id: int, recibo_num: int) -> List[MovimientoCaja]:
        """Get movements by recibo number"""
        pass

    @abstractmethod
    async def get_next_recibo_number(self, caja_id: int) -> int:
        """Get next recibo number for caja"""
        pass

    @abstractmethod
    async def get_movimientos_by_referencia(self, referencia: str) -> List[MovimientoCaja]:
        """Get movements by referencia"""
        pass