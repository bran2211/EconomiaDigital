import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_database, get_current_user
from app.domain.entities.user import User
from app.schemas.role_permission import (
    RolePermissionAssign,
    RolePermissionRevoke,
    RolePermissionsListResponse,
    AssignPermissionsResponse,
    RevokePermissionsResponse
)
from app.schemas.permission import PermissionOut
from app.infrastructure.repositories.permission_repository_impl import PermissionRepositoryImpl
from app.infrastructure.repositories.role_repository_impl import RoleRepositoryImpl

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/role-permissions", tags=["role-permissions"])


def get_permission_repository(db: AsyncSession = Depends(get_database)):
    """Dependency para obtener el repositorio de permisos"""
    return PermissionRepositoryImpl(db)


def get_role_repository(db: AsyncSession = Depends(get_database)):
    """Dependency para obtener el repositorio de roles"""
    return RoleRepositoryImpl(db)


@router.get("/{role_id}", response_model=RolePermissionsListResponse)
async def get_role_permissions(
    role_id: int,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository)
):
    """
    Obtener todos los permisos asignados a un rol específico.

    Cualquier usuario autenticado puede consultar.
    """
    try:
        # Verificar que el rol existe
        role = await role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        # Obtener permisos del rol
        permissions = await permission_repo.get_by_role_id(role_id)

        return RolePermissionsListResponse(
            role_id=role_id,
            role_name=role.name,
            permissions=[
                {
                    "id": perm.id,
                    "name": perm.name,
                    "display_name": perm.display_name,
                    "description": perm.description,
                    "resource": perm.resource,
                    "action": perm.action,
                    "category": perm.category
                }
                for perm in permissions
            ],
            total=len(permissions)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener permisos del rol {role_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener permisos del rol"
        )


@router.post("/{role_id}/assign", response_model=AssignPermissionsResponse)
async def assign_permissions_to_role(
    role_id: int,
    data: RolePermissionAssign,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Asignar permisos adicionales a un rol (sin eliminar los existentes).

    Solo usuarios admin pueden asignar permisos.
    Valida que el rol y todos los permisos existan antes de asignar.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo administradores pueden asignar permisos a roles"
            )

        # Verificar que el rol existe
        role = await role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        # Validar que todos los permisos existen
        invalid_permissions = []
        for permission_id in data.permission_ids:
            permission = await permission_repo.get_by_id(permission_id)
            if not permission:
                invalid_permissions.append(permission_id)

        if invalid_permissions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Permisos no encontrados: {invalid_permissions}"
            )

        # Asignar permisos
        await permission_repo.assign_to_role(role_id, data.permission_ids)
        await db.commit()

        logger.info(
            f"Permisos asignados al rol {role_id} ({role.name}) "
            f"por usuario {current_user.id}: {data.permission_ids}"
        )

        return AssignPermissionsResponse(
            role_id=role_id,
            role_name=role.name,
            assigned_permissions=data.permission_ids,
            total_assigned=len(data.permission_ids),
            message=f"Se asignaron {len(data.permission_ids)} permiso(s) al rol '{role.display_name}'"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al asignar permisos al rol {role_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al asignar permisos al rol"
        )


@router.delete("/{role_id}/revoke", response_model=RevokePermissionsResponse)
async def revoke_permissions_from_role(
    role_id: int,
    data: RolePermissionRevoke,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Revocar permisos específicos de un rol.

    Solo usuarios admin pueden revocar permisos.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo administradores pueden revocar permisos de roles"
            )

        # Verificar que el rol existe
        role = await role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        # Revocar permisos
        revoked = await permission_repo.remove_from_role(role_id, data.permission_ids)

        if not revoked:
            logger.warning(f"No se revocaron permisos del rol {role_id} (quizás no estaban asignados)")

        await db.commit()

        logger.info(
            f"Permisos revocados del rol {role_id} ({role.name}) "
            f"por usuario {current_user.id}: {data.permission_ids}"
        )

        return RevokePermissionsResponse(
            role_id=role_id,
            role_name=role.name,
            revoked_permissions=data.permission_ids,
            total_revoked=len(data.permission_ids),
            message=f"Se revocaron {len(data.permission_ids)} permiso(s) del rol '{role.display_name}'"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al revocar permisos del rol {role_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al revocar permisos del rol"
        )


@router.put("/{role_id}/sync", response_model=RolePermissionsListResponse)
async def sync_role_permissions(
    role_id: int,
    data: RolePermissionAssign,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Sincronizar permisos de un rol (reemplazar todos los permisos existentes).

    Solo usuarios admin pueden sincronizar permisos.
    ADVERTENCIA: Esto eliminará todos los permisos actuales y asignará solo los proporcionados.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo administradores pueden sincronizar permisos de roles"
            )

        # Verificar que el rol existe
        role = await role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        # Validar que todos los permisos existen
        invalid_permissions = []
        for permission_id in data.permission_ids:
            permission = await permission_repo.get_by_id(permission_id)
            if not permission:
                invalid_permissions.append(permission_id)

        if invalid_permissions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Permisos no encontrados: {invalid_permissions}"
            )

        # Sincronizar permisos (reemplazar todos)
        await permission_repo.sync_role_permissions(role_id, data.permission_ids)
        await db.commit()

        # Obtener permisos actualizados
        permissions = await permission_repo.get_by_role_id(role_id)

        logger.info(
            f"Permisos sincronizados para rol {role_id} ({role.name}) "
            f"por usuario {current_user.id}. Total: {len(permissions)}"
        )

        return RolePermissionsListResponse(
            role_id=role_id,
            role_name=role.name,
            permissions=[
                {
                    "id": perm.id,
                    "name": perm.name,
                    "display_name": perm.display_name,
                    "description": perm.description,
                    "resource": perm.resource,
                    "action": perm.action,
                    "category": perm.category
                }
                for perm in permissions
            ],
            total=len(permissions)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al sincronizar permisos del rol {role_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al sincronizar permisos del rol"
        )
