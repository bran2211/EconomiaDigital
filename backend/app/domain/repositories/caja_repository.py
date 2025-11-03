from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from decimal import Decimal

from app.domain.entities.caja import Caja, EstadoCajaEnum, MonedaEnum
from app.domain.repositories.base import BaseRepository


class CajaRepository(BaseRepository[Caja]):
    @abstractmethod
    async def get_by_codigo(self, codigo: str, sucursal_id: int, include_deleted: bool = False) -> Optional[Caja]:
        """Obtener caja por código y sucursal_id"""
        pass

    @abstractmethod
    async def codigo_exists(self, codigo: str, sucursal_id: int, exclude_id: Optional[int] = None) -> bool:
        """Verificar si el código existe en la sucursal dada"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        estado: Optional[EstadoCajaEnum] = None,
        moneda: Optional[MonedaEnum] = None,
        activa: Optional[bool] = None,
        include_deleted: bool = False,
        order_by: str = "created_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Obtener cajas paginadas con filtros"""
        pass

    @abstractmethod
    async def get_by_sucursal(self, sucursal_id: int, activa_only: bool = True) -> List[Caja]:
        """Obtener cajas por sucursal"""
        pass

    @abstractmethod
    async def get_open_cajas(self, sucursal_id: Optional[int] = None) -> List[Caja]:
        """Obtener cajas con estado=abierta"""
        pass

    @abstractmethod
    async def get_cajas_by_estado(self, estado: EstadoCajaEnum) -> List[Caja]:
        """Obtener cajas por estado"""
        pass

    @abstractmethod
    async def update_estado(self, caja_id: int, estado: EstadoCajaEnum, updated_by: int) -> bool:
        """Actualizar estado de la caja"""
        pass

    @abstractmethod
    async def update_saldo(self, caja_id: int, nuevo_saldo: Decimal, updated_by: int) -> bool:
        """Actualizar saldo_actual"""
        pass

    @abstractmethod
    async def increment_correlativo(self, caja_id: int) -> int:
        """Incrementar y retornar correlativo_recibo"""
        pass

    @abstractmethod
    async def soft_delete(self, caja_id: int, deleted_by: int) -> bool:
        """Eliminación suave de caja"""
        pass

    @abstractmethod
    async def restore(self, caja_id: int) -> bool:
        """Restaurar caja eliminada de forma suave"""
        pass

    @abstractmethod
    async def activate_deactivate(self, caja_id: int, activa: bool, updated_by: int) -> bool:
        """Activar o desactivar caja"""
        pass

    @abstractmethod
    async def get_resumen_by_sucursal(
        self,
        sucursal_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Obtener resumen de cajas por sucursal y rango de fechas"""
        pass

    @abstractmethod
    async def get_resumen_general(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Obtener resumen general de cajas"""
        pass

    @abstractmethod
    async def get_by_usuario_id(self, usuario_id: int) -> Optional[Caja]:
        """Obtener caja activa por usuario_id (para cuentas de usuario)"""
        pass

    @abstractmethod
    async def usuario_tiene_caja_activa(self, usuario_id: int, exclude_caja_id: Optional[int] = None) -> bool:
        """Verificar si un usuario tiene una caja activa (excluye opcionalmente una caja específica)"""
        pass

    # =============================
    # Métodos de Kardex de Caja
    # =============================

    @abstractmethod
    async def get_kardex_movimientos(
        self,
        caja_id: int,
        page: int = 1,
        page_size: int = 50,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipo_movimiento: Optional[str] = None,  # INGRESO/EGRESO
        origen: Optional[str] = None,  # VENTA/DEVOLUCION/AJUSTE/OTROS
        usuario_id: Optional[int] = None,
        buscar: Optional[str] = None,
        solo_efectivo: bool = False
    ) -> Dict[str, Any]:
        """
        Obtiene el kardex de movimientos de una caja con saldo acumulado.

        Retorna:
        {
            "movimientos": [
                {
                    "fecha_hora": "2024-01-15T10:30:00",
                    "referencia": "VT-001",
                    "tipo": "INGRESO",
                    "origen": "VENTA",
                    "concepto": "Venta de productos",
                    "monto_mas": 150.00,
                    "monto_menos": 0.00,
                    "saldo": 1150.00,
                    "usuario": "Juan Pérez",
                    "recibo_num": 45
                }
            ],
            "totales": {
                "ingresos": 1500.00,
                "egresos": 350.00,
                "saldo_inicial": 1000.00,
                "saldo_final": 2150.00
            },
            "pagination": {...}
        }
        """
        pass

    @abstractmethod
    async def get_resumen_por_origen(
        self,
        caja_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Obtiene resumen de movimientos agrupados por origen (método de pago).

        Retorna:
        [
            {"origen": "VENTA", "total": 1200.50, "cantidad": 15},
            {"origen": "AJUSTE", "total": -50.00, "cantidad": 2},
            ...
        ]
        """
        pass

    @abstractmethod
    async def calcular_saldo_caja(
        self,
        caja_id: int,
        hasta_fecha: Optional[datetime] = None
    ) -> Decimal:
        """
        Calcula el saldo actual de una caja hasta una fecha específica.
        Incluye: saldo_inicial + ingresos - egresos
        """
        pass

    @abstractmethod
    async def get_apertura_actual(self, caja_id: int) -> Optional[Dict[str, Any]]:
        """
        Obtiene información de la apertura actual de la caja (si está abierta).

        Retorna:
        {
            "apertura_id": 123,
            "fecha_apertura": "2024-01-15T08:00:00",
            "monto_apertura": 1000.00,
            "usuario_apertura": "Juan Pérez"
        }
        """
        pass

    @abstractmethod
    async def get_movimientos_turno_actual(
        self,
        caja_id: int,
        fecha_apertura: datetime
    ) -> List[Dict[str, Any]]:
        """
        Obtiene todos los movimientos del turno actual (desde la apertura).
        """
        pass

    @abstractmethod
    async def generar_reporte_cajas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        tipo_movimiento: Optional[str] = None,
        origen: Optional[str] = None,
        incluir_movimientos: bool = True
    ) -> Dict[str, Any]:
        """
        Genera un reporte de cajas con movimientos y estadísticas.

        Returns:
        {
            "caja_info": {...},  # Info de la caja si caja_id está especificado
            "estadisticas": {
                "total_ingresos": Decimal,
                "total_egresos": Decimal,
                "cantidad_ingresos": int,
                "cantidad_egresos": int,
                "saldo_inicial_periodo": Decimal,
                "saldo_final_periodo": Decimal,
                "diferencia": Decimal,
                "resumen_por_origen": [...]
            },
            "movimientos": [...]  # Si incluir_movimientos=True
        }
        """
        pass