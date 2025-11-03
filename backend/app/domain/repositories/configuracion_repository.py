from abc import ABC, abstractmethod
from typing import Optional
from app.domain.entities.configuracion import Configuracion
from app.schemas.configuracion import ConfiguracionUpdate


class ConfiguracionRepository(ABC):
    """Interfaz del repositorio para configuraciones"""

    @abstractmethod
    async def get_single(self) -> Optional[Configuracion]:
        """Obtener la configuración única del sistema"""
        pass

    @abstractmethod
    async def update(self, data: ConfiguracionUpdate) -> Configuracion:
        """Actualizar la configuración del sistema"""
        pass

    @abstractmethod
    async def ensure_seed(self) -> None:
        """Asegurar que existe configuración por defecto"""
        pass