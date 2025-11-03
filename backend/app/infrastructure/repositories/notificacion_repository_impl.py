import logging
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func
from sqlalchemy.exc import SQLAlchemyError

from app.domain.entities.notificacion import Notificacion, TipoNotificacion, RolNotificacion
from app.domain.repositories.notificacion_repository import NotificacionRepository
from app.infrastructure.orm.models import NotificacionModel, TipoNotificacionEnum, RolNotificacionEnum

logger = logging.getLogger(__name__)


class NotificacionRepositoryImpl(NotificacionRepository):
    """Implementación del repositorio de notificaciones usando SQLAlchemy async"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, notificacion: Notificacion) -> Notificacion:
        """Crear una nueva notificación"""
        try:
            # Convertir enum de dominio a enum de modelo
            tipo_enum = TipoNotificacionEnum[notificacion.tipo.name]

            # Convertir rol de dominio a valor string (no enum)
            # SQLAlchemy manejará la conversión al enum de la BD
            rol_value = None
            if notificacion.rol:
                rol_value = notificacion.rol.value  # Usar el valor directamente: 'admin', 'manager', 'sales'

            # Crear modelo
            notif_model = NotificacionModel(
                tipo=tipo_enum,
                titulo=notificacion.titulo,
                mensaje=notificacion.mensaje,
                usuario_id=notificacion.usuario_id,
                rol=rol_value,  # Pasar el valor string directamente
                leida=notificacion.leida,
                producto_id=notificacion.producto_id,
                metadata_=notificacion.metadata
            )

            self.session.add(notif_model)
            await self.session.flush()
            await self.session.refresh(notif_model)

            logger.info(
                f"Notificación creada: ID={notif_model.id}, tipo={notificacion.tipo}, "
                f"usuario_id={notificacion.usuario_id}, rol={notificacion.rol}"
            )

            return self._model_to_entity(notif_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al crear notificación: {e}")
            raise

    async def get_by_id(self, notificacion_id: int) -> Optional[Notificacion]:
        """Obtener una notificación por su ID"""
        try:
            stmt = select(NotificacionModel).where(NotificacionModel.id == notificacion_id)
            result = await self.session.execute(stmt)
            notif_model = result.scalar_one_or_none()

            if notif_model is None:
                return None

            return self._model_to_entity(notif_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener notificación {notificacion_id}: {e}")
            raise

    async def get_by_usuario(
        self,
        usuario_id: int,
        solo_no_leidas: bool = False,
        limit: int = 100,
        offset: int = 0
    ) -> List[Notificacion]:
        """Obtener notificaciones de un usuario específico"""
        try:
            stmt = select(NotificacionModel).where(
                NotificacionModel.usuario_id == usuario_id
            )

            if solo_no_leidas:
                stmt = stmt.where(NotificacionModel.leida == False)

            stmt = stmt.order_by(
                NotificacionModel.fecha_creacion.desc()
            ).limit(limit).offset(offset)

            result = await self.session.execute(stmt)
            notif_models = result.scalars().all()

            return [self._model_to_entity(model) for model in notif_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener notificaciones del usuario {usuario_id}: {e}")
            raise

    async def get_by_rol(
        self,
        rol: RolNotificacion,
        solo_no_leidas: bool = False,
        limit: int = 100,
        offset: int = 0
    ) -> List[Notificacion]:
        """Obtener notificaciones dirigidas a un rol específico"""
        try:
            stmt = select(NotificacionModel).where(
                NotificacionModel.rol == rol.value
            )

            if solo_no_leidas:
                stmt = stmt.where(NotificacionModel.leida == False)

            stmt = stmt.order_by(
                NotificacionModel.fecha_creacion.desc()
            ).limit(limit).offset(offset)

            result = await self.session.execute(stmt)
            notif_models = result.scalars().all()

            return [self._model_to_entity(model) for model in notif_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener notificaciones del rol {rol}: {e}")
            raise

    async def marcar_como_leida(self, notificacion_id: int) -> Optional[Notificacion]:
        """Marcar una notificación como leída"""
        try:
            stmt = select(NotificacionModel).where(
                NotificacionModel.id == notificacion_id
            )
            result = await self.session.execute(stmt)
            notif_model = result.scalar_one_or_none()

            if notif_model is None:
                return None

            notif_model.leida = True
            notif_model.fecha_lectura = datetime.now()

            await self.session.flush()
            await self.session.refresh(notif_model)

            logger.info(f"Notificación {notificacion_id} marcada como leída")
            return self._model_to_entity(notif_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al marcar notificación {notificacion_id} como leída: {e}")
            raise

    async def marcar_todas_como_leidas_usuario(self, usuario_id: int) -> int:
        """Marcar todas las notificaciones de un usuario como leídas"""
        try:
            stmt = (
                update(NotificacionModel)
                .where(NotificacionModel.usuario_id == usuario_id)
                .where(NotificacionModel.leida == False)
                .values(leida=True, fecha_lectura=datetime.now())
            )

            result = await self.session.execute(stmt)
            count = result.rowcount

            logger.info(f"{count} notificaciones marcadas como leídas para usuario {usuario_id}")
            return count

        except SQLAlchemyError as e:
            logger.error(f"Error al marcar notificaciones del usuario {usuario_id} como leídas: {e}")
            raise

    async def count_no_leidas_usuario(self, usuario_id: int) -> int:
        """Contar notificaciones no leídas de un usuario"""
        try:
            stmt = select(func.count()).select_from(NotificacionModel).where(
                NotificacionModel.usuario_id == usuario_id,
                NotificacionModel.leida == False
            )

            result = await self.session.execute(stmt)
            count = result.scalar()

            return count or 0

        except SQLAlchemyError as e:
            logger.error(f"Error al contar notificaciones no leídas del usuario {usuario_id}: {e}")
            raise

    async def count_no_leidas_rol(self, rol: RolNotificacion) -> int:
        """Contar notificaciones no leídas para un rol"""
        try:
            stmt = select(func.count()).select_from(NotificacionModel).where(
                NotificacionModel.rol == rol.value,
                NotificacionModel.leida == False
            )

            result = await self.session.execute(stmt)
            count = result.scalar()

            return count or 0

        except SQLAlchemyError as e:
            logger.error(f"Error al contar notificaciones no leídas del rol {rol}: {e}")
            raise

    async def delete(self, notificacion_id: int) -> bool:
        """Eliminar una notificación"""
        try:
            stmt = delete(NotificacionModel).where(
                NotificacionModel.id == notificacion_id
            )

            result = await self.session.execute(stmt)
            deleted = result.rowcount > 0

            if deleted:
                logger.info(f"Notificación {notificacion_id} eliminada")
            else:
                logger.warning(f"Notificación {notificacion_id} no encontrada para eliminar")

            return deleted

        except SQLAlchemyError as e:
            logger.error(f"Error al eliminar notificación {notificacion_id}: {e}")
            raise

    async def delete_leidas_antiguas(self, dias: int = 30) -> int:
        """Eliminar notificaciones leídas antiguas (limpieza periódica)"""
        try:
            fecha_limite = datetime.now() - timedelta(days=dias)

            stmt = delete(NotificacionModel).where(
                NotificacionModel.leida == True,
                NotificacionModel.fecha_lectura <= fecha_limite
            )

            result = await self.session.execute(stmt)
            count = result.rowcount

            logger.info(f"{count} notificaciones leídas antiguas eliminadas (>{dias} días)")
            return count

        except SQLAlchemyError as e:
            logger.error(f"Error al eliminar notificaciones antiguas: {e}")
            raise

    def _model_to_entity(self, model: NotificacionModel) -> Notificacion:
        """Convertir modelo SQLAlchemy a entidad de dominio"""
        # Convertir enum de modelo a enum de dominio
        tipo_dominio = TipoNotificacion[model.tipo.name]

        # Convertir rol si existe
        # Como ahora rol es String en el modelo, convertir por valor
        rol_dominio = None
        if model.rol:
            # model.rol es un string ('admin', 'manager', 'sales')
            # Convertir a RolNotificacion usando el valor
            for rol_enum in RolNotificacion:
                if rol_enum.value == model.rol:
                    rol_dominio = rol_enum
                    break

        return Notificacion(
            id=model.id,
            tipo=tipo_dominio,
            titulo=model.titulo,
            mensaje=model.mensaje,
            usuario_id=model.usuario_id,
            rol=rol_dominio,
            leida=model.leida,
            fecha_creacion=model.fecha_creacion,
            fecha_lectura=model.fecha_lectura,
            producto_id=model.producto_id,
            metadata=model.metadata_
        )
