from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_user_repository, get_current_user, require_permission, get_database
from app.domain.repositories.user_repository import UserRepository
from app.domain.entities.user import User
from app.schemas.user import (
    UserCreate,
    UserResponse,
    UserUpdate,
    UserPaginatedResponse,
    UserStatusResponse,
    UserPasswordChange,
    UserListParams,
    UserRole,
    UserBranchPaginatedResponse
)
from app.use_cases.user_use_cases import UserUseCase
from app.core.jwt_service import jwt_service

router = APIRouter(prefix="/users", tags=["Users"])


def get_user_use_case(
    user_repository: UserRepository = Depends(get_user_repository),
    session: AsyncSession = Depends(get_database),
) -> UserUseCase:
    return UserUseCase(user_repository, session)


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("users.create"))])
async def create_user(
    user_data: UserCreate,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserResponse:
    """
    Create a new user - Requires permission: users.create
    """
    return await user_use_case.create_user(user_data)


@router.post("/register", response_model=UserResponse)
async def register_user(
    user_data: UserCreate,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserResponse:
    """
    Register a new user (alias for create_user)
    """
    return await user_use_case.create_user(user_data)


@router.get("/", response_model=UserPaginatedResponse, dependencies=[Depends(require_permission("users.read"))])
async def get_users(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(10, ge=1, le=100, description="Usuarios por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en nombre y email"),
    role: Optional[UserRole] = Query(None, description="Filtrar por rol"),
    is_active: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    branch_id: Optional[int] = Query(None, description="Filtrar por sucursal"),
    include_deleted: bool = Query(False, description="Incluir usuarios eliminados"),
    order_by: str = Query("created_at", pattern="^(id|email|username|first_name|last_name|role|is_active|created_at|updated_at)$"),
    order_direction: str = Query("desc", pattern="^(asc|desc)$"),
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserPaginatedResponse:
    """
    Get paginated users with filters - Requires permission: users.read
    """
    params = UserListParams(
        page=page,
        limit=limit,
        search=search,
        role=role,
        is_active=is_active,
        branch_id=branch_id,
        include_deleted=include_deleted,
        order_by=order_by,
        order_direction=order_direction
    )
    return await user_use_case.get_users_paginated(params)


@router.get("/deleted", response_model=UserPaginatedResponse)
async def get_deleted_users(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(10, ge=1, le=100, description="Usuarios por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en nombre y email"),
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserPaginatedResponse:
    """
    Get paginated deleted users
    """
    return await user_use_case.get_deleted_users(page=page, limit=limit, search=search)


@router.get("/with-branches", response_model=UserBranchPaginatedResponse)
async def get_users_with_branches(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(10, ge=1, le=100, description="Usuarios por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en nombre y email"),
    role: Optional[UserRole] = Query(None, description="Filtrar por rol"),
    is_active: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    branch_id: Optional[int] = Query(None, description="Filtrar por sucursal"),
    include_deleted: bool = Query(False, description="Incluir usuarios eliminados"),
    order_by: str = Query("created_at", pattern="^(id|email|username|first_name|last_name|role|is_active|created_at|updated_at)$"),
    order_direction: str = Query("desc", pattern="^(asc|desc)$"),
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserBranchPaginatedResponse:
    """
    Get paginated users with their branches information
    """
    params = UserListParams(
        page=page,
        limit=limit,
        search=search,
        role=role,
        is_active=is_active,
        branch_id=branch_id,
        include_deleted=include_deleted,
        order_by=order_by,
        order_direction=order_direction
    )
    return await user_use_case.get_users_with_branches(params)


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserResponse:
    """
    Get current authenticated user profile
    """
    # Convertir entidad User a UserResponse
    user_response = await user_use_case.get_user_by_id(current_user.id)
    if not user_response:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    return user_response


@router.post("/me/change-password", response_model=UserStatusResponse)
async def change_current_user_password(
    password_data: UserPasswordChange,
    current_user: User = Depends(get_current_user),
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserStatusResponse:
    """
    Change current user's password
    """
    return await user_use_case.change_password(current_user.id, password_data)


@router.get("/{user_id}", response_model=UserResponse, dependencies=[Depends(require_permission("users.read"))])
async def get_user(
    user_id: int,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserResponse:
    """
    Get user by ID - Requires permission: users.read
    """
    user = await user_use_case.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    return user


@router.put("/{user_id}", response_model=UserResponse, dependencies=[Depends(require_permission("users.update"))])
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserResponse:
    """
    Update user - Requires permission: users.update
    """
    return await user_use_case.update_user(user_id, user_data)


@router.delete("/{user_id}", response_model=UserStatusResponse, dependencies=[Depends(require_permission("users.delete"))])
async def soft_delete_user(
    user_id: int,
    deleted_by: int = Query(..., description="ID del usuario que elimina"),
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserStatusResponse:
    """
    Soft delete user - Requires permission: users.delete
    """
    return await user_use_case.soft_delete_user(user_id, deleted_by)


@router.patch("/{user_id}/restore", response_model=UserStatusResponse)
async def restore_user(
    user_id: int,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserStatusResponse:
    """
    Restore soft deleted user
    """
    return await user_use_case.restore_user(user_id)


@router.patch("/{user_id}/activate", response_model=UserStatusResponse)
async def activate_user(
    user_id: int,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserStatusResponse:
    """
    Activate user
    """
    return await user_use_case.activate_user(user_id)


@router.patch("/{user_id}/deactivate", response_model=UserStatusResponse)
async def deactivate_user(
    user_id: int,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserStatusResponse:
    """
    Deactivate user
    """
    return await user_use_case.deactivate_user(user_id)


@router.patch("/{user_id}/password", response_model=UserStatusResponse)
async def change_password(
    user_id: int,
    password_data: UserPasswordChange,
    user_use_case: UserUseCase = Depends(get_user_use_case),
) -> UserStatusResponse:
    """
    Change user password
    """
    return await user_use_case.change_password(user_id, password_data)
