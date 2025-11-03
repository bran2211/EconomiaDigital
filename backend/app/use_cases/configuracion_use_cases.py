import logging
from typing import Optional

from app.domain.entities.configuracion import Configuracion
from app.domain.repositories.configuracion_repository import ConfiguracionRepository
from app.schemas.configuracion import ConfiguracionUpdate

logger = logging.getLogger(__name__)


class ConfiguracionUseCases:
    """Casos de uso para la gestión de configuraciones"""

    def __init__(self, configuracion_repo: ConfiguracionRepository):
        self.configuracion_repo = configuracion_repo

    async def get_configuracion(self) -> Configuracion:
        """
        Obtener la configuración del sistema.
        Siempre retorna una configuración válida, creando una por defecto si no existe.
        """
        try:
            # Intentar obtener configuración existente
            config = await self.configuracion_repo.get_single()

            if config is None:
                # Si no existe, asegurar que se cree la configuración por defecto
                logger.info("No existe configuración, creando configuración por defecto")
                await self.configuracion_repo.ensure_seed()

                # Obtener la configuración recién creada
                config = await self.configuracion_repo.get_single()

                if config is None:
                    # Como fallback, crear configuración en memoria
                    logger.warning("No se pudo crear configuración en BD, usando configuración por defecto en memoria")
                    config = self._get_default_configuration()

            logger.info(f"Configuración obtenida: {config.nombre_empresa}")
            return config

        except Exception as e:
            logger.error(f"Error al obtener configuración: {e}")
            # En caso de error, devolver configuración por defecto en memoria
            logger.warning("Usando configuración por defecto debido a error")
            return self._get_default_configuration()

    async def update_configuracion(self, data: ConfiguracionUpdate) -> Configuracion:
        """
        Actualizar la configuración del sistema.
        """
        try:
            logger.info(f"Actualizando configuración con: {data.dict(exclude_unset=True)}")

            # Asegurar que existe configuración base
            await self.configuracion_repo.ensure_seed()

            # Actualizar configuración
            updated_config = await self.configuracion_repo.update(data)

            logger.info(f"Configuración actualizada exitosamente: ID={updated_config.id}")
            return updated_config

        except Exception as e:
            logger.error(f"Error al actualizar configuración: {e}")
            raise

    def _get_default_configuration(self) -> Configuracion:
        """Obtener configuración por defecto en memoria como fallback"""
        return Configuracion(
            id=1,
            nombre_empresa="CompraFácil INSSA",
            logo_url=None,
            telefono="+502 2222-3333",
            correo="info@comprafacil.com.gt",
            direccion="Guatemala, Guatemala",
            moneda="GTQ",
            color_primario="#0303b5",
            color_secundario="#f59e0b",
            facebook_url="https://facebook.com/comprafacil",
            instagram_url="https://instagram.com/comprafacil",
            tiktok_url="https://tiktok.com/@comprafacil",
            terms_url=None,
            privacy_url=None
        )