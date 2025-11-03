from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from decimal import Decimal

from app.domain.entities.cuenta_bancaria import CuentaBancaria, MonedaEnum, TipoCuentaEnum
from app.domain.repositories.base import BaseRepository


class CuentaBancariaRepository(BaseRepository[CuentaBancaria]):
    @abstractmethod
    async def get_by_numero_cuenta(self, banco: str, numero_cuenta: str, include_deleted: bool = False) -> Optional[CuentaBancaria]:
        """Get cuenta by banco and numero_cuenta"""
        pass

    @abstractmethod
    async def cuenta_exists(self, banco: str, numero_cuenta: str, exclude_id: Optional[int] = None) -> bool:
        """Check if cuenta exists"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        banco: Optional[str] = None,
        tipo: Optional[TipoCuentaEnum] = None,
        moneda: Optional[MonedaEnum] = None,
        sucursal_id: Optional[int] = None,
        activa: Optional[bool] = None,
        is_corporate: Optional[bool] = None,
        include_deleted: bool = False,
        order_by: str = "created_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated cuentas with filters"""
        pass

    @abstractmethod
    async def get_by_sucursal(self, sucursal_id: int, activa_only: bool = True) -> List[CuentaBancaria]:
        """Get cuentas by sucursal"""
        pass

    @abstractmethod
    async def get_corporate_accounts(self, activa_only: bool = True) -> List[CuentaBancaria]:
        """Get corporate accounts (sucursal_id is null)"""
        pass

    @abstractmethod
    async def get_by_banco(self, banco: str, activa_only: bool = True) -> List[CuentaBancaria]:
        """Get cuentas by banco"""
        pass

    @abstractmethod
    async def update_saldo(self, cuenta_id: int, nuevo_saldo: Decimal, updated_by: int) -> bool:
        """Update saldo_actual"""
        pass

    @abstractmethod
    async def soft_delete(self, cuenta_id: int, deleted_by: int) -> bool:
        """Soft delete cuenta"""
        pass

    @abstractmethod
    async def restore(self, cuenta_id: int) -> bool:
        """Restore soft deleted cuenta"""
        pass

    @abstractmethod
    async def activate_deactivate(self, cuenta_id: int, activa: bool, updated_by: int) -> bool:
        """Activate or deactivate cuenta"""
        pass

    @abstractmethod
    async def get_resumen_by_banco(self, banco: str) -> Dict[str, Any]:
        """Get resumen by banco"""
        pass

    @abstractmethod
    async def get_resumen_by_sucursal(self, sucursal_id: int) -> Dict[str, Any]:
        """Get resumen by sucursal"""
        pass

    @abstractmethod
    async def get_resumen_general(self) -> Dict[str, Any]:
        """Get resumen general de cuentas"""
        pass

    @abstractmethod
    async def get_distinct_bancos(self) -> List[str]:
        """Get list of distinct bancos"""
        pass