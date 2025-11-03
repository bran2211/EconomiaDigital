from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.entities.permission import Permission


class PermissionRepository(ABC):
    """Repositorio abstracto para gestión de permisos"""

    @abstractmethod
    async def create(self, permission: Permission) -> Permission:
        """Crear un nuevo permiso"""
        pass

    @abstractmethod
    async def get_by_id(self, permission_id: int) -> Optional[Permission]:
        """Obtener un permiso por su ID"""
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Permission]:
        """Obtener un permiso por su nombre (resource.action)"""
        pass

    @abstractmethod
    async def get_all(
        self,
        only_active: bool = True,
        resource: Optional[str] = None,
        category: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Permission]:
        """Obtener todos los permisos con filtros y paginación"""
        pass

    @abstractmethod
    async def get_by_resource(self, resource: str) -> List[Permission]:
        """Obtener todos los permisos de un recurso específico"""
        pass

    @abstractmethod
    async def get_by_category(self, category: str) -> List[Permission]:
        """Obtener todos los permisos de una categoría"""
        pass

    @abstractmethod
    async def update(self, permission: Permission) -> Optional[Permission]:
        """Actualizar un permiso existente"""
        pass

    @abstractmethod
    async def delete(self, permission_id: int) -> bool:
        """
        Eliminar un permiso
        Retorna True si se eliminó, False en caso contrario
        """
        pass

    @abstractmethod
    async def count(
        self,
        only_active: bool = True,
        resource: Optional[str] = None,
        category: Optional[str] = None
    ) -> int:
        """Contar total de permisos con filtros"""
        pass

    @abstractmethod
    async def exists_by_name(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Verificar si existe un permiso con el nombre dado"""
        pass

    @abstractmethod
    async def get_by_role_id(self, role_id: int) -> List[Permission]:
        """Obtener todos los permisos asignados a un rol"""
        pass

    @abstractmethod
    async def assign_to_role(self, role_id: int, permission_ids: List[int]) -> bool:
        """Asignar múltiples permisos a un rol"""
        pass

    @abstractmethod
    async def remove_from_role(self, role_id: int, permission_ids: List[int]) -> bool:
        """Remover múltiples permisos de un rol"""
        pass

    @abstractmethod
    async def sync_role_permissions(self, role_id: int, permission_ids: List[int]) -> bool:
        """Sincronizar permisos de un rol (reemplazar todos)"""
        pass
