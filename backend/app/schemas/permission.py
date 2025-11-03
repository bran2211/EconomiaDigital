from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class PermissionBase(BaseModel):
    """Schema base para permisos"""
    display_name: str = Field(..., min_length=1, max_length=200, description="Nombre para mostrar")
    description: str = Field(..., min_length=1, description="Descripción del permiso")
    resource: str = Field(..., min_length=1, max_length=50, description="Recurso (users, products, etc.)")
    action: str = Field(..., min_length=1, max_length=50, description="Acción (create, read, update, delete)")
    is_active: bool = Field(default=True, description="Si el permiso está activo")
    category: Optional[str] = Field(None, max_length=50, description="Categoría para agrupar")

    @field_validator('resource', 'action')
    @classmethod
    def normalize_lowercase(cls, v: str) -> str:
        """Normalizar a minúsculas"""
        return v.lower().strip()


class PermissionCreate(PermissionBase):
    """Schema para crear un permiso"""
    pass


class PermissionUpdate(BaseModel):
    """Schema para actualizar un permiso"""
    display_name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1)
    resource: Optional[str] = Field(None, min_length=1, max_length=50)
    action: Optional[str] = Field(None, min_length=1, max_length=50)
    is_active: Optional[bool] = None
    category: Optional[str] = Field(None, max_length=50)

    @field_validator('resource', 'action')
    @classmethod
    def normalize_lowercase(cls, v: Optional[str]) -> Optional[str]:
        """Normalizar a minúsculas"""
        if v is not None:
            return v.lower().strip()
        return v


class PermissionOut(BaseModel):
    """Schema para respuesta de permiso"""
    id: int
    name: str  # Auto-generado como resource.action
    display_name: str
    description: str
    resource: str
    action: str
    is_active: bool
    category: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }


class PermissionListResponse(BaseModel):
    """Schema para respuesta de lista de permisos"""
    permissions: List[PermissionOut]
    total: int
    page: int
    limit: int


class PermissionCountResponse(BaseModel):
    """Schema para respuesta de conteo de permisos"""
    total: int
    active: int
    inactive: int


class PermissionsByResourceResponse(BaseModel):
    """Schema para respuesta de permisos agrupados por recurso"""
    resource: str
    permissions: List[PermissionOut]
    count: int


class RolePermissionsUpdate(BaseModel):
    """Schema para actualizar permisos de un rol"""
    permission_ids: List[int] = Field(..., description="IDs de permisos a asignar al rol")


class RolePermissionsResponse(BaseModel):
    """Schema para respuesta de permisos de un rol"""
    role_id: int
    role_name: str
    permissions: List[PermissionOut]
    total: int
