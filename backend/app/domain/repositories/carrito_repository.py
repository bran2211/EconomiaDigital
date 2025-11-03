from abc import abstractmethod
from typing import Optional, List
from datetime import datetime

from app.domain.entities.carrito import Carrito, CarritoItem
from app.domain.repositories.base import BaseRepository


class CarritoRepository(BaseRepository[Carrito]):
    """
    Interface del repositorio para Carrito temporal.

    Define las operaciones específicas para la gestión de carritos de compras
    temporales, incluyendo gestión de items y limpieza automática.
    """

    # ========================
    # Operaciones básicas heredadas de BaseRepository
    # ========================
    # get_by_id, create, update, delete ya están definidas

    # ========================
    # Búsquedas específicas de carrito
    # ========================

    @abstractmethod
    async def get_by_cliente_id(self, cliente_id: int) -> Optional[Carrito]:
        """Obtiene el carrito activo de un cliente específico"""
        pass

    @abstractmethod
    async def get_carrito_con_items(self, carrito_id: int) -> Optional[Carrito]:
        """Obtiene un carrito con todos sus items cargados"""
        pass

    # ========================
    # Gestión de items del carrito
    # ========================

    @abstractmethod
    async def agregar_item(
        self,
        carrito_id: int,
        producto_id: int,
        cantidad: int,
        nombre_producto: str,
        precio_unitario: float,
        imagen_url: Optional[str] = None,
        codigo_producto: Optional[str] = None
    ) -> CarritoItem:
        """
        Agrega un item al carrito o actualiza cantidad si ya existe.
        Recalcula automáticamente los totales del carrito.
        """
        pass

    @abstractmethod
    async def actualizar_cantidad_item(
        self,
        carrito_id: int,
        producto_id: int,
        nueva_cantidad: int
    ) -> bool:
        """
        Actualiza la cantidad de un item específico.
        Si cantidad <= 0, elimina el item.
        Recalcula automáticamente los totales del carrito.
        """
        pass

    @abstractmethod
    async def remover_item(self, carrito_id: int, producto_id: int) -> bool:
        """
        Remueve un item específico del carrito.
        Recalcula automáticamente los totales del carrito.
        """
        pass

    @abstractmethod
    async def limpiar_carrito(self, carrito_id: int) -> bool:
        """
        Elimina todos los items del carrito.
        Recalcula automáticamente los totales del carrito.
        """
        pass

    # ========================
    # Validaciones y verificaciones
    # ========================

    @abstractmethod
    async def cliente_tiene_carrito_activo(self, cliente_id: int) -> bool:
        """Verifica si un cliente ya tiene un carrito activo"""
        pass

    @abstractmethod
    async def item_existe_en_carrito(self, carrito_id: int, producto_id: int) -> bool:
        """Verifica si un producto ya existe en el carrito"""
        pass

    @abstractmethod
    async def validar_producto_disponible(self, producto_id: int) -> bool:
        """Valida que el producto exista y esté activo"""
        pass

    # ========================
    # Operaciones de limpieza y mantenimiento
    # ========================

    @abstractmethod
    async def limpiar_carritos_expirados(self) -> int:
        """
        Elimina carritos que han expirado.
        Retorna el número de carritos eliminados.
        """
        pass

    @abstractmethod
    async def get_carritos_por_expirar(self, horas: int = 24) -> List[Carrito]:
        """
        Obtiene carritos que van a expirar en las próximas X horas.
        Útil para notificaciones de recordatorio.
        """
        pass

    # ========================
    # Conversión a venta
    # ========================

    @abstractmethod
    async def convertir_a_venta(self, carrito_id: int) -> bool:
        """
        Marca el carrito como convertido a venta.
        En la implementación podría eliminar el carrito o marcarlo como procesado.
        """
        pass

    # ========================
    # Estadísticas y reportes
    # ========================

    @abstractmethod
    async def get_estadisticas_carritos(self) -> dict:
        """
        Obtiene estadísticas generales de carritos.

        Returns:
            Dict con: total_carritos_activos, total_items, valor_promedio, etc.
        """
        pass

    @abstractmethod
    async def get_productos_mas_agregados(self, limite: int = 10) -> List[dict]:
        """
        Obtiene los productos que más se agregan a carritos.
        Útil para análisis de popularidad.
        """
        pass