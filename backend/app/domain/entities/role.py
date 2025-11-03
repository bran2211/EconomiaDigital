from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Role:
    """
    Entidad de dominio para roles del sistema.

    Los roles definen permisos y niveles de acceso en la aplicación.
    Ejemplos: admin, manager, sales, viewer, etc.
    """
    name: str  # Nombre técnico del rol (admin, manager, sales)
    display_name: str  # Nombre legible para mostrar (Administrador, Gerente, Ventas)
    description: str  # Descripción del rol
    id: Optional[int] = None
    is_active: bool = True
    is_system: bool = False  # Si es un rol del sistema (no se puede eliminar)
    permissions: Optional[dict] = None  # Permisos específicos del rol (JSON)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validar datos del rol"""
        if not self.name or not self.name.strip():
            raise ValueError("El nombre del rol no puede estar vacío")

        if not self.display_name or not self.display_name.strip():
            raise ValueError("El nombre para mostrar no puede estar vacío")

        # Normalizar nombre a minúsculas
        self.name = self.name.lower().strip()

    @property
    def can_be_deleted(self) -> bool:
        """Retorna True si el rol puede ser eliminado"""
        return not self.is_system

    def __eq__(self, other) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id and self.id is not None

    def __repr__(self) -> str:
        return f"Role(id={self.id}, name={self.name}, display_name={self.display_name})"
