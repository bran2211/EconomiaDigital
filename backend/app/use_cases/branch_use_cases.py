from typing import Optional, List
from fastapi import HTTPException, status

from app.domain.entities.branch import Branch
from app.domain.entities.user import UserRole
from app.domain.repositories.branch_repository import BranchRepository
from app.domain.repositories.user_repository import UserRepository
from app.schemas.branch import (
    BranchCreate,
    BranchResponse,
    BranchUpdate,
    UserBranchAssignment,
    BranchUsersPaginated
)
from app.schemas.user import UserResponse


class BranchUseCase:
    def __init__(self, branch_repository: BranchRepository, user_repository: UserRepository):
        self.branch_repository = branch_repository
        self.user_repository = user_repository

    async def create_branch(self, branch_data: BranchCreate) -> BranchResponse:
        """Create a new branch"""
        # Check if branch name already exists
        if await self.branch_repository.exists_by_name(branch_data.name):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya existe una sucursal con este nombre"
            )

        # Create branch entity
        branch = Branch(
            name=branch_data.name,
            address=branch_data.address
        )

        # Save branch
        saved_branch = await self.branch_repository.create(branch)
        return BranchResponse.model_validate(saved_branch)

    async def get_branch_by_id(self, branch_id: int) -> Optional[BranchResponse]:
        """Get branch by ID"""
        branch = await self.branch_repository.get_by_id(branch_id)
        if not branch:
            return None
        return BranchResponse.model_validate(branch)

    async def get_all_branches(self, is_active: Optional[bool] = None) -> List[BranchResponse]:
        """Get all branches with optional filter by active status"""
        branches = await self.branch_repository.get_all(is_active=is_active)
        return [BranchResponse.model_validate(branch) for branch in branches]

    async def update_branch(self, branch_id: int, branch_data: BranchUpdate) -> BranchResponse:
        """Update branch"""
        # Check if branch exists
        branch = await self.branch_repository.get_by_id(branch_id)
        if not branch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada"
            )

        # Check if name is being changed and already exists
        if branch_data.name and branch_data.name != branch.name:
            if await self.branch_repository.exists_by_name(branch_data.name):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Ya existe una sucursal con este nombre"
                )

        # Update branch
        updated_branch = await self.branch_repository.update(branch_id, branch_data)
        if not updated_branch:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al actualizar la sucursal"
            )
        
        return BranchResponse.model_validate(updated_branch)

    async def delete_branch(self, branch_id: int) -> dict:
        """Delete branch"""
        # Check if branch exists
        branch = await self.branch_repository.get_by_id(branch_id)
        if not branch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada"
            )

        # Check if branch has users assigned
        users_count = await self.branch_repository.get_users_count(branch_id)
        if users_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No se puede eliminar la sucursal. Tiene {users_count} usuarios asignados"
            )

        # Delete branch
        success = await self.branch_repository.delete(branch_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al eliminar la sucursal"
            )

        return {"message": "Sucursal eliminada exitosamente"}

    async def assign_user_to_branch(self, user_id: int, branch_id: int, assigned_by_admin_id: Optional[int] = None) -> dict:
        """
        Assign user to branch with business logic:
        - Regular users: can only be in 1 branch
        - ADMIN users: can be in all branches
        """
        # Verify user exists
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Verify branch exists
        branch = await self.branch_repository.get_by_id(branch_id)
        if not branch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada"
            )

        # Check if user is ADMIN - ADMINs can be in all branches automatically
        if user.role == UserRole.ADMIN:
            # For ADMINs, we don't store specific branch assignments
            # They have access to all branches by default
            return {"message": f"Usuario ADMIN {user.username} tiene acceso a todas las sucursales"}

        # For non-ADMIN users, check if they're already assigned to a branch
        current_branches = await self.user_repository.get_user_branches(user_id)
        if current_branches:
            current_branch = current_branches[0]
            if current_branch.id == branch_id:
                return {"message": f"Usuario {user.username} ya está asignado a la sucursal {branch.name}"}
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Usuario {user.username} ya está asignado a la sucursal '{current_branch.name}'. "
                           f"Un usuario solo puede estar en una sucursal. Use el endpoint de reasignación."
                )

        # Assign user to branch
        success = await self.user_repository.assign_user_to_branch(user_id, branch_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al asignar usuario a sucursal"
            )

        return {"message": f"Usuario {user.username} asignado exitosamente a la sucursal {branch.name}"}

    async def reassign_user_to_branch(self, user_id: int, new_branch_id: int) -> dict:
        """Reassign user from their current branch to a new one"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        if user.role == UserRole.ADMIN:
            return {"message": f"Usuario ADMIN {user.username} tiene acceso a todas las sucursales"}

        # Verify new branch exists
        new_branch = await self.branch_repository.get_by_id(new_branch_id)
        if not new_branch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal destino no encontrada"
            )

        # Remove from current branch and assign to new one
        success = await self.user_repository.reassign_user_to_branch(user_id, new_branch_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al reasignar usuario"
            )

        return {"message": f"Usuario {user.username} reasignado exitosamente a la sucursal {new_branch.name}"}

    async def remove_user_from_branch(self, user_id: int, branch_id: int) -> dict:
        """Remove user from branch"""
        user = await self.user_repository.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        if user.role == UserRole.ADMIN:
            return {"message": f"Usuario ADMIN {user.username} no puede ser removido de sucursales (tiene acceso a todas)"}

        branch = await self.branch_repository.get_by_id(branch_id)
        if not branch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada"
            )

        # Check if user is actually assigned to this branch
        user_branches = await self.user_repository.get_user_branches(user_id)
        if not any(b.id == branch_id for b in user_branches):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Usuario {user.username} no está asignado a la sucursal {branch.name}"
            )

        # Remove assignment
        success = await self.user_repository.remove_user_from_branch(user_id, branch_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al remover usuario de sucursal"
            )

        return {"message": f"Usuario {user.username} removido exitosamente de la sucursal {branch.name}"}

    async def get_branch_users(self, branch_id: int, page: int = 1, limit: int = 10) -> BranchUsersPaginated:
        """Get paginated users of a branch"""
        branch = await self.branch_repository.get_by_id(branch_id)
        if not branch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada"
            )

        # Get users assigned to this branch + all ADMIN users
        branch_users, total = await self.branch_repository.get_branch_users_paginated(
            branch_id, page, limit
        )

        # Convert to response format (as dictionaries)
        users_response = []
        for user in branch_users:
            user_dict = UserResponse.model_validate(user).model_dump()
            users_response.append(user_dict)
        
        # Calculate pagination
        total_pages = (total + limit - 1) // limit
        
        return BranchUsersPaginated(
            users=users_response,
            branch=BranchResponse.model_validate(branch),
            pagination={
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            }
        )

    async def set_main_branch(self, branch_id: int) -> dict:
        """Set a branch as main branch"""
        # Check if branch exists and is active
        branch = await self.branch_repository.get_by_id(branch_id)
        if not branch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada"
            )
        
        if not branch.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede establecer como principal una sucursal inactiva"
            )

        # Set branch as main
        success = await self.branch_repository.set_as_main_branch(branch_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al establecer la sucursal como principal"
            )

        return {"message": f"Sucursal '{branch.name}' establecida como principal exitosamente"}