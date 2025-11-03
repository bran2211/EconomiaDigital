"""
Servicio de autorización para gestionar permisos de usuarios
"""
import logging
from typing import List, Set
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import User
from app.infrastructure.repositories.role_repository_impl import RoleRepositoryImpl
from app.infrastructure.repositories.permission_repository_impl import PermissionRepositoryImpl

logger = logging.getLogger(__name__)


class AuthorizationService:
    """Servicio para verificar permisos de usuarios"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.role_repository = RoleRepositoryImpl(session)
        self.permission_repository = PermissionRepositoryImpl(session)

    async def get_user_permissions(self, user: User) -> Set[str]:
        """
        Obtener todos los permisos de un usuario basándose en su rol

        Returns:
            Set de strings en formato "resource.action" (ej: "users.create", "products.read")
        """
        permissions = set()

        # Si el usuario tiene role_id (sistema nuevo de roles)
        if hasattr(user, 'role_id') and user.role_id:
            try:
                # Obtener permisos del rol
                role_permissions = await self.permission_repository.get_by_role_id(user.role_id)

                for perm in role_permissions:
                    # Formato: "resource.action"
                    permission_name = f"{perm.resource}.{perm.action}"
                    permissions.add(permission_name)

                logger.info(f"Usuario {user.id} tiene {len(permissions)} permisos del rol {user.role_id}")
            except Exception as e:
                logger.error(f"Error al obtener permisos del usuario {user.id}: {e}")

        # Fallback: si es admin antiguo, dar todos los permisos
        # El role puede venir como "admin", "ADMIN", UserRole.ADMIN, o "UserRole.ADMIN"
        if hasattr(user, 'role'):
            role_str = str(user.role).upper() if user.role else ""
            # Verificar si contiene "ADMIN" en cualquier formato
            if "ADMIN" in role_str:
                logger.info(f"Usuario {user.id} es ADMIN (role={user.role}), otorgando permisos completos")
                permissions.add("*.*")  # Wildcard para admin

        return permissions

    async def user_has_permission(self, user: User, required_permission: str) -> bool:
        """
        Verificar si un usuario tiene un permiso específico

        Args:
            user: Usuario a verificar
            required_permission: Permiso requerido en formato "resource.action"

        Returns:
            True si el usuario tiene el permiso, False caso contrario
        """
        user_permissions = await self.get_user_permissions(user)

        # Admin tiene todos los permisos
        if "*.*" in user_permissions:
            return True

        # Verificar permiso exacto
        if required_permission in user_permissions:
            return True

        # Verificar wildcard por recurso (ej: "users.*" permite "users.create")
        resource = required_permission.split(".")[0] if "." in required_permission else ""
        if f"{resource}.*" in user_permissions:
            return True

        return False

    async def user_has_any_permission(self, user: User, required_permissions: List[str]) -> bool:
        """
        Verificar si un usuario tiene al menos uno de los permisos especificados

        Args:
            user: Usuario a verificar
            required_permissions: Lista de permisos requeridos

        Returns:
            True si el usuario tiene al menos un permiso, False caso contrario
        """
        for permission in required_permissions:
            if await self.user_has_permission(user, permission):
                return True
        return False

    async def user_has_all_permissions(self, user: User, required_permissions: List[str]) -> bool:
        """
        Verificar si un usuario tiene todos los permisos especificados

        Args:
            user: Usuario a verificar
            required_permissions: Lista de permisos requeridos

        Returns:
            True si el usuario tiene todos los permisos, False caso contrario
        """
        for permission in required_permissions:
            if not await self.user_has_permission(user, permission):
                return False
        return True
