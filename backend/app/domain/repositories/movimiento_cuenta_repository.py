from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from decimal import Decimal

from app.domain.entities.movimiento_cuenta import MovimientoCuenta, TipoMovimientoCuentaEnum
from app.domain.repositories.base import BaseRepository


class MovimientoCuentaRepository(BaseRepository[MovimientoCuenta]):
    @abstractmethod
    async def get_by_cuenta_id(
        self,
        cuenta_id: int,
        limit: int = 50,
        offset: int = 0,
        tipo: Optional[TipoMovimientoCuentaEnum] = None
    ) -> List[MovimientoCuenta]:
        """Get movements by cuenta_id"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        cuenta_id: Optional[int] = None,
        banco: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        tipo: Optional[TipoMovimientoCuentaEnum] = None,
        usuario_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        monto_min: Optional[Decimal] = None,
        monto_max: Optional[Decimal] = None,
        referencia: Optional[str] = None,
        order_by: str = "fecha_valor",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated movements with filters"""
        pass

    @abstractmethod
    async def get_movements_by_date_range(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        cuenta_id: Optional[int] = None,
        tipo: Optional[TipoMovimientoCuentaEnum] = None
    ) -> List[MovimientoCuenta]:
        """Get movements by date range"""
        pass

    @abstractmethod
    async def get_saldo_by_cuenta(self, cuenta_id: int) -> Decimal:
        """Calculate current saldo for cuenta based on movements"""
        pass

    @abstractmethod
    async def get_resumen_by_cuenta(
        self,
        cuenta_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Get resumen (depositos, retiros, saldo) for cuenta"""
        pass

    @abstractmethod
    async def get_movements_by_referencia(self, referencia: str) -> List[MovimientoCuenta]:
        """Get movements by referencia"""
        pass

    @abstractmethod
    async def get_transferencias_internas(
        self,
        cuenta_origen_id: Optional[int] = None,
        cuenta_destino_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[MovimientoCuenta]:
        """Get internal transfers"""
        pass

    @abstractmethod
    async def get_last_n_movements(self, cuenta_id: int, n: int = 10) -> List[MovimientoCuenta]:
        """Get last N movements for cuenta"""
        pass

    @abstractmethod
    async def get_estado_cuenta(self, cuenta_id: int, n_movements: int = 10) -> Dict[str, Any]:
        """Get account statement (saldo + last movements)"""
        pass