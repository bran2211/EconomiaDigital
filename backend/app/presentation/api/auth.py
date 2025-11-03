from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.dependencies import get_current_user, get_user_repository, get_authorization_service
from app.core.authorization_service import AuthorizationService
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.schemas.auth import LoginResponse, LogoutResponse, RefreshTokenRequest, Token
from app.schemas.user import UserLogin, UserResponse
from app.use_cases.auth_use_cases import AuthUseCase

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()


def get_auth_use_case(
    user_repository: UserRepository = Depends(get_user_repository),
) -> AuthUseCase:
    return AuthUseCase(user_repository)


@router.post("/login", response_model=LoginResponse)
async def login(
    user_login: UserLogin,
    auth_use_case: AuthUseCase = Depends(get_auth_use_case),
) -> LoginResponse:
    """
    Login with email/username and password
    Returns user info and JWT tokens
    """
    return await auth_use_case.login(user_login)


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_use_case: AuthUseCase = Depends(get_auth_use_case),
) -> LogoutResponse:
    """
    Logout user by blacklisting the current token
    """
    token = credentials.credentials
    result = auth_use_case.logout(token)
    return LogoutResponse(message=result["message"])


@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_request: RefreshTokenRequest,
    auth_use_case: AuthUseCase = Depends(get_auth_use_case),
) -> Token:
    """
    Refresh access token using refresh token
    """
    return await auth_use_case.refresh_token(refresh_request.refresh_token)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    auth_use_case: AuthUseCase = Depends(get_auth_use_case),
) -> UserResponse:
    """
    Get current authenticated user information
    """
    return await auth_use_case.get_current_user_info(current_user)


@router.get("/me/permissions")
async def get_current_user_permissions(
    current_user: User = Depends(get_current_user),
    auth_service: AuthorizationService = Depends(get_authorization_service),
) -> dict:
    """
    Get permissions of the current authenticated user

    Returns:
        dict with user permissions in format:
        {
            "permissions": ["users.read", "users.create", "products.read", ...]
        }
    """
    permissions = await auth_service.get_user_permissions(current_user)

    return {
        "user_id": current_user.id,
        "permissions": sorted(list(permissions))
    }