from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Permission:
    """
    Entidad de dominio para permisos del sistema.

    Los permisos definen acciones específicas que se pueden realizar.
    Ejemplos:
    - users.create, users.read, users.update, users.delete
    - products.create, products.read, products.update, products.delete
    - sales.create, sales.read, sales.approve
    - reports.view, reports.export
    """
    name: str  # Nombre técnico del permiso (users.create, products.read)
    display_name: str  # Nombre legible (Crear Usuarios, Ver Productos)
    description: str  # Descripción del permiso
    resource: str  # Recurso al que aplica (users, products, sales, etc.)
    action: str  # Acción permitida (create, read, update, delete, approve, etc.)
    id: Optional[int] = None
    is_active: bool = True
    category: Optional[str] = None  # Categoría para agrupar (administracion, ventas, inventario)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validar datos del permiso"""
        if not self.name or not self.name.strip():
            raise ValueError("El nombre del permiso no puede estar vacío")

        if not self.display_name or not self.display_name.strip():
            raise ValueError("El nombre para mostrar no puede estar vacío")

        if not self.resource or not self.resource.strip():
            raise ValueError("El recurso no puede estar vacío")

        if not self.action or not self.action.strip():
            raise ValueError("La acción no puede estar vacía")

        # Normalizar nombre a minúsculas
        self.name = self.name.lower().strip()
        self.resource = self.resource.lower().strip()
        self.action = self.action.lower().strip()

        # Validar formato del nombre (debe ser resource.action)
        expected_name = f"{self.resource}.{self.action}"
        if self.name != expected_name:
            # Auto-corregir el nombre si no coincide
            self.name = expected_name

    @property
    def full_name(self) -> str:
        """Retorna el nombre completo del permiso (resource.action)"""
        return f"{self.resource}.{self.action}"

    def __eq__(self, other) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id and self.id is not None

    def __repr__(self) -> str:
        return f"Permission(id={self.id}, name={self.name}, resource={self.resource}, action={self.action})"
