from abc import abstractmethod
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, date

from app.domain.entities.devolucion import (
    Devolucion,
    DetalleDevolucion,
    EstadoDevolucionEnum,
    MotivoDevolucionEnum,
    MetodoReembolsoEnum
)
from app.domain.repositories.base import BaseRepository


class DevolucionRepository(BaseRepository[Devolucion]):
    """
    Interface del repositorio para Devolucion.

    Define las operaciones específicas para la gestión de devoluciones,
    incluyendo búsquedas, filtros, cambios de estado, validaciones,
    procesamiento de inventario y reembolsos.
    """

    # ========================
    # Operaciones básicas heredadas de BaseRepository
    # ========================
    # get_by_id, create, update, delete (soft), get_all ya están definidas

    # ========================
    # Búsquedas específicas
    # ========================

    @abstractmethod
    async def get_by_numero_devolucion(self, numero_devolucion: str) -> Optional[Devolucion]:
        """Busca una devolución por su número único"""
        pass

    @abstractmethod
    async def get_with_detalles(self, devolucion_id: int) -> Optional[Devolucion]:
        """Obtiene una devolución con todos sus detalles cargados"""
        pass

    @abstractmethod
    async def get_by_id_include_deleted(self, devolucion_id: int) -> Optional[Devolucion]:
        """Busca una devolución por ID incluyendo las eliminadas (para restore)"""
        pass

    @abstractmethod
    async def get_by_venta_id(self, venta_id: int) -> List[Devolucion]:
        """Obtiene todas las devoluciones asociadas a una venta"""
        pass

    # ========================
    # Generación de número único
    # ========================

    @abstractmethod
    async def generate_numero_devolucion(self, fecha_devolucion: Optional[datetime] = None) -> str:
        """
        Genera un número único para la devolución en formato DEV-YYYYMM0000000001.

        Args:
            fecha_devolucion: Fecha base para generar el número (default: hoy)

        Returns:
            Número de devolución único (ej: "DEV-202501000000001")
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
    async def exists_by_numero_devolucion(self, numero_devolucion: str) -> bool:
        """Verifica si existe una devolución con el número dado"""
        pass

    @abstractmethod
    async def validate_venta_exists_and_can_return(self, venta_id: int) -> bool:
        """Valida que la venta exista y permita devoluciones"""
        pass

    @abstractmethod
    async def validate_cliente_exists_and_active(self, cliente_id: int) -> bool:
        """Valida que el cliente exista y esté activo"""
        pass

    @abstractmethod
    async def validate_usuario_exists_and_active(self, usuario_id: int) -> bool:
        """Valida que el usuario exista y esté activo"""
        pass

    @abstractmethod
    async def validate_sucursal_exists_and_active(self, sucursal_id: int) -> bool:
        """Valida que la sucursal exista y esté activa"""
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
        estado: Optional[EstadoDevolucionEnum] = None,
        motivo: Optional[MotivoDevolucionEnum] = None,
        metodo_reembolso: Optional[MetodoReembolsoEnum] = None,
        cliente_id: Optional[int] = None,
        usuario_registra_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        venta_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        total_min: Optional[Decimal] = None,
        total_max: Optional[Decimal] = None,
        procesado_inventario: Optional[bool] = None,
        procesado_reembolso: Optional[bool] = None,
        sort_by: str = "fecha_devolucion",
        order: str = "desc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """
        Obtiene devoluciones paginadas con filtros opcionales.

        Args:
            page: Número de página (1-based)
            limit: Elementos por página
            search: Búsqueda en numero_devolucion, observaciones, nombre_cliente
            estado: Filtrar por estado específico
            motivo: Filtrar por motivo de devolución
            metodo_reembolso: Filtrar por método de reembolso
            cliente_id: Filtrar por cliente específico
            usuario_registra_id: Filtrar por usuario que registró
            sucursal_id: Filtrar por sucursal específica
            venta_id: Filtrar por venta específica
            fecha_desde: Fecha desde (inclusive)
            fecha_hasta: Fecha hasta (inclusive)
            total_min: Total mínimo
            total_max: Total máximo
            procesado_inventario: Filtrar por procesamiento de inventario
            procesado_reembolso: Filtrar por procesamiento de reembolso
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
        estado: EstadoDevolucionEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene devoluciones filtradas por estado específico"""
        pass

    @abstractmethod
    async def get_pendientes_validacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones en estado CREADO pendientes de validación"""
        pass

    @abstractmethod
    async def get_pendientes_autorizacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones en estado VALIDADO pendientes de autorización"""
        pass

    @abstractmethod
    async def get_pendientes_aprobacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones en estado AUTORIZADO pendientes de aprobación"""
        pass

    @abstractmethod
    async def get_pendientes_inventario(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones aprobadas que no han procesado inventario"""
        pass

    @abstractmethod
    async def get_pendientes_reembolso(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones aprobadas que no han procesado reembolso"""
        pass

    # ========================
    # Operaciones de cambio de estado
    # ========================

    @abstractmethod
    async def cambiar_estado(
        self,
        devolucion_id: int,
        nuevo_estado: EstadoDevolucionEnum,
        updated_by: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> bool:
        """
        Cambia el estado de una devolución validando las transiciones permitidas.

        Args:
            devolucion_id: ID de la devolución
            nuevo_estado: Nuevo estado a asignar
            updated_by: Usuario que realiza el cambio
            observaciones: Observaciones adicionales del cambio

        Returns:
            True si el cambio fue exitoso, False si no se pudo realizar
        """
        pass

    @abstractmethod
    async def validar_devolucion(self, devolucion_id: int, validado_por: Optional[int] = None) -> bool:
        """Cambia el estado a VALIDADO"""
        pass

    @abstractmethod
    async def autorizar_devolucion(self, devolucion_id: int, autorizado_por: Optional[int] = None) -> bool:
        """Cambia el estado a AUTORIZADO"""
        pass

    @abstractmethod
    async def aprobar_devolucion(self, devolucion_id: int, aprobado_por: Optional[int] = None) -> bool:
        """Cambia el estado a APROBADO y procesa inventario y reembolso"""
        pass

    @abstractmethod
    async def rechazar_devolucion(
        self,
        devolucion_id: int,
        rechazado_por: Optional[int] = None,
        motivo: Optional[str] = None
    ) -> bool:
        """Rechaza una devolución"""
        pass

    @abstractmethod
    async def completar_devolucion(self, devolucion_id: int, completado_por: Optional[int] = None) -> bool:
        """Marca la devolución como COMPLETADO"""
        pass

    # ========================
    # Procesamiento de inventario y reembolso
    # ========================

    @abstractmethod
    async def marcar_inventario_procesado(self, devolucion_id: int) -> bool:
        """Marca el inventario como procesado"""
        pass

    @abstractmethod
    async def marcar_reembolso_procesado(self, devolucion_id: int) -> bool:
        """Marca el reembolso como procesado"""
        pass

    @abstractmethod
    async def reversar_inventario(self, devolucion_id: int) -> bool:
        """Revierte el procesamiento de inventario"""
        pass

    @abstractmethod
    async def reversar_reembolso(self, devolucion_id: int) -> bool:
        """Revierte el procesamiento de reembolso"""
        pass

    # ========================
    # Evidencias (MinIO)
    # ========================

    @abstractmethod
    async def agregar_evidencia(self, devolucion_id: int, url: str) -> bool:
        """Agrega una URL de evidencia a la devolución"""
        pass

    @abstractmethod
    async def remover_evidencia(self, devolucion_id: int, url: str) -> bool:
        """Remueve una URL de evidencia de la devolución"""
        pass

    @abstractmethod
    async def get_evidencias(self, devolucion_id: int) -> List[str]:
        """Obtiene todas las evidencias de una devolución"""
        pass

    # ========================
    # Validaciones de negocio
    # ========================

    @abstractmethod
    async def validate_productos_pertenecen_venta(
        self,
        venta_id: int,
        productos_ids: List[int]
    ) -> bool:
        """Valida que los productos pertenezcan a la venta original"""
        pass

    @abstractmethod
    async def validate_cantidad_devuelta(
        self,
        venta_detalle_id: int,
        cantidad_devolver: Decimal
    ) -> bool:
        """
        Valida que la cantidad a devolver no exceda lo comprado
        considerando devoluciones previas
        """
        pass

    # ========================
    # Reportes y estadísticas
    # ========================

    @abstractmethod
    async def get_devoluciones_por_periodo(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        estado: Optional[EstadoDevolucionEnum] = None
    ) -> List[Devolucion]:
        """Obtiene devoluciones por período específico"""
        pass

    @abstractmethod
    async def get_estadisticas_devoluciones(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Obtiene estadísticas de devoluciones para un período.

        Returns:
            Dict con: total_devoluciones, monto_total, promedio_devolucion,
                     devoluciones_por_estado, devoluciones_por_motivo, etc.
        """
        pass

    @abstractmethod
    async def get_productos_mas_devueltos(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos más devueltos en un período"""
        pass

    @abstractmethod
    async def get_motivos_devoluciones_estadisticas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene estadísticas agrupadas por motivo de devolución"""
        pass

    # ========================
    # Búsqueda avanzada
    # ========================

    @abstractmethod
    async def search_devoluciones(
        self,
        search_term: str,
        search_fields: List[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Búsqueda avanzada de devoluciones.

        Args:
            search_term: Término de búsqueda
            search_fields: Campos específicos donde buscar
                          (default: numero_devolucion, cliente_nombre, observaciones)
            page: Página de resultados
            limit: Límite por página

        Returns:
            Dict con resultados paginados
        """
        pass


class DetalleDevolucionRepository(BaseRepository[DetalleDevolucion]):
    """
    Interface del repositorio para DetalleDevolucion.

    Define las operaciones específicas para la gestión de detalles de devolución,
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
    async def get_by_devolucion_id(self, devolucion_id: int) -> List[DetalleDevolucion]:
        """Obtiene todos los detalles de una devolución específica"""
        pass

    @abstractmethod
    async def get_by_producto_id(
        self,
        producto_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[DetalleDevolucion]:
        """Obtiene todos los detalles que incluyen un producto específico"""
        pass

    @abstractmethod
    async def get_by_venta_detalle_id(self, venta_detalle_id: int) -> List[DetalleDevolucion]:
        """Obtiene todas las devoluciones asociadas a un detalle de venta"""
        pass

    # ========================
    # Validaciones
    # ========================

    @abstractmethod
    async def validate_producto_exists_and_active(self, producto_id: int) -> bool:
        """Valida que el producto exista y esté activo"""
        pass

    # ========================
    # Operaciones en lote
    # ========================

    @abstractmethod
    async def create_multiple(self, detalles: List[DetalleDevolucion]) -> List[DetalleDevolucion]:
        """Crea múltiples detalles en una sola transacción"""
        pass

    @abstractmethod
    async def update_multiple(self, detalles: List[DetalleDevolucion]) -> List[DetalleDevolucion]:
        """Actualiza múltiples detalles en una sola transacción"""
        pass

    @abstractmethod
    async def delete_by_devolucion_id(self, devolucion_id: int) -> bool:
        """Elimina todos los detalles de una devolución específica"""
        pass

    # ========================
    # Cálculos y totales
    # ========================

    @abstractmethod
    async def recalcular_totales_devolucion(self, devolucion_id: int) -> Dict[str, Decimal]:
        """
        Recalcula y retorna los totales de una devolución basado en sus detalles.

        Returns:
            Dict con: subtotal, total_descuento, total_impuesto, total
        """
        pass

    # ========================
    # Reportes por detalle
    # ========================

    @abstractmethod
    async def get_productos_mas_devueltos_estadisticas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene estadísticas de productos más devueltos"""
        pass

    @abstractmethod
    async def get_estadisticas_por_producto(
        self,
        producto_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """
        Obtiene estadísticas detalladas de devoluciones de un producto específico.

        Returns:
            Dict con: cantidad_devuelta, monto_total, numero_devoluciones
        """
        pass
