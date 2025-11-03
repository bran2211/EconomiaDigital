from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from decimal import Decimal

from app.domain.entities.movimiento_inventario import MovimientoInventario, TipoMovimientoInventario
from app.domain.repositories.base import BaseRepository


class MovimientoInventarioRepository(BaseRepository[MovimientoInventario]):
    """
    Repositorio interface para MovimientoInventario (Kardex).

    Define operaciones para consultar y crear movimientos de inventario,
    calcular saldos y generar reportes de kardex por producto.
    """

    # ========================
    # Operaciones básicas CRUD
    # ========================

    @abstractmethod
    async def get_by_producto_id(
        self,
        producto_id: int,
        page: int = 1,
        limit: int = 50,
        # Filtros
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[TipoMovimientoInventario]] = None,
        # Ordenamiento
        order_by: str = "fecha",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """
        Obtiene movimientos de inventario paginados para un producto específico.

        Filtros soportados:
        - bodega_id: Filtrar por bodega origen/destino
        - fecha_desde, fecha_hasta: Rango de fechas
        - tipos: Lista de tipos de movimiento

        Retorna dict con: items, page, limit, total, pages, has_next, has_prev
        """
        pass

    @abstractmethod
    async def get_kardex_producto(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[TipoMovimientoInventario]] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """
        Obtiene el kardex completo de un producto con saldos calculados.

        Retorna:
        {
            "items": [
                {
                    "fecha": "2024-01-15",
                    "tipo": "SALIDA",
                    "doc_tipo": "VENTA",
                    "doc_ref": "VT-001",
                    "bodega": "Bodega Principal",
                    "in": 0,
                    "out": 2,
                    "saldo": 18,
                    "costo_unitario": 25.50,
                    "valor_total": 51.00,
                    "observaciones": "Venta a cliente"
                }
            ],
            "totales": {
                "entradas": 25,
                "salidas": 12,
                "ajustes": -1,
                "saldo_inicial": 10,
                "saldo_final": 22
            },
            "pagination": {...}
        }
        """
        pass

    # =============================
    # Operaciones de cálculo
    # =============================

    @abstractmethod
    async def calcular_saldo_actual(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        hasta_fecha: Optional[datetime] = None
    ) -> int:
        """
        Calcula el saldo actual de un producto en una bodega específica.

        Args:
            producto_id: ID del producto
            bodega_id: ID de la bodega (None para todas las bodegas)
            hasta_fecha: Fecha límite para el cálculo (None para actual)
        """
        pass

    @abstractmethod
    async def calcular_totales_movimientos(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[TipoMovimientoInventario]] = None
    ) -> Dict[str, Any]:
        """
        Calcula totales de entradas, salidas y ajustes para un producto.

        Retorna:
        {
            "entradas": 125,
            "salidas": 89,
            "ajustes": -2,
            "saldo_inicial": 45,
            "saldo_final": 79,
            "valor_entradas": 3125.50,
            "valor_salidas": 2234.75,
            "costo_promedio": 25.23
        }
        """
        pass

    @abstractmethod
    async def get_saldo_inicial(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None
    ) -> int:
        """
        Obtiene el saldo inicial para el período especificado.

        Si no hay fecha_desde, retorna 0.
        Si hay fecha_desde, calcula el saldo hasta el día anterior.
        """
        pass

    # =============================
    # Operaciones de registro
    # =============================

    @abstractmethod
    async def registrar_entrada(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        usuario_id: int,
        bodega_destino_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """Registra una entrada de inventario"""
        pass

    @abstractmethod
    async def registrar_salida(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        usuario_id: int,
        bodega_origen_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """Registra una salida de inventario"""
        pass

    @abstractmethod
    async def registrar_ajuste(
        self,
        producto_id: int,
        cantidad_ajuste: int,  # Positivo o negativo
        costo_unitario: Decimal,
        doc_ref: str,
        usuario_id: int,
        bodega_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """Registra un ajuste de inventario (positivo o negativo)"""
        pass

    @abstractmethod
    async def registrar_transferencia(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_ref: str,
        usuario_id: int,
        bodega_origen_id: int,
        bodega_destino_id: int,
        observaciones: Optional[str] = None
    ) -> List[MovimientoInventario]:
        """
        Registra una transferencia entre bodegas.

        Crea dos movimientos:
        1. Salida de bodega origen
        2. Entrada a bodega destino

        Retorna lista con ambos movimientos.
        """
        pass

    # =============================
    # Consultas especializadas
    # =============================

    @abstractmethod
    async def get_ultimos_movimientos(
        self,
        limite: int = 10,
        producto_id: Optional[int] = None,
        bodega_id: Optional[int] = None
    ) -> List[MovimientoInventario]:
        """Obtiene los últimos movimientos registrados"""
        pass

    @abstractmethod
    async def get_movimientos_por_documento(
        self,
        doc_tipo: str,
        doc_ref: str
    ) -> List[MovimientoInventario]:
        """Obtiene todos los movimientos asociados a un documento específico"""
        pass

    @abstractmethod
    async def get_productos_con_movimientos(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        bodega_id: Optional[int] = None
    ) -> List[int]:
        """Obtiene IDs de productos que tuvieron movimientos en el período"""
        pass

    # =============================
    # Validaciones
    # =============================

    @abstractmethod
    async def verificar_stock_disponible(
        self,
        producto_id: int,
        cantidad_requerida: int,
        bodega_id: Optional[int] = None
    ) -> bool:
        """Verifica si hay stock suficiente para una operación de salida"""
        pass

    @abstractmethod
    async def exists_producto(self, producto_id: int) -> bool:
        """Verifica si existe el producto"""
        pass

    @abstractmethod
    async def exists_bodega(self, bodega_id: int) -> bool:
        """Verifica si existe la bodega"""
        pass