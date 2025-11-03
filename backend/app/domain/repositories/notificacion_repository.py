from abc import ABC, abstractmethod
from typing import List, Optional
from app.domain.entities.notificacion import Notificacion, RolNotificacion


class NotificacionRepository(ABC):
    """Interfaz del repositorio para notificaciones"""

    @abstractmethod
    async def create(self, notificacion: Notificacion) -> Notificacion:
        """
        Crear una nueva notificación.

        Args:
            notificacion: Entidad de notificación a crear

        Returns:
            Notificación creada con ID asignado
        """
        pass

    @abstractmethod
    async def get_by_id(self, notificacion_id: int) -> Optional[Notificacion]:
        """
        Obtener una notificación por su ID.

        Args:
            notificacion_id: ID de la notificación

        Returns:
            Notificación si existe, None si no
        """
        pass

    @abstractmethod
    async def get_by_usuario(
        self,
        usuario_id: int,
        solo_no_leidas: bool = False,
        limit: int = 100,
        offset: int = 0
    ) -> List[Notificacion]:
        """
        Obtener notificaciones de un usuario específico.

        Args:
            usuario_id: ID del usuario
            solo_no_leidas: Si True, solo retorna notificaciones no leídas
            limit: Máximo número de notificaciones a retornar
            offset: Desplazamiento para paginación

        Returns:
            Lista de notificaciones del usuario
        """
        pass

    @abstractmethod
    async def get_by_rol(
        self,
        rol: RolNotificacion,
        solo_no_leidas: bool = False,
        limit: int = 100,
        offset: int = 0
    ) -> List[Notificacion]:
        """
        Obtener notificaciones dirigidas a un rol específico.

        Args:
            rol: Rol de usuario (admin, manager, sales)
            solo_no_leidas: Si True, solo retorna notificaciones no leídas
            limit: Máximo número de notificaciones a retornar
            offset: Desplazamiento para paginación

        Returns:
            Lista de notificaciones para el rol
        """
        pass

    @abstractmethod
    async def marcar_como_leida(self, notificacion_id: int) -> Optional[Notificacion]:
        """
        Marcar una notificación como leída.

        Args:
            notificacion_id: ID de la notificación

        Returns:
            Notificación actualizada si existe, None si no
        """
        pass

    @abstractmethod
    async def marcar_todas_como_leidas_usuario(self, usuario_id: int) -> int:
        """
        Marcar todas las notificaciones de un usuario como leídas.

        Args:
            usuario_id: ID del usuario

        Returns:
            Número de notificaciones actualizadas
        """
        pass

    @abstractmethod
    async def count_no_leidas_usuario(self, usuario_id: int) -> int:
        """
        Contar notificaciones no leídas de un usuario.

        Args:
            usuario_id: ID del usuario

        Returns:
            Número de notificaciones no leídas
        """
        pass

    @abstractmethod
    async def count_no_leidas_rol(self, rol: RolNotificacion) -> int:
        """
        Contar notificaciones no leídas para un rol.

        Args:
            rol: Rol de usuario

        Returns:
            Número de notificaciones no leídas para el rol
        """
        pass

    @abstractmethod
    async def delete(self, notificacion_id: int) -> bool:
        """
        Eliminar una notificación.

        Args:
            notificacion_id: ID de la notificación

        Returns:
            True si se eliminó, False si no existía
        """
        pass

    @abstractmethod
    async def delete_leidas_antiguas(self, dias: int = 30) -> int:
        """
        Eliminar notificaciones leídas antiguas (limpieza periódica).

        Args:
            dias: Número de días de antigüedad para eliminar

        Returns:
            Número de notificaciones eliminadas
        """
        pass
