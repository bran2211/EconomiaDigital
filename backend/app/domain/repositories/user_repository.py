from abc import abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime

from app.domain.entities.user import User, UserRole
from app.domain.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    @abstractmethod
    async def get_by_email(self, email: str, include_deleted: bool = False) -> Optional[User]:
        pass

    @abstractmethod
    async def get_by_username(self, username: str, include_deleted: bool = False) -> Optional[User]:
        pass

    @abstractmethod
    async def get_by_login(self, login: str, include_deleted: bool = False) -> Optional[User]:
        """Get user by email or username"""
        pass

    @abstractmethod
    async def email_exists(self, email: str, exclude_id: Optional[int] = None) -> bool:
        pass

    @abstractmethod
    async def username_exists(self, username: str, exclude_id: Optional[int] = None) -> bool:
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None,
        include_deleted: bool = False,
        order_by: str = "created_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated users with filters"""
        pass

    @abstractmethod
    async def soft_delete(self, user_id: int, deleted_by: int) -> bool:
        """Soft delete user"""
        pass

    @abstractmethod
    async def restore(self, user_id: int) -> bool:
        """Restore soft deleted user"""
        pass

    @abstractmethod
    async def get_deleted_users(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        order_by: str = "deleted_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated deleted users"""
        pass

    @abstractmethod
    async def get_paginated_by_branch(
        self,
        branch_id: int,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None,
        include_deleted: bool = False,
        order_by: str = "created_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated users filtered by branch"""
        pass

    @abstractmethod
    async def get_users_with_branches(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        branch_id: Optional[int] = None,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None,
        include_deleted: bool = False,
        order_by: str = "created_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Get paginated users with their branches information"""
        pass

    @abstractmethod
    async def get_user_branches(self, user_id: int) -> List:
        """Get branches assigned to a user"""
        pass

    @abstractmethod
    async def assign_user_to_branch(self, user_id: int, branch_id: int) -> bool:
        """Assign user to a branch"""
        pass

    @abstractmethod
    async def remove_user_from_branch(self, user_id: int, branch_id: int) -> bool:
        """Remove user from a branch"""
        pass

    @abstractmethod
    async def reassign_user_to_branch(self, user_id: int, new_branch_id: int) -> bool:
        """Remove user from current branch and assign to new one"""
        pass