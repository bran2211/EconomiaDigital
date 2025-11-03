from typing import Optional, List, Tuple
from datetime import datetime

from sqlalchemy import select, delete, and_, func, update, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.entities.branch import Branch
from app.domain.entities.user import User, UserRole
from app.domain.repositories.branch_repository import BranchRepository
from app.infrastructure.orm.models import BranchModel, UserModel, user_branches
from app.schemas.branch import BranchUpdate


class BranchRepositoryImpl(BranchRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    def _model_to_entity(self, model: BranchModel) -> Branch:
        return Branch(
            id=model.id,
            name=model.name,
            address=model.address,
            phone=model.phone,
            is_active=model.is_active,
            is_main=model.is_main,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _entity_to_model(self, entity: Branch) -> BranchModel:
        model_data = {
            "name": entity.name,
            "address": entity.address,
            "phone": entity.phone,
            "is_active": entity.is_active,
            "is_main": entity.is_main,
        }
        
        if entity.id:
            model_data["id"] = entity.id
        if entity.created_at:
            model_data["created_at"] = entity.created_at
        if entity.updated_at:
            model_data["updated_at"] = entity.updated_at
            
        return BranchModel(**model_data)

    async def get_by_id(self, id: int) -> Optional[Branch]:
        result = await self.session.execute(
            select(BranchModel).where(BranchModel.id == id)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_name(self, name: str) -> Optional[Branch]:
        result = await self.session.execute(
            select(BranchModel).where(BranchModel.name == name)
        )
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def exists_by_name(self, name: str) -> bool:
        result = await self.session.execute(
            select(BranchModel.id).where(BranchModel.name == name)
        )
        return result.scalar_one_or_none() is not None

    async def get_all(self, is_active: Optional[bool] = None) -> List[Branch]:
        query = select(BranchModel).order_by(BranchModel.name)
        if is_active is not None:
            query = query.where(BranchModel.is_active == is_active)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    async def get_all_active(self) -> List[Branch]:
        result = await self.session.execute(
            select(BranchModel).where(BranchModel.is_active == True).order_by(BranchModel.name)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    async def create(self, entity: Branch) -> Branch:
        model = self._entity_to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def update(self, branch_id: int, branch_data: BranchUpdate) -> Optional[Branch]:
        # Build update data
        update_data = {}
        if branch_data.name is not None:
            update_data["name"] = branch_data.name
        if branch_data.address is not None:
            update_data["address"] = branch_data.address
        if branch_data.phone is not None:
            update_data["phone"] = branch_data.phone
        if branch_data.is_active is not None:
            update_data["is_active"] = branch_data.is_active
        if branch_data.is_main is not None:
            update_data["is_main"] = branch_data.is_main
        
        if not update_data:
            # No data to update, just return current branch
            return await self.get_by_id(branch_id)
        
        update_data["updated_at"] = func.now()
        
        result = await self.session.execute(
            update(BranchModel)
            .where(BranchModel.id == branch_id)
            .values(**update_data)
        )
        
        if result.rowcount == 0:
            return None
            
        await self.session.flush()
        return await self.get_by_id(branch_id)

    async def update_entity(self, entity: Branch) -> Branch:
        """Legacy method for entity-based updates"""
        result = await self.session.execute(
            select(BranchModel).where(BranchModel.id == entity.id)
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Sucursal con id {entity.id} no encontrada")

        model.name = entity.name
        model.address = entity.address
        model.is_active = entity.is_active
        model.is_main = entity.is_main

        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def delete(self, id: int) -> bool:
        result = await self.session.execute(
            select(BranchModel).where(BranchModel.id == id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        await self.session.delete(model)
        await self.session.flush()
        return True

    async def add_user_to_branch(self, user_id: int, branch_id: int) -> bool:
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
            return False  # Already exists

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

    async def remove_user_from_branch(self, user_id: int, branch_id: int) -> bool:
        result = await self.session.execute(
            delete(user_branches).where(
                and_(
                    user_branches.c.user_id == user_id,
                    user_branches.c.branch_id == branch_id
                )
            )
        )
        return result.rowcount > 0

    async def get_user_branches(self, user_id: int) -> List[Branch]:
        result = await self.session.execute(
            select(BranchModel)
            .join(user_branches, BranchModel.id == user_branches.c.branch_id)
            .where(user_branches.c.user_id == user_id)
            .where(BranchModel.is_active == True)
            .order_by(BranchModel.name)
        )
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    async def get_branch_users(self, branch_id: int) -> List[int]:
        result = await self.session.execute(
            select(user_branches.c.user_id)
            .where(user_branches.c.branch_id == branch_id)
        )
        return [row[0] for row in result.fetchall()]

    async def get_users_count(self, branch_id: int) -> int:
        """Get count of users assigned to a branch"""
        result = await self.session.execute(
            select(func.count(user_branches.c.user_id))
            .where(user_branches.c.branch_id == branch_id)
        )
        return result.scalar() or 0

    async def get_branch_users_paginated(self, branch_id: int, page: int, limit: int) -> Tuple[List[User], int]:
        """Get paginated users of a branch including assigned users + all ADMINs"""
        from app.domain.entities.user import User
        
        offset = (page - 1) * limit
        
        # Get users assigned to this branch OR users with ADMIN role
        query = (
            select(UserModel)
            .outerjoin(user_branches, UserModel.id == user_branches.c.user_id)
            .where(
                or_(
                    user_branches.c.branch_id == branch_id,  # Users assigned to this branch
                    UserModel.role == UserRole.ADMIN          # All ADMIN users
                )
            )
            .where(UserModel.is_active == True)  # Only active users
            .where(UserModel.deleted_at.is_(None))  # Only non-deleted users
            .distinct()
            .order_by(UserModel.first_name, UserModel.last_name)
            .offset(offset)
            .limit(limit)
        )
        
        result = await self.session.execute(query)
        user_models = result.scalars().all()
        
        # Count total users
        count_query = (
            select(func.count(func.distinct(UserModel.id)))
            .outerjoin(user_branches, UserModel.id == user_branches.c.user_id)
            .where(
                or_(
                    user_branches.c.branch_id == branch_id,
                    UserModel.role == UserRole.ADMIN
                )
            )
            .where(UserModel.is_active == True)
            .where(UserModel.deleted_at.is_(None))
        )
        
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0
        
        # Convert to User entities
        users = []
        for model in user_models:
            user = User(
                id=model.id,
                email=model.email,
                username=model.username,
                password_hash=model.password_hash,
                first_name=model.first_name,
                last_name=model.last_name,
                phone=model.phone,
                role=model.role,
                is_active=model.is_active,
                deleted_at=model.deleted_at,
                deleted_by=model.deleted_by,
                created_at=model.created_at,
                updated_at=model.updated_at
            )
            users.append(user)
        
        return users, total

    async def user_has_access_to_branch(self, user_id: int, branch_id: int) -> bool:
        result = await self.session.execute(
            select(user_branches).where(
                and_(
                    user_branches.c.user_id == user_id,
                    user_branches.c.branch_id == branch_id
                )
            )
        )
        return result.first() is not None

    async def set_as_main_branch(self, branch_id: int) -> bool:
        """
        Set a branch as main. First reset all branches to not main,
        then set the specified branch as main.
        """
        # First, reset all branches to not main
        await self.session.execute(
            update(BranchModel).values(is_main=False)
        )
        
        # Then set the specified branch as main
        result = await self.session.execute(
            update(BranchModel)
            .where(BranchModel.id == branch_id)
            .values(is_main=True, updated_at=func.now())
        )
        
        await self.session.flush()
        return result.rowcount > 0