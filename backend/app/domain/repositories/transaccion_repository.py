from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date
from decimal import Decimal

from app.domain.entities.transaccion import (
    Transaccion,
    TipoTransaccionEnum,
    EstadoTransaccionEnum,
    OrigenTransaccionEnum,
    ReferenciaEnum,
    MonedaEnum
)


class TransaccionRepository(ABC):
    """Repository interface para Transacciones"""

    @abstractmethod
    async def create(self, transaccion: Transaccion) -> Transaccion:
        """Crear nueva transacción"""
        pass

    @abstractmethod
    async def get_by_id(self, transaccion_id: int) -> Optional[Transaccion]:
        """Obtener transacción por ID con detalles"""
        pass

    @abstractmethod
    async def get_by_numero(self, numero_transaccion: str) -> Optional[Transaccion]:
        """Obtener transacción por número"""
        pass

    @abstractmethod
    async def update(self, transaccion: Transaccion) -> Transaccion:
        """Actualizar transacción (solo campos permitidos)"""
        pass

    @abstractmethod
    async def soft_delete(self, transaccion_id: int, deleted_by: int) -> bool:
        """Eliminación suave"""
        pass

    @abstractmethod
    async def restore(self, transaccion_id: int, restored_by: int) -> bool:
        """Restaurar transacción eliminada"""
        pass

    @abstractmethod
    async def exists_by_idempotency_key(self, idempotency_key: str) -> bool:
        """Verificar si existe transacción con la misma clave de idempotencia"""
        pass

    @abstractmethod
    async def get_by_idempotency_key(self, idempotency_key: str) -> Optional[Transaccion]:
        """Obtener transacción por clave de idempotencia"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None,
        order_by: str = "fecha",
        order_direction: str = "desc",
        include_deleted: bool = False
    ) -> Tuple[List[Transaccion], Dict[str, Any]]:
        """
        Obtener transacciones paginadas con filtros

        Returns:
            Tuple[List[Transaccion], pagination_info]
        """
        pass

    @abstractmethod
    async def confirmar(self, transaccion_id: int, confirmed_by: int) -> Transaccion:
        """
        Confirmar/Postear transacción:
        - Actualizar saldo de cajas
        - Generar movimientos de inventario
        - Todo en transacción atómica
        """
        pass

    @abstractmethod
    async def anular(self, transaccion_id: int, cancelled_by: int, motivo: str) -> Transaccion:
        """
        Anular transacción:
        - Generar contramovimientos si estaba confirmada
        - Cambiar estado a anulado
        """
        pass

    @abstractmethod
    async def get_saldo_caja(self, caja_id: int) -> Decimal:
        """Obtener saldo actual de una caja"""
        pass

    @abstractmethod
    async def verificar_caja_abierta(self, caja_id: int) -> bool:
        """Verificar si una caja está abierta"""
        pass

    @abstractmethod
    async def get_stock_producto(self, producto_id: int, bodega_id: Optional[int] = None) -> int:
        """Obtener stock disponible de un producto"""
        pass

    @abstractmethod
    async def generate_numero_transaccion(self, sucursal_id: int) -> str:
        """Generar número único de transacción: TRX-YYYYMMDD-####"""
        pass

    @abstractmethod
    async def get_by_filters(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipo: Optional[TipoTransaccionEnum] = None,
        estado: Optional[EstadoTransaccionEnum] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        cliente_id: Optional[int] = None,
        proveedor_id: Optional[int] = None,
        numero_transaccion: Optional[str] = None,
        referencia_tipo: Optional[ReferenciaEnum] = None,
        referencia_id: Optional[str] = None,
        moneda: Optional[MonedaEnum] = None,
        limit: int = 100
    ) -> List[Transaccion]:
        """Búsqueda avanzada con filtros múltiples"""
        pass

    @abstractmethod
    async def get_reportes_totales(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        grupo_por: str = "tipo"  # tipo, dia, semana, mes, caja
    ) -> List[Dict[str, Any]]:
        """Obtener totales para reportes"""
        pass

    @abstractmethod
    async def get_flujo_caja(
        self,
        caja_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """Obtener flujo de caja por periodo"""
        pass

    @abstractmethod
    async def validate_transferencia(
        self,
        caja_origen_id: int,
        caja_destino_id: int,
        monto: Decimal
    ) -> Dict[str, Any]:
        """
        Validar transferencia entre cajas:
        - Cajas diferentes
        - Cajas abiertas
        - Saldo suficiente en origen
        """
        pass

    @abstractmethod
    async def create_movimiento_caja(
        self,
        caja_id: int,
        tipo: str,  # INGRESO/EGRESO
        monto: Decimal,
        concepto: str,
        origen: str,
        referencia: str,
        usuario_id: int,
        recibo_num: Optional[int] = None
    ) -> int:
        """Crear movimiento en tabla movimientos_caja"""
        pass

    @abstractmethod
    async def create_movimiento_inventario(
        self,
        producto_id: int,
        tipo: str,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        bodega_origen_id: Optional[int],
        bodega_destino_id: Optional[int],
        usuario_id: int,
        observaciones: Optional[str] = None
    ) -> int:
        """Crear movimiento en tabla movimientos_inventario"""
        pass

    @abstractmethod
    async def increment_version(self, transaccion_id: int, current_version: int) -> bool:
        """Optimistic locking: incrementar versión si coincide"""
        pass