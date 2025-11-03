from abc import abstractmethod
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, date

from app.domain.entities.venta import Venta, DetalleVenta, EstadoVentaEnum, TipoVentaEnum
from app.domain.repositories.base import BaseRepository


class VentaRepository(BaseRepository[Venta]):
    """
    Interface del repositorio para Venta.

    Define las operaciones específicas para la gestión de ventas,
    incluyendo búsquedas, filtros, cambios de estado, validaciones
    de stock, procesamiento de inventario y caja.
    """

    # ========================
    # Operaciones básicas heredadas de BaseRepository
    # ========================
    # get_by_id, create, update, delete (soft), get_all ya están definidas

    # ========================
    # Búsquedas específicas
    # ========================

    @abstractmethod
    async def get_by_numero_venta(self, numero_venta: str) -> Optional[Venta]:
        """Busca una venta por su número único"""
        pass

    @abstractmethod
    async def get_with_detalles(self, venta_id: int) -> Optional[Venta]:
        """Obtiene una venta con todos sus detalles cargados"""
        pass

    @abstractmethod
    async def get_by_id_include_deleted(self, venta_id: int) -> Optional[Venta]:
        """Busca una venta por ID incluyendo las eliminadas (para restore)"""
        pass

    # ========================
    # Generación de número único
    # ========================

    @abstractmethod
    async def generate_numero_venta(self, fecha_venta: Optional[datetime] = None) -> str:
        """
        Genera un número único para la venta en formato YYYYMM0000000001.

        Args:
            fecha_venta: Fecha base para generar el número (default: hoy)

        Returns:
            Número de venta único (ej: "20250100000001")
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
    async def exists_by_numero_venta(self, numero_venta: str) -> bool:
        """Verifica si existe una venta con el número dado"""
        pass

    @abstractmethod
    async def validate_cliente_exists_and_active(self, cliente_id: int) -> bool:
        """Valida que el cliente exista y esté activo"""
        pass

    @abstractmethod
    async def validate_vendedor_exists_and_active(self, vendedor_id: int) -> bool:
        """Valida que el vendedor (usuario) exista y esté activo"""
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
        estado: Optional[EstadoVentaEnum] = None,
        tipo_venta: Optional[TipoVentaEnum] = None,
        cliente_id: Optional[int] = None,
        vendedor_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        total_min: Optional[Decimal] = None,
        total_max: Optional[Decimal] = None,
        procesado_inventario: Optional[bool] = None,
        procesado_caja: Optional[bool] = None,
        sort_by: str = "fecha_venta",
        order: str = "desc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """
        Obtiene ventas paginadas con filtros opcionales.

        Args:
            page: Número de página (1-based)
            limit: Elementos por página
            search: Búsqueda en numero_venta, observaciones, nombre_cliente
            estado: Filtrar por estado específico
            tipo_venta: Filtrar por tipo de venta
            cliente_id: Filtrar por cliente específico
            vendedor_id: Filtrar por vendedor específico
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
        estado: EstadoVentaEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene ventas filtradas por estado específico"""
        pass

    @abstractmethod
    async def get_pendientes_validacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas en estado CREADO pendientes de validación"""
        pass

    @abstractmethod
    async def get_pendientes_autorizacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas en estado VALIDADO pendientes de autorización"""
        pass

    @abstractmethod
    async def get_pendientes_inventario(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas validadas que no han procesado inventario"""
        pass

    @abstractmethod
    async def get_pendientes_caja(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas autorizadas que no han procesado caja"""
        pass

    # ========================
    # Operaciones de cambio de estado
    # ========================

    @abstractmethod
    async def cambiar_estado(
        self,
        venta_id: int,
        nuevo_estado: EstadoVentaEnum,
        updated_by: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> bool:
        """
        Cambia el estado de una venta validando las transiciones permitidas.

        Args:
            venta_id: ID de la venta
            nuevo_estado: Nuevo estado a asignar
            updated_by: Usuario que realiza el cambio
            observaciones: Observaciones adicionales del cambio

        Returns:
            True si el cambio fue exitoso, False si no se pudo realizar
        """
        pass

    @abstractmethod
    async def validar_venta(self, venta_id: int, validado_por: Optional[int] = None) -> bool:
        """Cambia el estado a VALIDADO y procesa inventario"""
        pass

    @abstractmethod
    async def autorizar_venta(self, venta_id: int, autorizado_por: Optional[int] = None) -> bool:
        """Cambia el estado a AUTORIZADO y procesa caja"""
        pass

    @abstractmethod
    async def anular_venta(
        self,
        venta_id: int,
        anulado_por: Optional[int] = None,
        motivo: Optional[str] = None
    ) -> bool:
        """Anula una venta y revierte inventario/caja si es necesario"""
        pass

    # ========================
    # Procesamiento de inventario y caja
    # ========================

    @abstractmethod
    async def marcar_inventario_procesado(self, venta_id: int) -> bool:
        """Marca el inventario como procesado"""
        pass

    @abstractmethod
    async def marcar_caja_procesada(self, venta_id: int) -> bool:
        """Marca la caja como procesada"""
        pass

    @abstractmethod
    async def reversar_inventario(self, venta_id: int) -> bool:
        """Revierte el procesamiento de inventario"""
        pass

    @abstractmethod
    async def reversar_caja(self, venta_id: int) -> bool:
        """Revierte el procesamiento de caja"""
        pass

    # ========================
    # Validaciones de stock
    # ========================

    @abstractmethod
    async def validate_stock_disponible(self, detalles: List[DetalleVenta]) -> Dict[int, bool]:
        """
        Valida si hay stock disponible para todos los productos.

        Args:
            detalles: Lista de detalles de venta a validar

        Returns:
            Dict con producto_id -> bool (True si hay stock suficiente)
        """
        pass

    @abstractmethod
    async def get_stock_actual(self, producto_id: int) -> int:
        """Obtiene el stock actual de un producto"""
        pass

    # ========================
    # Reportes y estadísticas
    # ========================

    @abstractmethod
    async def get_ventas_por_periodo(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        vendedor_id: Optional[int] = None,
        estado: Optional[EstadoVentaEnum] = None
    ) -> List[Venta]:
        """Obtiene ventas por período específico"""
        pass

    @abstractmethod
    async def get_estadisticas_ventas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Obtiene estadísticas de ventas para un período.

        Returns:
            Dict con: total_ventas, monto_total, promedio_venta,
                     ventas_por_estado, ventas_por_tipo, etc.
        """
        pass

    @abstractmethod
    async def get_top_productos_vendidos(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos más vendidos en un período"""
        pass

    @abstractmethod
    async def get_top_vendedores(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los vendedores con mejores ventas en un período"""
        pass

    # ========================
    # Búsqueda avanzada
    # ========================

    @abstractmethod
    async def search_ventas(
        self,
        search_term: str,
        search_fields: List[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Búsqueda avanzada de ventas.

        Args:
            search_term: Término de búsqueda
            search_fields: Campos específicos donde buscar
                          (default: numero_venta, cliente_nombre, observaciones)
            page: Página de resultados
            limit: Límite por página

        Returns:
            Dict con resultados paginados
        """
        pass


class DetalleVentaRepository(BaseRepository[DetalleVenta]):
    """
    Interface del repositorio para DetalleVenta.

    Define las operaciones específicas para la gestión de detalles de venta,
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
    async def get_by_venta_id(self, venta_id: int) -> List[DetalleVenta]:
        """Obtiene todos los detalles de una venta específica"""
        pass

    @abstractmethod
    async def get_by_producto_id(
        self,
        producto_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[DetalleVenta]:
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
    async def get_precio_actual_producto(self, producto_id: int) -> Optional[Decimal]:
        """Obtiene el precio actual de un producto"""
        pass

    # ========================
    # Operaciones en lote
    # ========================

    @abstractmethod
    async def create_multiple(self, detalles: List[DetalleVenta]) -> List[DetalleVenta]:
        """Crea múltiples detalles en una sola transacción"""
        pass

    @abstractmethod
    async def update_multiple(self, detalles: List[DetalleVenta]) -> List[DetalleVenta]:
        """Actualiza múltiples detalles en una sola transacción"""
        pass

    @abstractmethod
    async def delete_by_venta_id(self, venta_id: int) -> bool:
        """Elimina todos los detalles de una venta específica"""
        pass

    # ========================
    # Cálculos y totales
    # ========================

    @abstractmethod
    async def recalcular_totales_venta(self, venta_id: int) -> Dict[str, Decimal]:
        """
        Recalcula y retorna los totales de una venta basado en sus detalles.

        Returns:
            Dict con: subtotal, total_descuento, total_impuesto, total
        """
        pass

    # ========================
    # Reportes por detalle
    # ========================

    @abstractmethod
    async def get_productos_mas_vendidos(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        origen_venta: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene estadísticas de productos más vendidos"""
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
            Dict con: cantidad_vendida, monto_total, numero_ventas, precio_promedio
        """
        pass

    # ========================
    # Métodos para reportes
    # ========================

    @abstractmethod
    async def get_ventas_para_reporte(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        estado: Optional[str] = None,
        tipo_venta: Optional[str] = None,
        origen_venta: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        vendedor_id: Optional[int] = None,
        incluir_detalles: bool = False
    ) -> List[Venta]:
        """
        Obtiene ventas para reporte con filtros.

        Args:
            fecha_desde: Fecha de inicio del reporte
            fecha_hasta: Fecha de fin del reporte
            estado: Estado de venta a filtrar
            tipo_venta: Tipo de venta a filtrar
            origen_venta: Origen de venta a filtrar
            sucursal_id: ID de sucursal a filtrar
            vendedor_id: ID de vendedor a filtrar
            incluir_detalles: Si se deben incluir detalles de productos

        Returns:
            Lista de ventas que cumplen los filtros
        """
        pass