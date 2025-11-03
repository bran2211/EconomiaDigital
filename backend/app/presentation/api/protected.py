from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.domain.entities.user import User
from app.schemas.user import UserResponse

router = APIRouter(prefix="/protected", tags=["Protected Routes"])


@router.get("/profile", response_model=UserResponse)
async def get_profile(current_user: User = Depends(get_current_user)) -> UserResponse:
    """
    Get current user profile - requires authentication
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        phone=current_user.phone,
        role=current_user.role,
        role_id=current_user.role_id,
        role_name=None,  # TODO: Consultar tabla roles si role_id no es None
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )


@router.get("/dashboard")
async def get_dashboard(current_user: User = Depends(get_current_user)) -> dict:
    """
    Protected dashboard endpoint - requires authentication
    """
    return {
        "message": f"Bienvenido a tu panel de control, {current_user.first_name}!",
        "user_id": current_user.id,
        "username": current_user.username,
        "is_authenticated": True,
    }