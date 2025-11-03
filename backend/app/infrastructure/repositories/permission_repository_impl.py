import logging
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete, insert, case
from sqlalchemy.exc import SQLAlchemyError

from app.domain.entities.permission import Permission
from app.domain.repositories.permission_repository import PermissionRepository
from app.infrastructure.orm.models import PermissionModel, role_permissions

logger = logging.getLogger(__name__)


class PermissionRepositoryImpl(PermissionRepository):
    """Implementación del repositorio de permisos usando SQLAlchemy async"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, permission: Permission) -> Permission:
        """Crear un nuevo permiso"""
        try:
            permission_model = PermissionModel(
                name=permission.name,
                display_name=permission.display_name,
                description=permission.description,
                resource=permission.resource,
                action=permission.action,
                is_active=permission.is_active,
                category=permission.category
            )

            self.session.add(permission_model)
            await self.session.flush()
            await self.session.refresh(permission_model)

            logger.info(f"Permiso creado: ID={permission_model.id}, name={permission.name}")

            return self._model_to_entity(permission_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al crear permiso: {e}")
            raise

    async def get_by_id(self, permission_id: int) -> Optional[Permission]:
        """Obtener un permiso por su ID"""
        try:
            stmt = select(PermissionModel).where(PermissionModel.id == permission_id)
            result = await self.session.execute(stmt)
            permission_model = result.scalar_one_or_none()

            if permission_model is None:
                return None

            return self._model_to_entity(permission_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener permiso {permission_id}: {e}")
            raise

    async def get_by_name(self, name: str) -> Optional[Permission]:
        """Obtener un permiso por su nombre"""
        try:
            stmt = select(PermissionModel).where(PermissionModel.name == name.lower())
            result = await self.session.execute(stmt)
            permission_model = result.scalar_one_or_none()

            if permission_model is None:
                return None

            return self._model_to_entity(permission_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener permiso por nombre {name}: {e}")
            raise

    async def get_all(
        self,
        only_active: bool = True,
        resource: Optional[str] = None,
        category: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Permission]:
        """Obtener todos los permisos con filtros y paginación"""
        try:
            stmt = select(PermissionModel)

            if only_active:
                stmt = stmt.where(PermissionModel.is_active == True)

            if resource:
                stmt = stmt.where(PermissionModel.resource == resource.lower())

            if category:
                stmt = stmt.where(PermissionModel.category == category)

            # MySQL no soporta NULLS LAST, usamos CASE WHEN para poner NULL al final
            stmt = stmt.order_by(
                case((PermissionModel.category.is_(None), 1), else_=0),
                PermissionModel.category,
                PermissionModel.resource,
                PermissionModel.action
            ).offset(skip).limit(limit)

            result = await self.session.execute(stmt)
            permission_models = result.scalars().all()

            return [self._model_to_entity(model) for model in permission_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener todos los permisos: {e}")
            raise

    async def get_by_resource(self, resource: str) -> List[Permission]:
        """Obtener todos los permisos de un recurso específico"""
        try:
            stmt = select(PermissionModel).where(
                PermissionModel.resource == resource.lower(),
                PermissionModel.is_active == True
            ).order_by(PermissionModel.action)

            result = await self.session.execute(stmt)
            permission_models = result.scalars().all()

            return [self._model_to_entity(model) for model in permission_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener permisos del recurso {resource}: {e}")
            raise

    async def get_by_category(self, category: str) -> List[Permission]:
        """Obtener todos los permisos de una categoría"""
        try:
            stmt = select(PermissionModel).where(
                PermissionModel.category == category,
                PermissionModel.is_active == True
            ).order_by(PermissionModel.resource, PermissionModel.action)

            result = await self.session.execute(stmt)
            permission_models = result.scalars().all()

            return [self._model_to_entity(model) for model in permission_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener permisos de categoría {category}: {e}")
            raise

    async def update(self, permission: Permission) -> Optional[Permission]:
        """Actualizar un permiso existente"""
        try:
            stmt = select(PermissionModel).where(PermissionModel.id == permission.id)
            result = await self.session.execute(stmt)
            permission_model = result.scalar_one_or_none()

            if permission_model is None:
                return None

            # Actualizar campos
            permission_model.name = permission.name
            permission_model.display_name = permission.display_name
            permission_model.description = permission.description
            permission_model.resource = permission.resource
            permission_model.action = permission.action
            permission_model.is_active = permission.is_active
            permission_model.category = permission.category

            await self.session.flush()
            await self.session.refresh(permission_model)

            logger.info(f"Permiso actualizado: ID={permission.id}, name={permission.name}")

            return self._model_to_entity(permission_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al actualizar permiso {permission.id}: {e}")
            raise

    async def delete(self, permission_id: int) -> bool:
        """Eliminar un permiso"""
        try:
            stmt = delete(PermissionModel).where(PermissionModel.id == permission_id)
            result = await self.session.execute(stmt)
            deleted = result.rowcount > 0

            if deleted:
                logger.info(f"Permiso {permission_id} eliminado")
            else:
                logger.warning(f"Permiso {permission_id} no encontrado para eliminar")

            return deleted

        except SQLAlchemyError as e:
            logger.error(f"Error al eliminar permiso {permission_id}: {e}")
            raise

    async def count(
        self,
        only_active: bool = True,
        resource: Optional[str] = None,
        category: Optional[str] = None
    ) -> int:
        """Contar total de permisos con filtros"""
        try:
            stmt = select(func.count()).select_from(PermissionModel)

            if only_active:
                stmt = stmt.where(PermissionModel.is_active == True)

            if resource:
                stmt = stmt.where(PermissionModel.resource == resource.lower())

            if category:
                stmt = stmt.where(PermissionModel.category == category)

            result = await self.session.execute(stmt)
            count = result.scalar()

            return count or 0

        except SQLAlchemyError as e:
            logger.error(f"Error al contar permisos: {e}")
            raise

    async def exists_by_name(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Verificar si existe un permiso con el nombre dado"""
        try:
            stmt = select(func.count()).select_from(PermissionModel).where(
                PermissionModel.name == name.lower()
            )

            if exclude_id is not None:
                stmt = stmt.where(PermissionModel.id != exclude_id)

            result = await self.session.execute(stmt)
            count = result.scalar()

            return (count or 0) > 0

        except SQLAlchemyError as e:
            logger.error(f"Error al verificar existencia de permiso {name}: {e}")
            raise

    async def get_by_role_id(self, role_id: int) -> List[Permission]:
        """Obtener todos los permisos asignados a un rol"""
        try:
            stmt = (
                select(PermissionModel)
                .join(role_permissions, role_permissions.c.permission_id == PermissionModel.id)
                .where(role_permissions.c.role_id == role_id)
                .where(PermissionModel.is_active == True)
                .order_by(PermissionModel.resource, PermissionModel.action)
            )

            result = await self.session.execute(stmt)
            permission_models = result.scalars().all()

            return [self._model_to_entity(model) for model in permission_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener permisos del rol {role_id}: {e}")
            raise

    async def assign_to_role(self, role_id: int, permission_ids: List[int]) -> bool:
        """Asignar múltiples permisos a un rol"""
        try:
            # Insertar solo los permisos que no existen ya
            for permission_id in permission_ids:
                # Verificar si ya existe
                stmt_check = select(role_permissions).where(
                    role_permissions.c.role_id == role_id,
                    role_permissions.c.permission_id == permission_id
                )
                result = await self.session.execute(stmt_check)
                exists = result.first() is not None

                if not exists:
                    stmt_insert = insert(role_permissions).values(
                        role_id=role_id,
                        permission_id=permission_id
                    )
                    await self.session.execute(stmt_insert)

            logger.info(f"Permisos asignados al rol {role_id}: {permission_ids}")
            return True

        except SQLAlchemyError as e:
            logger.error(f"Error al asignar permisos al rol {role_id}: {e}")
            raise

    async def remove_from_role(self, role_id: int, permission_ids: List[int]) -> bool:
        """Remover múltiples permisos de un rol"""
        try:
            stmt = delete(role_permissions).where(
                role_permissions.c.role_id == role_id,
                role_permissions.c.permission_id.in_(permission_ids)
            )
            result = await self.session.execute(stmt)

            logger.info(f"Permisos removidos del rol {role_id}: {permission_ids}")
            return result.rowcount > 0

        except SQLAlchemyError as e:
            logger.error(f"Error al remover permisos del rol {role_id}: {e}")
            raise

    async def sync_role_permissions(self, role_id: int, permission_ids: List[int]) -> bool:
        """Sincronizar permisos de un rol (reemplazar todos)"""
        try:
            # Eliminar todos los permisos actuales del rol
            stmt_delete = delete(role_permissions).where(role_permissions.c.role_id == role_id)
            await self.session.execute(stmt_delete)

            # Insertar los nuevos permisos
            if permission_ids:
                for permission_id in permission_ids:
                    stmt_insert = insert(role_permissions).values(
                        role_id=role_id,
                        permission_id=permission_id
                    )
                    await self.session.execute(stmt_insert)

            logger.info(f"Permisos sincronizados para rol {role_id}: {permission_ids}")
            return True

        except SQLAlchemyError as e:
            logger.error(f"Error al sincronizar permisos del rol {role_id}: {e}")
            raise

    def _model_to_entity(self, model: PermissionModel) -> Permission:
        """Convertir modelo SQLAlchemy a entidad de dominio"""
        return Permission(
            id=model.id,
            name=model.name,
            display_name=model.display_name,
            description=model.description,
            resource=model.resource,
            action=model.action,
            is_active=model.is_active,
            category=model.category,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
