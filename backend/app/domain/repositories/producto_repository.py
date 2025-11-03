from abc import abstractmethod
from typing import Optional, List, Dict, Any
from decimal import Decimal

from app.domain.entities.producto import Producto, ProductoImagen
from app.domain.repositories.base import BaseRepository


class ProductoRepository(BaseRepository[Producto]):
    """
    Repositorio interface para Productos.
    
    Hereda de BaseRepository y define operaciones específicas para productos
    incluyendo gestión de imágenes, filtros por catálogo y operaciones de estado.
    """
    
    # ========================
    # Operaciones básicas CRUD
    # ========================
    
    @abstractmethod
    async def get_by_codigo(self, codigo: str, include_deleted: bool = False) -> Optional[Producto]:
        """Obtiene un producto por su código único"""
        pass

    @abstractmethod
    async def exists_by_codigo(self, codigo: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un producto con el código dado"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        # Filtros de catálogo
        tipo_id: Optional[int] = None,
        clase_id: Optional[int] = None,
        is_status: Optional[bool] = None,
        marca: Optional[str] = None,
        modelo: Optional[str] = None,
        # Filtros de precio
        precio_min: Optional[Decimal] = None,
        precio_max: Optional[Decimal] = None,
        # Búsqueda multi-campo
        search: Optional[str] = None,
        # Opciones de consulta
        include_deleted: bool = False,
        order_by: str = "nombre",
        order_direction: str = "asc"
    ) -> Dict[str, Any]:
        """
        Obtiene productos paginados con filtros avanzados.
        
        Filtros soportados:
        - tipo_id, clase_id: Por categorización
        - is_status: Por estado (activo/inactivo)
        - marca, modelo: Por características del producto
        - precio_min, precio_max: Por rango de precios
        - search: ILIKE en nombre, codigo, marca, modelo
        
        Retorna dict con: items, page, limit, total, pages, has_next, has_prev
        """
        pass

    # =============================
    # Operaciones de estado y ciclo de vida
    # =============================

    @abstractmethod
    async def soft_delete(self, producto_id: int, deleted_by: Optional[int] = None) -> bool:
        """Eliminación suave del producto"""
        pass

    @abstractmethod
    async def restore(self, producto_id: int) -> bool:
        """Restaurar producto eliminado"""
        pass

    @abstractmethod
    async def activate(self, producto_id: int) -> bool:
        """Activar producto (is_status = True)"""
        pass

    @abstractmethod
    async def deactivate(self, producto_id: int) -> bool:
        """Desactivar producto (is_status = False)"""
        pass

    # =============================
    # Validaciones de integridad
    # =============================

    @abstractmethod
    async def validate_tipo_clase_consistency(self, tipo_id: int, clase_id: int) -> bool:
        """
        Valida que clase.tipo_id == tipo_id.
        
        Regla de negocio: La clase debe pertenecer al tipo especificado.
        """
        pass

    @abstractmethod
    async def exists_tipo(self, tipo_id: int) -> bool:
        """Verifica si existe el tipo de categoría"""
        pass

    @abstractmethod
    async def exists_clase(self, clase_id: int) -> bool:
        """Verifica si existe la clase de categoría"""
        pass

    # =============================
    # Gestión de imágenes
    # =============================

    @abstractmethod
    async def add_images(self, producto_id: int, urls: List[str]) -> List[ProductoImagen]:
        """
        Agrega múltiples imágenes a un producto.
        
        Args:
            producto_id: ID del producto
            urls: Lista de URLs de las imágenes subidas a S3
            
        Returns:
            Lista de ProductoImagen creadas
        """
        pass

    @abstractmethod
    async def get_images(self, producto_id: int) -> List[ProductoImagen]:
        """Obtiene todas las imágenes de un producto"""
        pass

    @abstractmethod
    async def set_main_image(self, producto_id: int, imagen_id: int) -> Optional[ProductoImagen]:
        """
        Establece una imagen como principal.
        
        Solo puede haber una imagen principal por producto.
        """
        pass

    @abstractmethod
    async def remove_image(self, producto_id: int, imagen_id: int) -> bool:
        """Elimina una imagen del producto"""
        pass

    @abstractmethod
    async def get_image_by_id(self, imagen_id: int) -> Optional[ProductoImagen]:
        """Obtiene una imagen por su ID"""
        pass

    @abstractmethod
    async def get_imagenes_by_producto_id(self, producto_id: int) -> List[ProductoImagen]:
        """Obtiene todas las imágenes de un producto (alias para get_images)"""
        pass

    # =============================
    # Consultas especializadas
    # =============================

    @abstractmethod
    async def get_productos_sin_stock(
        self,
        page: int = 1,
        limit: int = 20,
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene productos con saldo = 0"""
        pass

    @abstractmethod
    async def get_productos_por_rango_precio(
        self,
        precio_min: Decimal,
        precio_max: Decimal,
        page: int = 1,
        limit: int = 20,
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene productos en un rango específico de precios"""
        pass

    @abstractmethod
    async def get_marcas_disponibles(self) -> List[str]:
        """Obtiene lista de marcas únicas disponibles"""
        pass

    @abstractmethod
    async def get_modelos_por_marca(self, marca: str) -> List[str]:
        """Obtiene modelos únicos de una marca específica"""
        pass

    # =============================
    # Estadísticas básicas
    # =============================

    @abstractmethod
    async def count_by_status(self) -> Dict[str, int]:
        """
        Retorna conteos por estado.
        
        Returns:
            Dict con keys: activos, inactivos, eliminados, total
        """
        pass

    @abstractmethod
    async def count_by_tipo(self, tipo_id: int) -> int:
        """Cuenta productos de un tipo específico"""
        pass

    @abstractmethod
    async def count_by_clase(self, clase_id: int) -> int:
        """Cuenta productos de una clase específica"""
        pass

    @abstractmethod
    async def get_productos_en_oferta(
        self,
        page: int = 1,
        limit: int = 20,
        filtros: Optional[Dict[str, Any]] = None
    ) -> tuple:
        """
        Obtiene productos en oferta con filtros específicos.

        Args:
            page: Número de página
            limit: Elementos por página
            filtros: Dict con filtros específicos para ofertas:
                - en_oferta: bool
                - fecha_oferta_vigente: datetime (para filtrar ofertas vigentes)
                - tipo_id: Optional[int]
                - clase_id: Optional[int]
                - precio_oferta_min: Optional[Decimal]
                - precio_oferta_max: Optional[Decimal]
                - is_status: bool

        Returns:
            Tuple con (productos, total_count)
        """
        pass

    # =============================
    # Gestión de inventario/stock
    # =============================

    @abstractmethod
    async def verificar_stock_disponible(self, producto_id: int, cantidad_requerida: int) -> bool:
        """
        Verifica si hay suficiente stock disponible para una cantidad requerida.

        Args:
            producto_id: ID del producto a verificar
            cantidad_requerida: Cantidad que se necesita

        Returns:
            True si hay stock suficiente, False si no
        """
        pass

    @abstractmethod
    async def descontar_stock(self, producto_id: int, cantidad: int) -> bool:
        """
        Descuenta stock del producto de forma atómica.

        Args:
            producto_id: ID del producto
            cantidad: Cantidad a descontar del stock

        Returns:
            True si el descuento fue exitoso, False si no hay stock suficiente

        Raises:
            ValueError: Si la cantidad es negativa o cero
            ValueError: Si no hay stock suficiente
        """
        pass

    @abstractmethod
    async def revertir_stock(self, producto_id: int, cantidad: int) -> bool:
        """
        Revierte/suma stock al producto (para cancelaciones de pedidos).

        Args:
            producto_id: ID del producto
            cantidad: Cantidad a sumar al stock

        Returns:
            True si la operación fue exitosa

        Raises:
            ValueError: Si la cantidad es negativa o cero
        """
        pass

    @abstractmethod
    async def obtener_stock_actual(self, producto_id: int) -> Optional[int]:
        """
        Obtiene el stock actual de un producto.

        Args:
            producto_id: ID del producto

        Returns:
            Stock actual del producto o None si no existe
        """
        pass

    @abstractmethod
    async def actualizar_stock_directo(self, producto_id: int, nuevo_stock: int) -> bool:
        """
        Actualiza directamente el stock de un producto (para ajustes administrativos).

        Args:
            producto_id: ID del producto
            nuevo_stock: Nuevo valor de stock

        Returns:
            True si la actualización fue exitosa

        Raises:
            ValueError: Si el nuevo_stock es negativo
        """
        pass

    @abstractmethod
    async def verificar_multiples_stocks(self, productos_cantidades: List[Dict[str, int]]) -> Dict[int, bool]:
        """
        Verifica stock disponible para múltiples productos de una vez.

        Args:
            productos_cantidades: Lista de dict con 'producto_id' y 'cantidad'

        Returns:
            Dict con producto_id como key y bool indicando si hay stock suficiente
        """
        pass

    @abstractmethod
    async def descontar_multiple_stock(self, productos_cantidades: List[Dict[str, int]]) -> bool:
        """
        Descuenta stock de múltiples productos en una sola transacción atómica.

        Args:
            productos_cantidades: Lista de dict con 'producto_id' y 'cantidad'

        Returns:
            True si todos los descuentos fueron exitosos, False si alguno falló

        Note:
            Esta operación es atómica: o se actualizan todos o ninguno.
        """
        pass