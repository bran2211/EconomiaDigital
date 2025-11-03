import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_database, get_current_user
from app.domain.entities.user import User
from app.domain.entities.permission import Permission
from app.schemas.permission import (
    PermissionCreate,
    PermissionUpdate,
    PermissionOut,
    PermissionListResponse,
    PermissionCountResponse,
    PermissionsByResourceResponse,
    RolePermissionsUpdate,
    RolePermissionsResponse
)
from app.infrastructure.repositories.permission_repository_impl import PermissionRepositoryImpl
from app.infrastructure.repositories.role_repository_impl import RoleRepositoryImpl

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/permissions", tags=["permissions"])


def get_permission_repository(db: AsyncSession = Depends(get_database)):
    """Dependency para obtener el repositorio de permisos"""
    return PermissionRepositoryImpl(db)


def get_role_repository(db: AsyncSession = Depends(get_database)):
    """Dependency para obtener el repositorio de roles"""
    return RoleRepositoryImpl(db)


@router.post("/", response_model=PermissionOut, status_code=status.HTTP_201_CREATED)
async def create_permission(
    permission_data: PermissionCreate,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Crear un nuevo permiso.

    Solo usuarios admin pueden crear permisos.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo administradores pueden crear permisos"
            )

        # El nombre se genera automáticamente como resource.action
        permission_name = f"{permission_data.resource}.{permission_data.action}"

        # Verificar que no existe un permiso con el mismo nombre
        exists = await permission_repo.exists_by_name(permission_name)
        if exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ya existe un permiso '{permission_name}'"
            )

        # Crear entidad de dominio
        permission = Permission(
            name=permission_name,
            display_name=permission_data.display_name,
            description=permission_data.description,
            resource=permission_data.resource,
            action=permission_data.action,
            is_active=permission_data.is_active,
            category=permission_data.category
        )

        # Crear permiso
        permission_created = await permission_repo.create(permission)
        await db.commit()

        logger.info(f"Permiso creado: {permission_created.name} por usuario {current_user.id}")

        return PermissionOut.model_validate(permission_created)

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error al crear permiso: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al crear permiso"
        )


@router.get("/", response_model=PermissionListResponse)
async def get_permissions(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(50, ge=1, le=200, description="Permisos por página"),
    only_active: bool = Query(True, description="Solo permisos activos"),
    resource: Optional[str] = Query(None, description="Filtrar por recurso"),
    category: Optional[str] = Query(None, description="Filtrar por categoría"),
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository)
):
    """
    Obtener lista de permisos con paginación y filtros.

    Cualquier usuario autenticado puede ver permisos.
    """
    try:
        skip = (page - 1) * limit
        permissions = await permission_repo.get_all(
            only_active=only_active,
            resource=resource,
            category=category,
            skip=skip,
            limit=limit
        )
        total = await permission_repo.count(
            only_active=only_active,
            resource=resource,
            category=category
        )

        return PermissionListResponse(
            permissions=[PermissionOut.model_validate(perm) for perm in permissions],
            total=total,
            page=page,
            limit=limit
        )

    except Exception as e:
        logger.error(f"Error al obtener permisos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener permisos"
        )


@router.get("/count", response_model=PermissionCountResponse)
async def count_permissions(
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository)
):
    """Contar permisos activos e inactivos"""
    try:
        total = await permission_repo.count(only_active=False)
        active = await permission_repo.count(only_active=True)
        inactive = total - active

        return PermissionCountResponse(
            total=total,
            active=active,
            inactive=inactive
        )

    except Exception as e:
        logger.error(f"Error al contar permisos: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al contar permisos"
        )


@router.get("/by-resource/{resource}", response_model=PermissionsByResourceResponse)
async def get_permissions_by_resource(
    resource: str,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository)
):
    """Obtener todos los permisos de un recurso específico"""
    try:
        permissions = await permission_repo.get_by_resource(resource)

        return PermissionsByResourceResponse(
            resource=resource,
            permissions=[PermissionOut.model_validate(perm) for perm in permissions],
            count=len(permissions)
        )

    except Exception as e:
        logger.error(f"Error al obtener permisos del recurso {resource}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener permisos"
        )


