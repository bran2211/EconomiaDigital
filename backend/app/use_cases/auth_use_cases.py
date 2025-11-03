from datetime import timedelta
from typing import Optional, Tuple

from fastapi import HTTPException, status
from jose import JWTError

from app.core.auth_service import auth_service
from app.core.config import settings
from app.core.jwt_service import jwt_service
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.schemas.auth import LoginResponse, Token
from app.schemas.user import UserLogin, UserResponse


class AuthUseCase:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def authenticate_user(self, login: str, password: str) -> Optional[User]:
        """Authenticate user by login (email or username) and password"""
        user = await self.user_repository.get_by_login(login)
        if not user:
            return None
        if not auth_service.verify_password(password, user.password_hash):
            return None
        return user

    def create_tokens_for_user(self, user: User) -> Token:
        """Create access and refresh tokens for user"""
        access_token_expires = timedelta(minutes=settings.jwt_access_token_expire_minutes)
        
        access_token = jwt_service.create_access_token(
            subject=str(user.id), expires_delta=access_token_expires
        )
        refresh_token = jwt_service.create_refresh_token(subject=str(user.id))

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )

    async def login(self, user_login: UserLogin) -> LoginResponse:
        """Login user and return user info with tokens"""
        user = await self.authenticate_user(user_login.login, user_login.password)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario o contraseña incorrectos",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Usuario inactivo"
            )

        tokens = self.create_tokens_for_user(user)
        user_response = UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            role=user.role,
            role_id=user.role_id,
            role_name=None,  # TODO: Implementar consulta a tabla roles cuando role_id no sea None
            is_active=user.is_active,
            deleted_at=user.deleted_at,
            deleted_by=user.deleted_by,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

        return LoginResponse(user=user_response, tokens=tokens)

    def logout(self, token: str) -> dict:
        """Logout user by blacklisting token"""
        try:
            payload = jwt_service.verify_token(token)
            jti = payload.get("jti")
            if jti:
                auth_service.blacklist_token(jti)
            return {"message": "Sesión cerrada exitosamente"}
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )

    async def refresh_token(self, refresh_token: str) -> Token:
        """Refresh access token using refresh token"""
        try:
            payload = jwt_service.verify_token(refresh_token)
            user_id = payload.get("sub")
            token_type = payload.get("type")
            
            if user_id is None or token_type != "refresh":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token de renovación inválido"
                )

            user = await self.user_repository.get_by_id(int(user_id))
            if not user or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Usuario no encontrado o inactivo"
                )

            # Create new tokens
            new_tokens = self.create_tokens_for_user(user)
            
            # Blacklist old refresh token
            old_jti = payload.get("jti")
            if old_jti:
                auth_service.blacklist_token(old_jti)

            return new_tokens

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token de renovación inválido"
            )

    async def get_current_user_info(self, user: User) -> UserResponse:
        """Get current user information"""
        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            role=user.role,
            role_id=user.role_id,
            role_name=None,  # TODO: Implementar consulta a tabla roles cuando role_id no sea None
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )