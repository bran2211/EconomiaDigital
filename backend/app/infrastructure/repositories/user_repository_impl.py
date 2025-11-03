from typing import Optional, Dict, Any
from datetime import datetime
import math

from sqlalchemy import or_, select, and_, func, asc, desc, join
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import User, UserRole
from app.domain.repositories.user_repository import UserRepository
from app.infrastructure.orm.models import UserModel, BranchModel, user_branches


class UserRepositoryImpl(UserRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    def _model_to_entity(self, model: UserModel) -> User:
        return User(
            id=model.id,
            email=model.email,
            username=model.username,
            password_hash=model.password_hash,
            first_name=model.first_name,
            last_name=model.last_name,
            phone=model.phone,
            role=model.role,
            role_id=model.role_id,  # Mapear role_id para sistema de permisos
            is_active=model.is_active,
            deleted_at=model.deleted_at,
            deleted_by=model.deleted_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _entity_to_model(self, entity: User) -> UserModel:
        model_data = {
            "email": entity.email,
            "username": entity.username,
            "password_hash": entity.password_hash,
            "first_name": entity.first_name,
            "last_name": entity.last_name,
            "phone": entity.phone,
            "role": entity.role,
            "role_id": entity.role_id,  # Incluir role_id
            "is_active": entity.is_active,
            "deleted_at": entity.deleted_at,
            "deleted_by": entity.deleted_by,
        }

        if entity.id:
            model_data["id"] = entity.id
        if entity.created_at:
            model_data["created_at"] = entity.created_at
        if entity.updated_at:
            model_data["updated_at"] = entity.updated_at

        return UserModel(**model_data)

    async def get_by_id(self, id: int) -> Optional[User]:
        result = await self.session.execute(
            select(UserModel).where(UserModel.id == id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_email(self, email: str, include_deleted: bool = False) -> Optional[User]:
        query = select(UserModel).where(UserModel.email == email)
        if not include_deleted:
            query = query.where(UserModel.deleted_at.is_(None))
        
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_username(self, username: str, include_deleted: bool = False) -> Optional[User]:
        query = select(UserModel).where(UserModel.username == username)
        if not include_deleted:
            query = query.where(UserModel.deleted_at.is_(None))
        
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_login(self, login: str, include_deleted: bool = False) -> Optional[User]:
        query = select(UserModel).where(
            or_(UserModel.email == login, UserModel.username == login)
        )
        if not include_deleted:
            query = query.where(UserModel.deleted_at.is_(None))
        
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def email_exists(self, email: str, exclude_id: Optional[int] = None) -> bool:
        query = select(UserModel.id).where(
            and_(
                UserModel.email == email,
                UserModel.deleted_at.is_(None)
            )
        )
        if exclude_id:
            query = query.where(UserModel.id != exclude_id)
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def username_exists(self, username: str, exclude_id: Optional[int] = None) -> bool:
        query = select(UserModel.id).where(
            and_(
                UserModel.username == username,
                UserModel.deleted_at.is_(None)
            )
        )
        if exclude_id:
            query = query.where(UserModel.id != exclude_id)
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def create(self, entity: User) -> User:
        model = self._entity_to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def update(self, entity: User) -> User:
        result = await self.session.execute(
            select(UserModel).where(UserModel.id == entity.id)
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Usuario con id {entity.id} no encontrado")

        model.email = entity.email
        model.username = entity.username
        model.password_hash = entity.password_hash
        model.first_name = entity.first_name
        model.last_name = entity.last_name
        model.phone = entity.phone
        model.role = entity.role
        model.role_id = entity.role_id  # Actualizar role_id
        model.is_active = entity.is_active

        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def delete(self, id: int) -> bool:
        result = await self.session.execute(
            select(UserModel).where(UserModel.id == id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        await self.session.delete(model)
        await self.session.flush()
        return True

    async def get_all(self, skip: int = 0, limit: int = 100):
        """Get all users with pagination"""
        query = select(UserModel).where(
            UserModel.deleted_at.is_(None)
        ).offset(skip).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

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
        
        query = select(UserModel)
        
        if not include_deleted:
            query = query.where(UserModel.deleted_at.is_(None))
        
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    UserModel.first_name.ilike(search_pattern),
                    UserModel.last_name.ilike(search_pattern),
                    UserModel.email.ilike(search_pattern),
                    UserModel.username.ilike(search_pattern)
                )
            )
        
        if role:
            query = query.where(UserModel.role == role)
        
        if is_active is not None:
            query = query.where(UserModel.is_active == is_active)
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        
        order_column = getattr(UserModel, order_by, UserModel.created_at)
        if order_direction.lower() == "asc":
            query = query.order_by(asc(order_column))
        else:
            query = query.order_by(desc(order_column))
        
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        users = [self._model_to_entity(model) for model in models]
        
        total_pages = math.ceil(total / limit) if total > 0 else 1
        
        return {
            "users": users,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            }
        }

    async def soft_delete(self, user_id: int, deleted_by: int) -> bool:
        result = await self.session.execute(
            select(UserModel).where(
                and_(
                    UserModel.id == user_id,
                    UserModel.deleted_at.is_(None)
                )
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        model.deleted_at = datetime.utcnow()
        model.deleted_by = deleted_by
        await self.session.flush()
        return True

    async def restore(self, user_id: int) -> bool:
        result = await self.session.execute(
            select(UserModel).where(
                and_(
                    UserModel.id == user_id,
                    UserModel.deleted_at.is_not(None)
                )
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        model.deleted_at = None
        model.deleted_by = None
        await self.session.flush()
        return True

    async def get_deleted_users(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        order_by: str = "deleted_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        
        query = select(UserModel).where(UserModel.deleted_at.is_not(None))
        
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    UserModel.first_name.ilike(search_pattern),
                    UserModel.last_name.ilike(search_pattern),
                    UserModel.email.ilike(search_pattern),
                    UserModel.username.ilike(search_pattern)
                )
            )
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        
        order_column = getattr(UserModel, order_by, UserModel.deleted_at)
        if order_direction.lower() == "asc":
            query = query.order_by(asc(order_column))
        else:
            query = query.order_by(desc(order_column))
        
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        users = [self._model_to_entity(model) for model in models]
        
        total_pages = math.ceil(total / limit) if total > 0 else 1
        
        return {
            "users": users,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            }
        }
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
        
        query = select(UserModel).join(
            user_branches, UserModel.id == user_branches.c.user_id
        ).where(user_branches.c.branch_id == branch_id)
        
        if not include_deleted:
            query = query.where(UserModel.deleted_at.is_(None))
        
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    UserModel.first_name.ilike(search_pattern),
                    UserModel.last_name.ilike(search_pattern),
                    UserModel.email.ilike(search_pattern),
                    UserModel.username.ilike(search_pattern)
                )
            )
        
        if role:
            query = query.where(UserModel.role == role)
        
        if is_active is not None:
            query = query.where(UserModel.is_active == is_active)
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        
        order_column = getattr(UserModel, order_by, UserModel.created_at)
        if order_direction.lower() == "asc":
            query = query.order_by(asc(order_column))
        else:
            query = query.order_by(desc(order_column))
        
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        users = [self._model_to_entity(model) for model in models]
        
        total_pages = math.ceil(total / limit) if total > 0 else 1
        
        return {
            "users": users,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            }
        }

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
        
        query = select(UserModel).options(selectinload(UserModel.branches))
        
        if branch_id:
            query = query.join(
                user_branches, UserModel.id == user_branches.c.user_id
            ).where(user_branches.c.branch_id == branch_id)
        
        if not include_deleted:
            query = query.where(UserModel.deleted_at.is_(None))
        
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    UserModel.first_name.ilike(search_pattern),
                    UserModel.last_name.ilike(search_pattern),
                    UserModel.email.ilike(search_pattern),
                    UserModel.username.ilike(search_pattern)
                )
            )
        
        if role:
            query = query.where(UserModel.role == role)
        
        if is_active is not None:
            query = query.where(UserModel.is_active == is_active)
        
        count_query = select(func.count(UserModel.id))
        if branch_id:
            count_query = count_query.join(
                user_branches, UserModel.id == user_branches.c.user_id
            ).where(user_branches.c.branch_id == branch_id)
        
        if not include_deleted:
            count_query = count_query.where(UserModel.deleted_at.is_(None))
        
        if search:
            search_pattern = f"%{search}%"
            count_query = count_query.where(
                or_(
                    UserModel.first_name.ilike(search_pattern),
                    UserModel.last_name.ilike(search_pattern),
                    UserModel.email.ilike(search_pattern),
                    UserModel.username.ilike(search_pattern)
                )
            )
        
        if role:
            count_query = count_query.where(UserModel.role == role)
        
        if is_active is not None:
            count_query = count_query.where(UserModel.is_active == is_active)
        
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        
        order_column = getattr(UserModel, order_by, UserModel.created_at)
        if order_direction.lower() == "asc":
            query = query.order_by(asc(order_column))
        else:
            query = query.order_by(desc(order_column))
        
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        users_data = []
        for model in models:
            user = self._model_to_entity(model)
            branches = []
            for branch_model in model.branches:
                branches.append({
                    "id": branch_model.id,
                    "name": branch_model.name,
                    "address": branch_model.address
                })
            users_data.append({
                "user": user,
                "branches": branches
            })
        
        total_pages = math.ceil(total / limit) if total > 0 else 1
        
        return {
            "users_data": users_data,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            }
        }

    async def get_user_branches(self, user_id: int) -> list:
        """Get branches assigned to a user"""
        from app.domain.entities.branch import Branch
        
        result = await self.session.execute(
            select(BranchModel)
            .join(user_branches, BranchModel.id == user_branches.c.branch_id)
            .where(user_branches.c.user_id == user_id)
            .where(BranchModel.is_active == True)
            .order_by(BranchModel.name)
        )
        
        branch_models = result.scalars().all()
        
        branches = []
        for model in branch_models:
            branch = Branch(
                id=model.id,
                name=model.name,
                address=model.address,
                is_active=model.is_active,
                created_at=model.created_at,
                updated_at=model.updated_at
            )
            branches.append(branch)
        
        return branches

    async def assign_user_to_branch(self, user_id: int, branch_id: int) -> bool:
        """Assign user to a branch"""
        try:
            # Check if relationship already exists
            result = await self.session.execute(
                select(user_branches).where(
                    and_(
                        user_branches.c.user_id == user_id,
                        user_branches.c.branch_id == branch_id
                    )
                )
            )
            if result.first():
                return True  # Already assigned
            
            # Insert new relationship
            await self.session.execute(
                user_branches.insert().values(
                    user_id=user_id,
                    branch_id=branch_id,
                    created_at=datetime.utcnow()
                )
            )
            await self.session.flush()
            return True
        except Exception:
            return False

    async def remove_user_from_branch(self, user_id: int, branch_id: int) -> bool:
        """Remove user from a branch"""
        try:
            from sqlalchemy import delete
            
            result = await self.session.execute(
                delete(user_branches).where(
                    and_(
                        user_branches.c.user_id == user_id,
                        user_branches.c.branch_id == branch_id
                    )
                )
            )
            await self.session.flush()
            return result.rowcount > 0
        except Exception:
            return False

    async def reassign_user_to_branch(self, user_id: int, new_branch_id: int) -> bool:
        """Remove user from current branch and assign to new one"""
        try:
            from sqlalchemy import delete
            
            # Remove from all current branches (for non-ADMIN users there should be only 1)
            await self.session.execute(
                delete(user_branches).where(user_branches.c.user_id == user_id)
            )
            
            # Assign to new branch
            await self.session.execute(
                user_branches.insert().values(
                    user_id=user_id,
                    branch_id=new_branch_id,
                    created_at=datetime.utcnow()
                )
            )
            
            await self.session.flush()
            return True
        except Exception:
            return False

