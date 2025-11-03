from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


class TipoNotificacion(str, Enum):
    """Tipos de notificaciones del sistema"""
    STOCK_BAJO = "stock_bajo"
    STOCK_CRITICO = "stock_critico"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


class RolNotificacion(str, Enum):
    """Roles para notificaciones grupales"""
    ADMIN = "admin"
    MANAGER = "manager"
    SALES = "sales"


@dataclass
class Notificacion:
    """
    Entidad de dominio para notificaciones del sistema.

    Una notificación puede dirigirse a:
    - Un usuario específico (usuario_id != None, rol = None)
    - Todos los usuarios con un rol específico (usuario_id = None, rol != None)

    Ejemplos de uso:
    - Alertas de stock bajo/crítico por producto
    - Notificaciones de pedidos pendientes de validación
    - Avisos generales del sistema
    """
    tipo: TipoNotificacion
    titulo: str
    mensaje: str
    id: Optional[int] = None
    usuario_id: Optional[int] = None
    rol: Optional[RolNotificacion] = None
    leida: bool = False
    fecha_creacion: Optional[datetime] = None
    fecha_lectura: Optional[datetime] = None
    producto_id: Optional[int] = None
    metadata: Optional[dict] = None

    def __post_init__(self):
        """Validar que la notificación tenga un destinatario válido"""
        if (self.usuario_id is None and self.rol is None) or \
           (self.usuario_id is not None and self.rol is not None):
            raise ValueError(
                "Una notificación debe tener usuario_id O rol, no ambos ni ninguno"
            )

    @property
    def es_para_usuario(self) -> bool:
        """Retorna True si la notificación es para un usuario específico"""
        return self.usuario_id is not None

    @property
    def es_para_rol(self) -> bool:
        """Retorna True si la notificación es para todos los usuarios de un rol"""
        return self.rol is not None

    @property
    def esta_leida(self) -> bool:
        """Retorna True si la notificación ha sido leída"""
        return self.leida

    def marcar_como_leida(self) -> None:
        """Marca la notificación como leída con la fecha actual"""
        if not self.leida:
            self.leida = True
            self.fecha_lectura = datetime.now()

    def es_relacionada_con_stock(self) -> bool:
        """Retorna True si la notificación está relacionada con stock de productos"""
        return self.tipo in [TipoNotificacion.STOCK_BAJO, TipoNotificacion.STOCK_CRITICO]

    def __eq__(self, other) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id and self.id is not None

    def __repr__(self) -> str:
        destinatario = f"usuario_id={self.usuario_id}" if self.usuario_id else f"rol={self.rol}"
        return (
            f"Notificacion(id={self.id}, tipo={self.tipo}, "
            f"{destinatario}, leida={self.leida})"
        )
