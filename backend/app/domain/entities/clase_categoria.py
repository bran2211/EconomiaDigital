from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ClaseCategoria:
    id_clase: int
    tipo_id: int
    nombre: str
    slug: str
    descripcion: Optional[str] = None
    orden: int = 0
    is_active: bool = True
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    @property
    def is_deleted(self) -> bool:
        """Check if clase categoria is soft deleted"""
        return self.deleted_at is not None

    def __eq__(self, other) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id_clase == other.id_clase and self.id_clase is not None

    def __hash__(self) -> int:
        return hash(self.id_clase) if self.id_clase is not None else hash(id(self))

    @property
    def display_name(self) -> str:
        """Get formatted display name"""
        return self.nombre.title()

    @property
    def full_name(self) -> str:
        """Get full name with tipo prefix if available"""
        return f"{self.tipo_id:03d} - {self.nombre}"

    def activate(self) -> None:
        """Activate this clase categoria"""
        self.is_active = True
        self.updated_at = datetime.utcnow()

    def deactivate(self) -> None:
        """Deactivate this clase categoria"""
        self.is_active = False
        self.updated_at = datetime.utcnow()