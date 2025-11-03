from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_service import auth_service
from app.domain.entities.user import User, UserRole
from app.domain.repositories.user_repository import UserRepository
from app.schemas.user import (
    UserCreate,
    UserResponse,
    UserUpdate,
    UserPaginatedResponse,
    UserPasswordChange,
    UserStatusResponse,
    UserListParams,
    UserBranchPaginatedResponse,
    UserWithBranchesResponse
)


class UserUseCase:
    def __init__(self, user_repository: UserRepository, session: Optional[AsyncSession] = None):
        self.user_repository = user_repository
        self.session = session

    async def _get_role_name(self, role_id: Optional[int]) -> Optional[str]:
        """Obtener el nombre del rol por su ID"""
        if not role_id or not self.session:
            return None

        try:
            query = text("SELECT display_name FROM roles WHERE id = :role_id")
            result = await self.session.execute(query, {"role_id": role_id})
            row = result.first()
            return row[0] if row else None
        except Exception:
            return None

    async def create_user(self, user_data: UserCreate) -> UserResponse:
        """Create a new user"""
        # Check if email already exists
        if await self.user_repository.email_exists(user_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está registrado"
            )

        # Check if username already exists
        if await self.user_repository.username_exists(user_data.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El nombre de usuario ya está en uso"
            )

        # Hash password
        password_hash = auth_service.get_password_hash(user_data.password)

        # Create user entity
        user = User(
            email=user_data.email,
            username=user_data.username,
            password_hash=password_hash,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            role=user_data.role,
            is_active=True,
            created_at=datetime.utcnow(),
        )

        # Save to database
        created_user = await self.user_repository.create(user)

        # Obtener el nombre del rol si tiene role_id
        role_name = await self._get_role_name(created_user.role_id) if created_user.role_id else None

        return UserResponse(
            id=created_user.id,
            email=created_user.email,
            username=created_user.username,
            first_name=created_user.first_name,
            last_name=created_user.last_name,
            phone=created_user.phone,
            role=created_user.role,
            role_id=created_user.role_id,
            role_name=role_name,
            is_active=created_user.is_active,
            deleted_at=created_user.deleted_at,
            deleted_by=created_user.deleted_by,
            created_at=created_user.created_at,
            updated_at=created_user.updated_at,
        )

    async def get_user_by_id(self, user_id: int) -> Optional[UserResponse]:
        """Get user by ID"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            return None

        # Obtener el nombre del rol si tiene role_id
        role_name = await self._get_role_name(user.role_id) if user.role_id else None

        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            role=user.role,
            role_id=user.role_id,
            role_name=role_name,
            is_active=user.is_active,
            deleted_at=user.deleted_at,
            deleted_by=user.deleted_by,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    async def update_user(self, user_id: int, user_data: UserUpdate) -> UserResponse:
        """Update user"""
        user = await self.user_repository.get_by_id(user_id)
        if not user or user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Check if email already exists (excluding current user)
        if user_data.email and user_data.email != user.email:
            if await self.user_repository.email_exists(user_data.email, exclude_id=user_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El email ya está en uso"
                )

        # Check if username already exists (excluding current user)
        if user_data.username and user_data.username != user.username:
            if await self.user_repository.username_exists(user_data.username, exclude_id=user_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El nombre de usuario ya está en uso"
                )

        # Update fields
        if user_data.email:
            user.email = user_data.email
        if user_data.username:
            user.username = user_data.username
        if user_data.first_name:
            user.first_name = user_data.first_name
        if user_data.last_name:
            user.last_name = user_data.last_name
        if user_data.phone is not None:
            user.phone = user_data.phone
        if user_data.role:
            user.role = user_data.role
        if user_data.role_id is not None:
            # Actualizar role_id del nuevo sistema de roles
            user.role_id = user_data.role_id
        if user_data.is_active is not None:
            user.is_active = user_data.is_active

        user.updated_at = datetime.utcnow()

        updated_user = await self.user_repository.update(user)

        # Obtener el nombre del rol si tiene role_id
        role_name = await self._get_role_name(updated_user.role_id) if updated_user.role_id else None

        return UserResponse(
            id=updated_user.id,
            email=updated_user.email,
            username=updated_user.username,
            first_name=updated_user.first_name,
            last_name=updated_user.last_name,
            phone=updated_user.phone,
            role=updated_user.role,
            role_id=updated_user.role_id,
            role_name=role_name,
            is_active=updated_user.is_active,
            deleted_at=updated_user.deleted_at,
            deleted_by=updated_user.deleted_by,
            created_at=updated_user.created_at,
            updated_at=updated_user.updated_at,
        )

    async def get_users_paginated(self, params: UserListParams) -> UserPaginatedResponse:
        """Get paginated users with filters"""
        # If branch_id is provided, use branch-specific pagination
        if params.branch_id:
            result = await self.user_repository.get_paginated_by_branch(
                branch_id=params.branch_id,
                page=params.page,
                limit=params.limit,
                search=params.search,
                role=params.role,
                is_active=params.is_active,
                include_deleted=params.include_deleted,
                order_by=params.order_by,
                order_direction=params.order_direction
            )
        else:
            result = await self.user_repository.get_paginated(
                page=params.page,
                limit=params.limit,
                search=params.search,
                role=params.role,
                is_active=params.is_active,
                include_deleted=params.include_deleted,
                order_by=params.order_by,
                order_direction=params.order_direction
            )

        # Construir la lista de usuarios con sus nombres de rol
        users = []
        for user in result["users"]:
            role_name = await self._get_role_name(user.role_id) if user.role_id else None
            users.append(UserResponse(
                id=user.id,
                email=user.email,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                phone=user.phone,
                role=user.role,
                role_id=user.role_id,
                role_name=role_name,
                is_active=user.is_active,
                deleted_at=user.deleted_at,
                deleted_by=user.deleted_by,
                created_at=user.created_at,
                updated_at=user.updated_at,
            ))

        return UserPaginatedResponse(
            users=users,
            pagination=result["pagination"]
        )

    async def soft_delete_user(self, user_id: int, deleted_by: int) -> UserStatusResponse:
        """Soft delete user"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        if user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario ya está eliminado"
            )

        success = await self.user_repository.soft_delete(user_id, deleted_by)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo eliminar el usuario"
            )

        return UserStatusResponse(
            success=True,
            message="Usuario eliminado exitosamente"
        )

    async def restore_user(self, user_id: int) -> UserStatusResponse:
        """Restore soft deleted user"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        if not user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario no está eliminado"
            )

        success = await self.user_repository.restore(user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo restaurar el usuario"
            )

        return UserStatusResponse(
            success=True,
            message="Usuario restaurado exitosamente"
        )

    async def get_deleted_users(self, page: int = 1, limit: int = 10, search: Optional[str] = None) -> UserPaginatedResponse:
        """Get paginated deleted users"""
        result = await self.user_repository.get_deleted_users(
            page=page,
            limit=limit,
            search=search
        )

        users = []
        for user in result["users"]:
            role_name = await self._get_role_name(user.role_id) if user.role_id else None
            users.append(UserResponse(
                id=user.id,
                email=user.email,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                phone=user.phone,
                role=user.role,
                role_id=user.role_id,
                role_name=role_name,
                is_active=user.is_active,
                deleted_at=user.deleted_at,
                deleted_by=user.deleted_by,
                created_at=user.created_at,
                updated_at=user.updated_at,
            ))
        
        return UserPaginatedResponse(
            users=users,
            pagination=result["pagination"]
        )

    async def activate_user(self, user_id: int) -> UserStatusResponse:
        """Activate user"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        if user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede activar un usuario eliminado. Primero restaurarlo."
            )

        if user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario ya está activo"
            )

        user.is_active = True
        user.updated_at = datetime.utcnow()
        await self.user_repository.update(user)

        return UserStatusResponse(
            success=True,
            message="Usuario activado exitosamente"
        )

    async def deactivate_user(self, user_id: int) -> UserStatusResponse:
        """Deactivate user"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        if user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede desactivar un usuario eliminado"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario ya está inactivo"
            )

        user.is_active = False
        user.updated_at = datetime.utcnow()
        await self.user_repository.update(user)

        return UserStatusResponse(
            success=True,
            message="Usuario desactivado exitosamente"
        )

    async def change_password(self, user_id: int, password_data: UserPasswordChange) -> UserStatusResponse:
        """Change user password"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        if user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede cambiar la contraseña de un usuario eliminado"
            )

        # Verify current password
        if not auth_service.verify_password(password_data.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Contraseña actual incorrecta"
            )

        # Hash new password
        new_password_hash = auth_service.get_password_hash(password_data.new_password)
        user.password_hash = new_password_hash
        user.updated_at = datetime.utcnow()
        
        await self.user_repository.update(user)

        return UserStatusResponse(
            success=True,
            message="Contraseña cambiada exitosamente"
        )

    async def get_users_with_branches(self, params: UserListParams) -> UserBranchPaginatedResponse:
        """Get paginated users with their branches information"""
        result = await self.user_repository.get_users_with_branches(
            page=params.page,
            limit=params.limit,
            search=params.search,
            branch_id=params.branch_id,
            role=params.role,
            is_active=params.is_active,
            include_deleted=params.include_deleted,
            order_by=params.order_by,
            order_direction=params.order_direction
        )
        
        users_data = []
        for user_data in result["users_data"]:
            role_name = await self._get_role_name(user_data["user"].role_id) if user_data["user"].role_id else None
            user_response = UserResponse(
                id=user_data["user"].id,
                email=user_data["user"].email,
                username=user_data["user"].username,
                first_name=user_data["user"].first_name,
                last_name=user_data["user"].last_name,
                phone=user_data["user"].phone,
                role=user_data["user"].role,
                role_id=user_data["user"].role_id,
                role_name=role_name,
                is_active=user_data["user"].is_active,
                deleted_at=user_data["user"].deleted_at,
                deleted_by=user_data["user"].deleted_by,
                created_at=user_data["user"].created_at,
                updated_at=user_data["user"].updated_at,
            )
            users_data.append(UserWithBranchesResponse(
                user=user_response,
                branches=user_data["branches"]
            ))
        
        return UserBranchPaginatedResponse(
            users_data=users_data,
            pagination=result["pagination"]
        )