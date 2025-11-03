from abc import ABC, abstractmethod
from typing import List, Optional
from app.domain.entities.producto_umbral_stock import ProductoUmbralStock


class ProductoUmbralStockRepository(ABC):
    """Interfaz del repositorio para umbrales de stock por producto"""

    @abstractmethod
    async def create(self, umbral: ProductoUmbralStock) -> ProductoUmbralStock:
        """
        Crear un nuevo umbral de stock para un producto.

        Args:
            umbral: Entidad de umbral a crear

        Returns:
            Umbral creado con ID asignado
        """
        pass

    @abstractmethod
    async def get_by_id(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """
        Obtener un umbral por su ID.

        Args:
            umbral_id: ID del umbral

        Returns:
            Umbral si existe, None si no
        """
        pass

    @abstractmethod
    async def get_by_producto(self, producto_id: int) -> Optional[ProductoUmbralStock]:
        """
        Obtener el umbral configurado para un producto específico.

        Args:
            producto_id: ID del producto

        Returns:
            Umbral del producto si existe, None si no está configurado
        """
        pass

    @abstractmethod
    async def get_all(self) -> List[ProductoUmbralStock]:
        """
        Obtener todos los umbrales de stock (activos e inactivos).

        Returns:
            Lista de todos los umbrales
        """
        pass

    @abstractmethod
    async def get_all_activos(self) -> List[ProductoUmbralStock]:
        """
        Obtener todos los umbrales de stock activos.

        Returns:
            Lista de umbrales activos
        """
        pass

    @abstractmethod
    async def update(self, umbral: ProductoUmbralStock) -> ProductoUmbralStock:
        """
        Actualizar un umbral de stock existente.

        Args:
            umbral: Entidad de umbral con datos actualizados

        Returns:
            Umbral actualizado
        """
        pass

    @abstractmethod
    async def delete(self, umbral_id: int) -> bool:
        """
        Eliminar un umbral de stock.

        Args:
            umbral_id: ID del umbral

        Returns:
            True si se eliminó, False si no existía
        """
        pass

    @abstractmethod
    async def activar(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """
        Activar el monitoreo de un umbral.

        Args:
            umbral_id: ID del umbral

        Returns:
            Umbral actualizado si existe, None si no
        """
        pass

    @abstractmethod
    async def desactivar(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """
        Desactivar el monitoreo de un umbral.

        Args:
            umbral_id: ID del umbral

        Returns:
            Umbral actualizado si existe, None si no
        """
        pass

    @abstractmethod
    async def actualizar_fecha_notificacion(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """
        Actualizar la fecha de última notificación de un umbral.

        Args:
            umbral_id: ID del umbral

        Returns:
            Umbral actualizado si existe, None si no
        """
        pass

    @abstractmethod
    async def get_productos_con_stock_bajo(self) -> List[tuple]:
        """
        Obtener productos que tienen stock por debajo del umbral mínimo.

        Returns:
            Lista de tuplas (producto_id, stock_actual, umbral_minimo, umbral_critico)
        """
        pass

    @abstractmethod
    async def get_productos_con_stock_critico(self) -> List[tuple]:
        """
        Obtener productos que tienen stock por debajo del umbral crítico.

        Returns:
            Lista de tuplas (producto_id, stock_actual, umbral_minimo, umbral_critico)
        """
        pass
