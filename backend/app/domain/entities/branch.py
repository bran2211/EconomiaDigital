from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List


@dataclass
class Branch:
    name: str
    address: str
    id: Optional[int] = None
    phone: Optional[str] = None
    is_active: bool = True
    is_main: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __eq__(self, other) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id and self.id is not None


@dataclass
class UserBranch:
    user_id: int
    branch_id: int
    id: Optional[int] = None
    created_at: Optional[datetime] = None