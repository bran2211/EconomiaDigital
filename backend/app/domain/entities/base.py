from dataclasses import dataclass
from typing import Any


@dataclass
class BaseEntity:
    id: int | None = None

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id and self.id is not None