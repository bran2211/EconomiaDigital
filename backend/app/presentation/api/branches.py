from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path

from app.core.dependencies import get_branch_repository, get_user_repository
from app.domain.repositories.branch_repository import BranchRepository
from app.domain.repositories.user_repository import UserRepository
from app.schemas.branch import (
    BranchCreate,
    BranchResponse,
    BranchUpdate,
    BranchUsersPaginated
)
from app.use_cases.branch_use_cases import BranchUseCase

router = APIRouter(prefix="/branches", tags=["Branches"])


def get_branch_use_case(
    branch_repository: BranchRepository = Depends(get_branch_repository),
    user_repository: UserRepository = Depends(get_user_repository),
) -> BranchUseCase:
    return BranchUseCase(branch_repository, user_repository)


@router.post("/", response_model=BranchResponse, status_code=status.HTTP_201_CREATED)
async def create_branch(
    branch_data: BranchCreate,
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> BranchResponse:
    """
    Create a new branch
    """
    return await branch_use_case.create_branch(branch_data)


@router.get("/", response_model=List[BranchResponse])
async def get_branches(
    is_active: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> List[BranchResponse]:
    """
    Get all branches with optional filter by active status
    """
    return await branch_use_case.get_all_branches(is_active=is_active)


@router.get("/{branch_id}", response_model=BranchResponse)
async def get_branch(
    branch_id: int = Path(..., gt=0, description="ID de la sucursal"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> BranchResponse:
    """
    Get branch by ID
    """
    branch = await branch_use_case.get_branch_by_id(branch_id)
    if not branch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sucursal no encontrada"
        )
    return branch


@router.put("/{branch_id}", response_model=BranchResponse)
async def update_branch(
    branch_id: int = Path(..., gt=0, description="ID de la sucursal"),
    branch_data: BranchUpdate = ...,
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> BranchResponse:
    """
    Update branch
    """
    return await branch_use_case.update_branch(branch_id, branch_data)


@router.delete("/{branch_id}")
async def delete_branch(
    branch_id: int = Path(..., gt=0, description="ID de la sucursal"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> dict:
    """
    Delete branch (only if no users are assigned)
    """
    return await branch_use_case.delete_branch(branch_id)


# --- USER-BRANCH ASSIGNMENT ENDPOINTS ---

@router.post("/users/{user_id}/assign")
async def assign_user_to_branch(
    user_id: int = Path(..., gt=0, description="ID del usuario"),
    branch_id: int = Query(..., gt=0, description="ID de la sucursal"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> dict:
    """
    Assign user to branch
    
    Business Logic:
    - Regular users (MANAGER, SALES): can only be in 1 branch
    - ADMIN users: have access to all branches (no specific assignment needed)
    """
    return await branch_use_case.assign_user_to_branch(user_id, branch_id)


@router.put("/users/{user_id}/reassign")
async def reassign_user_to_branch(
    user_id: int = Path(..., gt=0, description="ID del usuario"),
    new_branch_id: int = Query(..., gt=0, description="ID de la nueva sucursal"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> dict:
    """
    Reassign user from current branch to a new one
    
    Only works for non-ADMIN users
    """
    return await branch_use_case.reassign_user_to_branch(user_id, new_branch_id)


@router.delete("/users/{user_id}/branches/{branch_id}")
async def remove_user_from_branch(
    user_id: int = Path(..., gt=0, description="ID del usuario"),
    branch_id: int = Path(..., gt=0, description="ID de la sucursal"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> dict:
    """
    Remove user from branch
    
    Note: ADMIN users cannot be removed as they have access to all branches
    """
    return await branch_use_case.remove_user_from_branch(user_id, branch_id)


@router.get("/{branch_id}/users", response_model=BranchUsersPaginated)
async def get_branch_users(
    branch_id: int = Path(..., gt=0, description="ID de la sucursal"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(10, ge=1, le=100, description="Usuarios por página"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> BranchUsersPaginated:
    """
    Get paginated users of a branch
    
    Returns:
    - Users specifically assigned to this branch
    - All ADMIN users (as they have access to all branches)
    """
    return await branch_use_case.get_branch_users(branch_id, page, limit)


# --- ALTERNATIVE ENDPOINTS (for convenience) ---

@router.post("/users/{user_id}/branches", deprecated=True)
async def assign_user_to_branches_deprecated(
    user_id: int = Path(..., gt=0, description="ID del usuario"),
    branch_id: int = Query(..., gt=0, description="ID de la sucursal"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> dict:
    """
    DEPRECATED: Use /branches/users/{user_id}/assign instead
    
    Assign user to branch (maintains backward compatibility)
    """
    return await branch_use_case.assign_user_to_branch(user_id, branch_id)


# --- MAIN BRANCH ENDPOINT ---

@router.put("/{branch_id}/set-main")
async def set_main_branch(
    branch_id: int = Path(..., gt=0, description="ID de la bodega/sucursal"),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case),
) -> dict:
    """
    Set a branch as main branch.
    
    Only one branch can be the main branch at a time.
    This endpoint will automatically unset any previously set main branch.
    
    Business Rules:
    - Only active branches can be set as main
    - Only one branch can be main at any time
    - Setting a new main branch automatically unsets the previous one
    """
    return await branch_use_case.set_main_branch(branch_id)