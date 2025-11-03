import logging
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from sqlalchemy.exc import SQLAlchemyError

from app.domain.entities.role import Role
from app.domain.repositories.role_repository import RoleRepository
from app.infrastructure.orm.models import RoleModel

logger = logging.getLogger(__name__)


class RoleRepositoryImpl(RoleRepository):
    """Implementación del repositorio de roles usando SQLAlchemy async"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, role: Role) -> Role:
        """Crear un nuevo rol"""
        try:
            role_model = RoleModel(
                name=role.name,
                display_name=role.display_name,
                description=role.description,
                is_active=role.is_active,
                is_system=role.is_system,
                permissions=role.permissions
            )

            self.session.add(role_model)
            await self.session.flush()
            await self.session.refresh(role_model)

            logger.info(f"Rol creado: ID={role_model.id}, name={role.name}")

            return self._model_to_entity(role_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al crear rol: {e}")
            raise

    async def get_by_id(self, role_id: int) -> Optional[Role]:
        """Obtener un rol por su ID"""
        try:
            stmt = select(RoleModel).where(RoleModel.id == role_id)
            result = await self.session.execute(stmt)
            role_model = result.scalar_one_or_none()

            if role_model is None:
                return None

            return self._model_to_entity(role_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener rol {role_id}: {e}")
            raise

    async def get_by_name(self, name: str) -> Optional[Role]:
        """Obtener un rol por su nombre"""
        try:
            stmt = select(RoleModel).where(RoleModel.name == name.lower())
            result = await self.session.execute(stmt)
            role_model = result.scalar_one_or_none()

            if role_model is None:
                return None

            return self._model_to_entity(role_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener rol por nombre {name}: {e}")
            raise

    async def get_all(
        self,
        only_active: bool = True,
        skip: int = 0,
        limit: int = 100
    ) -> List[Role]:
        """Obtener todos los roles con paginación"""
        try:
            stmt = select(RoleModel)

            if only_active:
                stmt = stmt.where(RoleModel.is_active == True)

            stmt = stmt.order_by(RoleModel.name).offset(skip).limit(limit)

            result = await self.session.execute(stmt)
            role_models = result.scalars().all()

            return [self._model_to_entity(model) for model in role_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener todos los roles: {e}")
            raise

    async def update(self, role: Role) -> Optional[Role]:
        """Actualizar un rol existente"""
        try:
            stmt = select(RoleModel).where(RoleModel.id == role.id)
            result = await self.session.execute(stmt)
            role_model = result.scalar_one_or_none()

            if role_model is None:
                return None

            # Actualizar campos
            role_model.name = role.name
            role_model.display_name = role.display_name
            role_model.description = role.description
            role_model.is_active = role.is_active
            role_model.permissions = role.permissions
            # is_system no se actualiza

            await self.session.flush()
            await self.session.refresh(role_model)

            logger.info(f"Rol actualizado: ID={role.id}, name={role.name}")

            return self._model_to_entity(role_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al actualizar rol {role.id}: {e}")
            raise

    async def delete(self, role_id: int) -> bool:
        """Eliminar un rol (solo si no es del sistema)"""
        try:
            # Verificar que el rol existe y puede ser eliminado
            stmt = select(RoleModel).where(RoleModel.id == role_id)
            result = await self.session.execute(stmt)
            role_model = result.scalar_one_or_none()

            if role_model is None:
                logger.warning(f"Rol {role_id} no encontrado")
                return False

            if role_model.is_system:
                logger.warning(f"No se puede eliminar el rol del sistema {role_id}")
                return False

            # TODO: Verificar que no haya usuarios con este rol
            # Esto se implementará cuando se relacione roles con users

            stmt = delete(RoleModel).where(RoleModel.id == role_id)
            result = await self.session.execute(stmt)
            deleted = result.rowcount > 0

            if deleted:
                logger.info(f"Rol {role_id} eliminado")
            else:
                logger.warning(f"Rol {role_id} no encontrado para eliminar")

            return deleted

        except SQLAlchemyError as e:
            logger.error(f"Error al eliminar rol {role_id}: {e}")
            raise

    async def count(self, only_active: bool = True) -> int:
        """Contar total de roles"""
        try:
            stmt = select(func.count()).select_from(RoleModel)

            if only_active:
                stmt = stmt.where(RoleModel.is_active == True)

            result = await self.session.execute(stmt)
            count = result.scalar()

            return count or 0

        except SQLAlchemyError as e:
            logger.error(f"Error al contar roles: {e}")
            raise

    async def exists_by_name(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Verificar si existe un rol con el nombre dado"""
        try:
            stmt = select(func.count()).select_from(RoleModel).where(
                RoleModel.name == name.lower()
            )

            if exclude_id is not None:
                stmt = stmt.where(RoleModel.id != exclude_id)

            result = await self.session.execute(stmt)
            count = result.scalar()

            return (count or 0) > 0

        except SQLAlchemyError as e:
            logger.error(f"Error al verificar existencia de rol {name}: {e}")
            raise

    def _model_to_entity(self, model: RoleModel) -> Role:
        """Convertir modelo SQLAlchemy a entidad de dominio"""
        return Role(
            id=model.id,
            name=model.name,
            display_name=model.display_name,
            description=model.description,
            is_active=model.is_active,
            is_system=model.is_system,
            permissions=model.permissions,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
