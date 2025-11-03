from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


class TipoNotificacionSchema(str, Enum):
    """Tipos de notificaciones del sistema"""
    STOCK_BAJO = "stock_bajo"
    STOCK_CRITICO = "stock_critico"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


class RolNotificacionSchema(str, Enum):
    """Roles para notificaciones grupales"""
    ADMIN = "admin"
    MANAGER = "manager"
    SALES = "sales"


class NotificacionCreate(BaseModel):
    """Esquema para crear una nueva notificación"""
    tipo: TipoNotificacionSchema
    titulo: str = Field(..., min_length=1, max_length=200)
    mensaje: str = Field(..., min_length=1)
    usuario_id: Optional[int] = Field(None, description="ID del usuario específico (si es notificación individual)")
    rol: Optional[RolNotificacionSchema] = Field(None, description="Rol de usuarios (si es notificación grupal)")
    producto_id: Optional[int] = Field(None, description="ID del producto relacionado (para notificaciones de stock)")
    metadata: Optional[dict] = Field(None, description="Información adicional en formato JSON")

    class Config:
        json_schema_extra = {
            "example": {
                "tipo": "stock_bajo",
                "titulo": "Stock bajo en producto",
                "mensaje": "El producto 'Laptop HP' tiene solo 5 unidades en stock",
                "usuario_id": None,
                "rol": "admin",
                "producto_id": 123,
                "metadata": {
                    "stock_actual": 5,
                    "umbral_minimo": 10
                }
            }
        }


class NotificacionOut(BaseModel):
    """Esquema para leer una notificación"""
    id: int
    tipo: TipoNotificacionSchema
    titulo: str
    mensaje: str
    usuario_id: Optional[int] = None
    rol: Optional[RolNotificacionSchema] = None
    leida: bool
    fecha_creacion: datetime
    fecha_lectura: Optional[datetime] = None
    producto_id: Optional[int] = None
    metadata: Optional[dict] = None

    class Config:
        from_attributes = True


class NotificacionListResponse(BaseModel):
    """Esquema para respuesta de lista de notificaciones"""
    notificaciones: list[NotificacionOut]
    total: int
    no_leidas: int


class NotificacionMarcarLeidaRequest(BaseModel):
    """Esquema para marcar notificación como leída"""
    notificacion_id: int


class NotificacionCountResponse(BaseModel):
    """Esquema para respuesta de conteo de notificaciones"""
    total: int
    no_leidas: int