@router.get("/{permission_id}", response_model=PermissionOut)
async def get_permission(
    permission_id: int,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository)
):
    """Obtener un permiso por su ID"""
    try:
        permission = await permission_repo.get_by_id(permission_id)

        if not permission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Permiso con ID {permission_id} no encontrado"
            )

        return PermissionOut.model_validate(permission)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener permiso {permission_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener permiso"
        )


@router.put("/{permission_id}", response_model=PermissionOut)
async def update_permission(
    permission_id: int,
    permission_data: PermissionUpdate,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Actualizar un permiso existente.

    Solo usuarios admin pueden actualizar permisos.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo administradores pueden actualizar permisos"
            )

        # Obtener permiso existente
        permission = await permission_repo.get_by_id(permission_id)
        if not permission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Permiso con ID {permission_id} no encontrado"
            )

        # Actualizar campos proporcionados
        if permission_data.display_name is not None:
            permission.display_name = permission_data.display_name
        if permission_data.description is not None:
            permission.description = permission_data.description
        if permission_data.resource is not None:
            permission.resource = permission_data.resource
        if permission_data.action is not None:
            permission.action = permission_data.action
        if permission_data.is_active is not None:
            permission.is_active = permission_data.is_active
        if permission_data.category is not None:
            permission.category = permission_data.category

        # Recalcular nombre si cambiaron resource o action
        if permission_data.resource or permission_data.action:
            new_name = f"{permission.resource}.{permission.action}"
            if new_name != permission.name:
                # Verificar que no exista
                exists = await permission_repo.exists_by_name(new_name, exclude_id=permission_id)
                if exists:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Ya existe un permiso '{new_name}'"
                    )
                permission.name = new_name

        # Actualizar permiso
        permission_updated = await permission_repo.update(permission)
        await db.commit()

        logger.info(f"Permiso actualizado: {permission_id} por usuario {current_user.id}")

        return PermissionOut.model_validate(permission_updated)

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error al actualizar permiso {permission_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar permiso"
        )


@router.delete("/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_permission(
    permission_id: int,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Eliminar un permiso.

    Solo usuarios admin pueden eliminar permisos.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo administradores pueden eliminar permisos"
            )

        # Obtener permiso para verificar
        permission = await permission_repo.get_by_id(permission_id)
        if not permission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Permiso con ID {permission_id} no encontrado"
            )

        # Eliminar permiso
        deleted = await permission_repo.delete(permission_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo eliminar el permiso"
            )

        await db.commit()

        logger.info(f"Permiso eliminado: {permission_id} por usuario {current_user.id}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar permiso {permission_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al eliminar permiso"
        )


# ====================================================================
# ENDPOINTS PARA GESTIONAR PERMISOS DE ROLES
# ====================================================================

@router.get("/role/{role_id}", response_model=RolePermissionsResponse)
async def get_role_permissions(
    role_id: int,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository)
):
    """Obtener todos los permisos asignados a un rol"""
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

        return RolePermissionsResponse(
            role_id=role_id,
            role_name=role.name,
            permissions=[PermissionOut.model_validate(perm) for perm in permissions],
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


@router.put("/role/{role_id}/sync", response_model=RolePermissionsResponse)
async def sync_role_permissions(
    role_id: int,
    permissions_data: RolePermissionsUpdate,
    current_user: User = Depends(get_current_user),
    permission_repo: PermissionRepositoryImpl = Depends(get_permission_repository),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Sincronizar permisos de un rol (reemplazar todos).

    Solo usuarios admin pueden gestionar permisos de roles.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo administradores pueden gestionar permisos de roles"
            )

        # Verificar que el rol existe
        role = await role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        # Sincronizar permisos
        await permission_repo.sync_role_permissions(role_id, permissions_data.permission_ids)
        await db.commit()

        # Obtener permisos actualizados
        permissions = await permission_repo.get_by_role_id(role_id)

        logger.info(f"Permisos sincronizados para rol {role_id} por usuario {current_user.id}")

        return RolePermissionsResponse(
            role_id=role_id,
            role_name=role.name,
            permissions=[PermissionOut.model_validate(perm) for perm in permissions],
            total=len(permissions)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al sincronizar permisos del rol {role_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al sincronizar permisos"
        )
