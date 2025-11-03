from datetime import datetime
from typing import Optional, List
from enum import Enum
import re

from pydantic import BaseModel, EmailStr, Field, validator


class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    SALES = "sales"


class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=100)
    role: Optional[UserRole] = UserRole.SALES
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('La contraseña debe tener al menos 8 caracteres')
        if not re.search(r'[A-Z]', v):
            raise ValueError('La contraseña debe contener al menos una mayúscula')
        if not re.search(r'[a-z]', v):
            raise ValueError('La contraseña debe contener al menos una minúscula')
        if not re.search(r'\d', v):
            raise ValueError('La contraseña debe contener al menos un número')
        return v


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    role: Optional[UserRole] = None  # Sistema antiguo (mantenido por compatibilidad)
    role_id: Optional[int] = None  # Nuevo sistema de roles
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    id: int
    role: UserRole
    role_id: Optional[int] = None
    role_name: Optional[str] = None  # Nombre del rol del nuevo sistema
    is_active: bool
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    login: str = Field(..., description="Nombre de usuario o email")
    password: str = Field(..., min_length=1)


class UserListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Usuarios por página")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en nombre y email")
    role: Optional[UserRole] = Field(None, description="Filtrar por rol")
    is_active: Optional[bool] = Field(None, description="Filtrar por estado activo")
    branch_id: Optional[int] = Field(None, description="Filtrar por sucursal")
    include_deleted: bool = Field(False, description="Incluir usuarios eliminados")
    order_by: str = Field("created_at", pattern="^(id|email|username|first_name|last_name|role|is_active|created_at|updated_at)$")
    order_direction: str = Field("desc", pattern="^(asc|desc)$")


class UserPaginatedResponse(BaseModel):
    users: List[UserResponse]
    pagination: dict


class UserPasswordChange(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=100)
    
    @validator('new_password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('La contraseña debe tener al menos 8 caracteres')
        if not re.search(r'[A-Z]', v):
            raise ValueError('La contraseña debe contener al menos una mayúscula')
        if not re.search(r'[a-z]', v):
            raise ValueError('La contraseña debe contener al menos una minúscula')
        if not re.search(r'\d', v):
            raise ValueError('La contraseña debe contener al menos un número')
        return v


class UserStatusResponse(BaseModel):
    success: bool
    message: str


class UserWithBranchesResponse(BaseModel):
    user: UserResponse
    branches: List[dict]  # Will contain branch info


class UserBranchPaginatedResponse(BaseModel):
    users_data: List[UserWithBranchesResponse]
    pagination: dict