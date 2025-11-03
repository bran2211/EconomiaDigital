from abc import abstractmethod
from typing import Optional, List, Tuple

from app.domain.entities.branch import Branch
from app.domain.entities.user import User
from app.domain.repositories.base import BaseRepository
from app.schemas.branch import BranchUpdate


class BranchRepository(BaseRepository[Branch]):
    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Branch]:
        pass

    @abstractmethod
    async def exists_by_name(self, name: str) -> bool:
        pass

    @abstractmethod
    async def get_all(self, is_active: Optional[bool] = None) -> List[Branch]:
        pass

    @abstractmethod
    async def get_all_active(self) -> List[Branch]:
        pass

    @abstractmethod
    async def update(self, branch_id: int, branch_data: BranchUpdate) -> Optional[Branch]:
        pass

    @abstractmethod
    async def get_users_count(self, branch_id: int) -> int:
        pass

    @abstractmethod
    async def add_user_to_branch(self, user_id: int, branch_id: int) -> bool:
        pass

    @abstractmethod
    async def remove_user_from_branch(self, user_id: int, branch_id: int) -> bool:
        pass

    @abstractmethod
    async def get_user_branches(self, user_id: int) -> List[Branch]:
        pass

    @abstractmethod
    async def get_branch_users(self, branch_id: int) -> List[int]:
        pass

    @abstractmethod
    async def get_branch_users_paginated(self, branch_id: int, page: int, limit: int) -> Tuple[List[User], int]:
        pass

    @abstractmethod
    async def user_has_access_to_branch(self, user_id: int, branch_id: int) -> bool:
        pass

    @abstractmethod
    async def set_as_main_branch(self, branch_id: int) -> bool:
        pass