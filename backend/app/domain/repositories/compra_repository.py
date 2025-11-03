from abc import abstractmethod
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, date

from app.domain.entities.compra import Compra, DetalleCompra, EstadoCompraEnum, TipoCompraEnum
from app.domain.repositories.base import BaseRepository


class CompraRepository(BaseRepository[Compra]):
    """
    Interface del repositorio para Compra.

    Define las operaciones específicas para la gestión de compras,
    incluyendo búsquedas, filtros, cambios de estado, validaciones
    de proveedor, procesamiento de inventario y caja.
    """

    # ========================
    # Operaciones básicas heredadas de BaseRepository
    # ========================
    # get_by_id, create, update, delete (soft), get_all ya están definidas

    # ========================
    # Búsquedas específicas
    # ========================

    @abstractmethod
    async def get_by_numero_compra(self, numero_compra: str) -> Optional[Compra]:
        """Busca una compra por su número único"""
        pass

    @abstractmethod
    async def get_with_detalles(self, compra_id: int) -> Optional[Compra]:
        """Obtiene una compra con todos sus detalles cargados"""
        pass

    @abstractmethod
    async def get_by_id_include_deleted(self, compra_id: int) -> Optional[Compra]:
        """Busca una compra por ID incluyendo las eliminadas (para restore)"""
        pass

    # ========================
    # Generación de número único
    # ========================

    @abstractmethod
    async def generate_numero_compra(self, fecha_compra: Optional[datetime] = None) -> str:
        """
        Genera un número único para la compra en formato YYYYMM0000000001.

        Args:
            fecha_compra: Fecha base para generar el número (default: hoy)

        Returns:
            Número de compra único (ej: "20250100000001")
        """
        pass

    @abstractmethod
    async def get_next_correlativo(self, year: int, month: int) -> int:
        """
        Obtiene el siguiente correlativo para el año/mes dado.
        Debe ser thread-safe para evitar duplicados en concurrencia.
        """
        pass

    # ========================
    # Validaciones de existencia
    # ========================

    @abstractmethod
    async def exists_by_numero_compra(self, numero_compra: str) -> bool:
        """Verifica si existe una compra con el número dado"""
        pass

    @abstractmethod
    async def validate_proveedor_exists_and_active(self, proveedor_id: int) -> bool:
        """Valida que el proveedor exista y esté activo"""
        pass

    @abstractmethod
    async def validate_comprador_exists_and_active(self, comprador_id: int) -> bool:
        """Valida que el comprador (usuario) exista y esté activo"""
        pass

    @abstractmethod
    async def validate_sucursal_exists_and_active(self, sucursal_id: int) -> bool:
        """Valida que la sucursal exista y esté activa"""
        pass

    @abstractmethod
    async def validate_caja_exists_and_can_operate(self, caja_id: int) -> bool:
        """Valida que la caja exista y pueda realizar operaciones"""
        pass

    # ========================
    # Consultas paginadas con filtros
    # ========================

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        estado: Optional[EstadoCompraEnum] = None,
        tipo_compra: Optional[TipoCompraEnum] = None,
        proveedor_id: Optional[int] = None,
        comprador_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        total_min: Optional[Decimal] = None,
        total_max: Optional[Decimal] = None,
        procesado_inventario: Optional[bool] = None,
        procesado_caja: Optional[bool] = None,
        sort_by: str = "fecha_compra",
        order: str = "desc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """
        Obtiene compras paginadas con filtros opcionales.

        Args:
            page: Número de página (1-based)
            limit: Elementos por página
            search: Búsqueda en numero_compra, observaciones, nombre_proveedor
            estado: Filtrar por estado específico
            tipo_compra: Filtrar por tipo de compra
            proveedor_id: Filtrar por proveedor específico
            comprador_id: Filtrar por comprador específico
            sucursal_id: Filtrar por sucursal específica
            caja_id: Filtrar por caja específica
            fecha_desde: Fecha desde (inclusive)
            fecha_hasta: Fecha hasta (inclusive)
            total_min: Total mínimo
            total_max: Total máximo
            procesado_inventario: Filtrar por procesamiento de inventario
            procesado_caja: Filtrar por procesamiento de caja
            sort_by: Campo de ordenamiento
            order: Dirección del ordenamiento (asc/desc)
            include_deleted: Incluir registros eliminados

        Returns:
            Dict con: items, total, page, limit, pages, has_next, has_prev
        """
        pass

    # ========================
    # Consultas por estado
    # ========================

    @abstractmethod
    async def get_by_estado(
        self,
        estado: EstadoCompraEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene compras filtradas por estado específico"""
        pass

    @abstractmethod
    async def get_pendientes_validacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene compras en estado CREADO pendientes de validación"""
        pass

    @abstractmethod
    async def get_pendientes_autorizacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene compras en estado VALIDADO pendientes de autorización"""
        pass

    @abstractmethod
    async def get_pendientes_inventario(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene compras validadas que no han procesado inventario"""
        pass

    @abstractmethod
    async def get_pendientes_caja(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene compras autorizadas que no han procesado caja"""
        pass

    # ========================
    # Operaciones de cambio de estado
    # ========================

    @abstractmethod
    async def cambiar_estado(
        self,
        compra_id: int,
        nuevo_estado: EstadoCompraEnum,
        updated_by: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> bool:
        """
        Cambia el estado de una compra validando las transiciones permitidas.

        Args:
            compra_id: ID de la compra
            nuevo_estado: Nuevo estado a asignar
            updated_by: Usuario que realiza el cambio
            observaciones: Observaciones adicionales del cambio

        Returns:
            True si el cambio fue exitoso, False si no se pudo realizar
        """
        pass

    @abstractmethod
    async def validar_compra(self, compra_id: int, validado_por: Optional[int] = None) -> bool:
        """Cambia el estado a VALIDADO y procesa inventario"""
        pass

    @abstractmethod
    async def autorizar_compra(self, compra_id: int, autorizado_por: Optional[int] = None) -> bool:
        """Cambia el estado a AUTORIZADO y procesa caja"""
        pass

    @abstractmethod
    async def anular_compra(
        self,
        compra_id: int,
        anulado_por: Optional[int] = None,
        motivo: Optional[str] = None
    ) -> bool:
        """Anula una compra y revierte inventario/caja si es necesario"""
        pass

    # ========================
    # Procesamiento de inventario y caja
    # ========================

    @abstractmethod
    async def marcar_inventario_procesado(self, compra_id: int) -> bool:
        """Marca el inventario como procesado (entrada de productos)"""
        pass

    @abstractmethod
    async def marcar_caja_procesada(self, compra_id: int) -> bool:
        """Marca la caja como procesada (salida de efectivo)"""
        pass

    @abstractmethod
    async def reversar_inventario(self, compra_id: int) -> bool:
        """Revierte el procesamiento de inventario"""
        pass

    @abstractmethod
    async def reversar_caja(self, compra_id: int) -> bool:
        """Revierte el procesamiento de caja"""
        pass

    # ========================
    # Reportes y estadísticas
    # ========================

    @abstractmethod
    async def get_compras_por_periodo(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        comprador_id: Optional[int] = None,
        estado: Optional[EstadoCompraEnum] = None
    ) -> List[Compra]:
        """Obtiene compras por período específico"""
        pass

    @abstractmethod
    async def get_estadisticas_compras(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Obtiene estadísticas de compras para un período.

        Returns:
            Dict con: total_compras, monto_total, promedio_compra,
                     compras_por_estado, compras_por_tipo, etc.
        """
        pass

    @abstractmethod
    async def get_top_productos_comprados(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos más comprados en un período"""
        pass

    @abstractmethod
    async def get_top_proveedores(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los proveedores con más compras en un período"""
        pass

    # ========================
    # Búsqueda avanzada
    # ========================

    @abstractmethod
    async def search_compras(
        self,
        search_term: str,
        search_fields: List[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Búsqueda avanzada de compras.

        Args:
            search_term: Término de búsqueda
            search_fields: Campos específicos donde buscar
                          (default: numero_compra, proveedor_nombre, observaciones)
            page: Página de resultados
            limit: Límite por página

        Returns:
            Dict con resultados paginados
        """
        pass


class DetalleCompraRepository(BaseRepository[DetalleCompra]):
    """
    Interface del repositorio para DetalleCompra.

    Define las operaciones específicas para la gestión de detalles de compra,
    incluyendo cálculos automáticos y validaciones de producto.
    """

    # ========================
    # Operaciones básicas heredadas de BaseRepository
    # ========================
    # get_by_id, create, update, delete, get_all ya están definidas

    # ========================
    # Búsquedas específicas
    # ========================

    @abstractmethod
    async def get_by_compra_id(self, compra_id: int) -> List[DetalleCompra]:
        """Obtiene todos los detalles de una compra específica"""
        pass

    @abstractmethod
    async def get_by_producto_id(
        self,
        producto_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[DetalleCompra]:
        """Obtiene todos los detalles que incluyen un producto específico"""
        pass

    # ========================
    # Validaciones
    # ========================

    @abstractmethod
    async def validate_producto_exists_and_active(self, producto_id: int) -> bool:
        """Valida que el producto exista y esté activo"""
        pass

    @abstractmethod
    async def get_costo_actual_producto(self, producto_id: int) -> Optional[Decimal]:
        """Obtiene el costo actual de un producto"""
        pass

    # ========================
    # Operaciones en lote
    # ========================

    @abstractmethod
    async def create_multiple(self, detalles: List[DetalleCompra]) -> List[DetalleCompra]:
        """Crea múltiples detalles en una sola transacción"""
        pass

    @abstractmethod
    async def update_multiple(self, detalles: List[DetalleCompra]) -> List[DetalleCompra]:
        """Actualiza múltiples detalles en una sola transacción"""
        pass

    @abstractmethod
    async def delete_by_compra_id(self, compra_id: int) -> bool:
        """Elimina todos los detalles de una compra específica"""
        pass

    # ========================
    # Cálculos y totales
    # ========================

    @abstractmethod
    async def recalcular_totales_compra(self, compra_id: int) -> Dict[str, Decimal]:
        """
        Recalcula y retorna los totales de una compra basado en sus detalles.

        Returns:
            Dict con: subtotal, total_descuento, total_impuesto, total
        """
        pass

    # ========================
    # Reportes por detalle
    # ========================

    @abstractmethod
    async def get_productos_mas_comprados(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene estadísticas de productos más comprados"""
        pass

    @abstractmethod
    async def get_estadisticas_por_producto(
        self,
        producto_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """
        Obtiene estadísticas detalladas de un producto específico.

        Returns:
            Dict con: cantidad_comprada, monto_total, numero_compras, costo_promedio
        """
        pass
