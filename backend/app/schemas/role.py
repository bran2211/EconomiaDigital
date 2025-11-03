from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class RoleBase(BaseModel):
    """Schema base para roles"""
    name: str = Field(..., min_length=1, max_length=50, description="Nombre técnico del rol")
    display_name: str = Field(..., min_length=1, max_length=100, description="Nombre para mostrar")
    description: str = Field(..., min_length=1, description="Descripción del rol")
    is_active: bool = Field(default=True, description="Si el rol está activo")
    permissions: Optional[Dict[str, Any]] = Field(default=None, description="Permisos específicos del rol")

    @field_validator('name')
    @classmethod
    def normalize_name(cls, v: str) -> str:
        """Normalizar nombre a minúsculas"""
        return v.lower().strip()


class RoleCreate(RoleBase):
    """Schema para crear un rol"""
    is_system: bool = Field(default=False, description="Si es un rol del sistema")


class RoleUpdate(BaseModel):
    """Schema para actualizar un rol"""
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, min_length=1)
    is_active: Optional[bool] = None
    permissions: Optional[Dict[str, Any]] = None

    @field_validator('name')
    @classmethod
    def normalize_name(cls, v: Optional[str]) -> Optional[str]:
        """Normalizar nombre a minúsculas"""
        if v is not None:
            return v.lower().strip()
        return v


class RoleOut(RoleBase):
    """Schema para respuesta de rol"""
    id: int
    is_system: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }


class RoleListResponse(BaseModel):
    """Schema para respuesta de lista de roles"""
    roles: list[RoleOut]
    total: int
    page: int
    limit: int


class RoleCountResponse(BaseModel):
    """Schema para respuesta de conteo de roles"""
    total: int
    active: int
    inactive: int
