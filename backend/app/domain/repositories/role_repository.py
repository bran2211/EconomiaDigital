from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.entities.role import Role


class RoleRepository(ABC):
    """Repositorio abstracto para gestión de roles"""

    @abstractmethod
    async def create(self, role: Role) -> Role:
        """Crear un nuevo rol"""
        pass

    @abstractmethod
    async def get_by_id(self, role_id: int) -> Optional[Role]:
        """Obtener un rol por su ID"""
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Role]:
        """Obtener un rol por su nombre"""
        pass

    @abstractmethod
    async def get_all(
        self,
        only_active: bool = True,
        skip: int = 0,
        limit: int = 100
    ) -> List[Role]:
        """Obtener todos los roles con paginación"""
        pass

    @abstractmethod
    async def update(self, role: Role) -> Optional[Role]:
        """Actualizar un rol existente"""
        pass

    @abstractmethod
    async def delete(self, role_id: int) -> bool:
        """
        Eliminar un rol (solo si no es del sistema y no tiene usuarios)
        Retorna True si se eliminó, False en caso contrario
        """
        pass

    @abstractmethod
    async def count(self, only_active: bool = True) -> int:
        """Contar total de roles"""
        pass

    @abstractmethod
    async def exists_by_name(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Verificar si existe un rol con el nombre dado"""
        pass
