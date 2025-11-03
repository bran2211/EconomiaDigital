from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    SALES = "sales"


@dataclass
class User:
    email: str
    username: str
    password_hash: str
    first_name: str
    last_name: str
    id: Optional[int] = None
    phone: Optional[str] = None
    role: UserRole = UserRole.SALES
    role_id: Optional[int] = None  # ID del rol en el nuevo sistema de permisos
    is_active: bool = True
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def is_deleted(self) -> bool:
        """Check if user is soft deleted"""
        return self.deleted_at is not None

    def __eq__(self, other) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id and self.id is not None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()