import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.domain.entities.configuracion import Configuracion
from app.domain.repositories.configuracion_repository import ConfiguracionRepository
from app.infrastructure.orm.models import ConfiguracionModel, ConfiguracionHistorialModel
from app.schemas.configuracion import ConfiguracionUpdate

logger = logging.getLogger(__name__)


class ConfiguracionRepositoryImpl(ConfiguracionRepository):
    """Implementación del repositorio de configuraciones usando SQLAlchemy async"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_single(self) -> Optional[Configuracion]:
        """Obtener la configuración única del sistema"""
        try:
            # Buscar la primera (y única) configuración
            stmt = select(ConfiguracionModel).limit(1)
            result = await self.session.execute(stmt)
            config_model = result.scalar_one_or_none()

            if config_model is None:
                logger.warning("No se encontró configuración en la base de datos")
                return None

            return self._model_to_entity(config_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener configuración: {e}")
            raise

    async def update(self, data: ConfiguracionUpdate) -> Configuracion:
        """Actualizar la configuración del sistema"""
        try:
            # Obtener la configuración existente
            stmt = select(ConfiguracionModel).limit(1)
            result = await self.session.execute(stmt)
            config_model = result.scalar_one_or_none()

            if config_model is None:
                # Si no existe configuración, crear una nueva con datos por defecto
                await self.ensure_seed()
                # Obtener la configuración recién creada
                result = await self.session.execute(stmt)
                config_model = result.scalar_one()

            # Guardar valores originales para el historial
            valores_originales = {}
            update_data = data.dict(exclude_unset=True, exclude_none=True)

            # Registrar cambios en el historial
            for field, new_value in update_data.items():
                if hasattr(config_model, field):
                    old_value = getattr(config_model, field)

                    # Solo registrar si el valor cambió
                    if old_value != new_value:
                        valores_originales[field] = old_value

                        # Crear registro de historial
                        historial_entry = ConfiguracionHistorialModel(
                            configuracion_id=config_model.id,
                            campo_modificado=field,
                            valor_anterior=str(old_value) if old_value is not None else None,
                            valor_nuevo=str(new_value) if new_value is not None else None,
                            usuario_id=None  # TODO: Obtener usuario actual cuando se implemente autenticación
                        )
                        self.session.add(historial_entry)

                    # Actualizar el campo
                    setattr(config_model, field, new_value)

            await self.session.flush()
            await self.session.refresh(config_model)

            logger.info(f"Configuración actualizada: ID={config_model.id}, Campos modificados: {list(valores_originales.keys())}")
            return self._model_to_entity(config_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al actualizar configuración: {e}")
            raise

    async def ensure_seed(self) -> None:
        """Asegurar que existe configuración por defecto"""
        try:
            # Verificar si ya existe configuración
            stmt = select(ConfiguracionModel).limit(1)
            result = await self.session.execute(stmt)
            existing_config = result.scalar_one_or_none()

            if existing_config is None:
                # Crear configuración por defecto
                default_config = ConfiguracionModel(
                    nombre_empresa="CompraFácil INSSA",
                    telefono="+502 2222-3333",
                    correo="info@comprafacil.com.gt",
                    direccion="Guatemala, Guatemala",
                    moneda="GTQ",
                    facebook_url="https://facebook.com/comprafacil",
                    instagram_url="https://instagram.com/comprafacil",
                    tiktok_url="https://tiktok.com/@comprafacil"
                )

                self.session.add(default_config)
                await self.session.flush()
                logger.info("Configuración por defecto creada")

        except SQLAlchemyError as e:
            logger.error(f"Error al crear configuración por defecto: {e}")
            raise

    async def get_historial(self, limit: int = 50) -> list:
        """Obtener historial de cambios de configuración"""
        try:
            from sqlalchemy.orm import selectinload

            stmt = (
                select(ConfiguracionHistorialModel)
                .options(selectinload(ConfiguracionHistorialModel.usuario))
                .order_by(ConfiguracionHistorialModel.created_at.desc())
                .limit(limit)
            )

            result = await self.session.execute(stmt)
            historial_models = result.scalars().all()

            historial_data = []
            for entry in historial_models:
                historial_data.append({
                    'id': entry.id,
                    'campo_modificado': entry.campo_modificado,
                    'valor_anterior': entry.valor_anterior,
                    'valor_nuevo': entry.valor_nuevo,
                    'usuario': entry.usuario.username if entry.usuario else 'Sistema',
                    'created_at': entry.created_at.isoformat()
                })

            return historial_data

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener historial: {e}")
            return []

    def _model_to_entity(self, model: ConfiguracionModel) -> Configuracion:
        """Convertir modelo SQLAlchemy a entidad de dominio"""
        return Configuracion(
            id=model.id,
            nombre_empresa=model.nombre_empresa,
            logo_url=model.logo_url,
            telefono=model.telefono,
            correo=model.correo,
            direccion=model.direccion,
            moneda=model.moneda,
            facebook_url=model.facebook_url,
            instagram_url=model.instagram_url,
            tiktok_url=model.tiktok_url,
            terms_url=model.terms_url,
            privacy_url=model.privacy_url,
            created_at=model.created_at,
            updated_at=model.updated_at
        )