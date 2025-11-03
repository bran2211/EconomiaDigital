from datetime import datetime
from typing import List
from pydantic import BaseModel, Field


class RolePermissionAssign(BaseModel):
    """Schema para asignar permisos a un rol"""
    permission_ids: List[int] = Field(..., min_length=1, description="IDs de permisos a asignar")


class RolePermissionRevoke(BaseModel):
    """Schema para revocar permisos de un rol"""
    permission_ids: List[int] = Field(..., min_length=1, description="IDs de permisos a revocar")


class RolePermissionItem(BaseModel):
    """Schema para un item de la relación role-permission"""
    role_id: int
    role_name: str
    permission_id: int
    permission_name: str
    permission_display_name: str
    created_at: datetime


class RolePermissionsListResponse(BaseModel):
    """Schema para respuesta de permisos de un rol"""
    role_id: int
    role_name: str
    permissions: List[dict]  # Lista de permisos con sus detalles
    total: int


class AssignPermissionsResponse(BaseModel):
    """Schema para respuesta de asignación de permisos"""
    role_id: int
    role_name: str
    assigned_permissions: List[int]
    total_assigned: int
    message: str


class RevokePermissionsResponse(BaseModel):
    """Schema para respuesta de revocación de permisos"""
    role_id: int
    role_name: str
    revoked_permissions: List[int]
    total_revoked: int
    message: str
