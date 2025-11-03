import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_database, get_current_user, require_permission
from app.domain.entities.user import User
from app.domain.entities.role import Role
from app.schemas.role import (
    RoleCreate,
    RoleUpdate,
    RoleOut,
    RoleListResponse,
    RoleCountResponse
)
from app.infrastructure.repositories.role_repository_impl import RoleRepositoryImpl

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/roles", tags=["roles"])


def get_role_repository(db: AsyncSession = Depends(get_database)):
    """Dependency para obtener el repositorio de roles"""
    return RoleRepositoryImpl(db)


@router.post("/", response_model=RoleOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("roles.create"))])
async def create_role(
    role_data: RoleCreate,
    current_user: User = Depends(get_current_user),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Crear un nuevo rol - Requires permission: roles.create
    """
    try:

        # Verificar que no existe un rol con el mismo nombre
        exists = await role_repo.exists_by_name(role_data.name)
        if exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ya existe un rol con el nombre '{role_data.name}'"
            )

        # Crear entidad de dominio
        role = Role(
            name=role_data.name,
            display_name=role_data.display_name,
            description=role_data.description,
            is_active=role_data.is_active,
            is_system=role_data.is_system,
            permissions=role_data.permissions
        )

        # Crear rol
        role_created = await role_repo.create(role)
        await db.commit()

        logger.info(f"Rol creado: {role_created.name} por usuario {current_user.id}")

        return RoleOut.model_validate(role_created)

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error al crear rol: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al crear rol"
        )


@router.get("/", response_model=RoleListResponse, dependencies=[Depends(require_permission("roles.read"))])
async def get_roles(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(50, ge=1, le=100, description="Roles por página"),
    only_active: bool = Query(True, description="Solo roles activos"),
    current_user: User = Depends(get_current_user),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository)
):
    """
    Obtener lista de roles con paginación - Requires permission: roles.read
    """
    try:
        skip = (page - 1) * limit
        roles = await role_repo.get_all(only_active=only_active, skip=skip, limit=limit)
        total = await role_repo.count(only_active=only_active)

        return RoleListResponse(
            roles=[RoleOut.model_validate(role) for role in roles],
            total=total,
            page=page,
            limit=limit
        )

    except Exception as e:
        logger.error(f"Error al obtener roles: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener roles"
        )


@router.get("/count", response_model=RoleCountResponse)
async def count_roles(
    current_user: User = Depends(get_current_user),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository)
):
    """
    Contar roles activos e inactivos.
    """
    try:
        total = await role_repo.count(only_active=False)
        active = await role_repo.count(only_active=True)
        inactive = total - active

        return RoleCountResponse(
            total=total,
            active=active,
            inactive=inactive
        )

    except Exception as e:
        logger.error(f"Error al contar roles: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al contar roles"
        )


@router.get("/{role_id}", response_model=RoleOut)
async def get_role(
    role_id: int,
    current_user: User = Depends(get_current_user),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository)
):
    """
    Obtener un rol por su ID.
    """
    try:
        role = await role_repo.get_by_id(role_id)

        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        return RoleOut.model_validate(role)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener rol {role_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener rol"
        )


@router.get("/name/{role_name}", response_model=RoleOut)
async def get_role_by_name(
    role_name: str,
    current_user: User = Depends(get_current_user),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository)
):
    """
    Obtener un rol por su nombre.
    """
    try:
        role = await role_repo.get_by_name(role_name)

        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol '{role_name}' no encontrado"
            )

        return RoleOut.model_validate(role)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener rol por nombre {role_name}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener rol"
        )


@router.put("/{role_id}", response_model=RoleOut, dependencies=[Depends(require_permission("roles.update"))])
async def update_role(
    role_id: int,
    role_data: RoleUpdate,
    current_user: User = Depends(get_current_user),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Actualizar un rol existente - Requires permission: roles.update
    """
    try:

        # Obtener rol existente
        role = await role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        # Verificar que no se está actualizando un rol del sistema con ciertos campos
        if role.is_system and role_data.name is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede cambiar el nombre de un rol del sistema"
            )

        # Verificar nombre único si se está actualizando
        if role_data.name is not None and role_data.name != role.name:
            exists = await role_repo.exists_by_name(role_data.name, exclude_id=role_id)
            if exists:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Ya existe un rol con el nombre '{role_data.name}'"
                )

        # Actualizar campos proporcionados
        if role_data.name is not None:
            role.name = role_data.name
        if role_data.display_name is not None:
            role.display_name = role_data.display_name
        if role_data.description is not None:
            role.description = role_data.description
        if role_data.is_active is not None:
            role.is_active = role_data.is_active
        if role_data.permissions is not None:
            role.permissions = role_data.permissions

        # Actualizar rol
        role_updated = await role_repo.update(role)
        await db.commit()

        logger.info(f"Rol actualizado: {role_id} por usuario {current_user.id}")

        return RoleOut.model_validate(role_updated)

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error al actualizar rol {role_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar rol"
        )


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_permission("roles.delete"))])
async def delete_role(
    role_id: int,
    current_user: User = Depends(get_current_user),
    role_repo: RoleRepositoryImpl = Depends(get_role_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Eliminar un rol - Requires permission: roles.delete

    No se pueden eliminar roles del sistema ni roles con usuarios asignados.
    """
    try:

        # Obtener rol para verificar
        role = await role_repo.get_by_id(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {role_id} no encontrado"
            )

        if role.is_system:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede eliminar un rol del sistema"
            )

        # Eliminar rol
        deleted = await role_repo.delete(role_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo eliminar el rol. Puede tener usuarios asignados."
            )

        await db.commit()

        logger.info(f"Rol eliminado: {role_id} por usuario {current_user.id}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar rol {role_id}: {e}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al eliminar rol"
        )
