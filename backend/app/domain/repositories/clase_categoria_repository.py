from abc import abstractmethod
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime

from app.domain.entities.clase_categoria import ClaseCategoria
from app.domain.repositories.base import BaseRepository


class ClaseCategoriaRepository(BaseRepository[ClaseCategoria]):
    @abstractmethod
    async def get_by_id_clase(self, id_clase: int, include_deleted: bool = False) -> Optional[ClaseCategoria]:
        """Get clase categoria by id_clase"""
        pass

    @abstractmethod
    async def get_by_slug_and_tipo(self, slug: str, tipo_id: int, include_deleted: bool = False) -> Optional[ClaseCategoria]:
        """Get clase categoria by slug and tipo_id"""
        pass

    @abstractmethod
    async def get_by_nombre_and_tipo(self, nombre: str, tipo_id: int, include_deleted: bool = False) -> Optional[ClaseCategoria]:
        """Get clase categoria by nombre and tipo_id (case insensitive)"""
        pass

    @abstractmethod
    async def slug_exists_in_tipo(self, slug: str, tipo_id: int, exclude_id_clase: Optional[int] = None) -> bool:
        """Check if slug exists within tipo"""
        pass

    @abstractmethod
    async def nombre_exists_in_tipo(self, nombre: str, tipo_id: int, exclude_id_clase: Optional[int] = None) -> bool:
        """Check if nombre exists within tipo (case insensitive)"""
        pass

    @abstractmethod
    async def id_clase_exists(self, id_clase: int) -> bool:
        """Check if id_clase exists"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        tipo_id: Optional[int] = None,
        is_active: Optional[bool] = None,
        fecha_desde: Optional[datetime] = None,
        fecha_hasta: Optional[datetime] = None,
        include_deleted: bool = False,
        sort_by: str = "orden",
        order: str = "asc"
    ) -> Dict[str, Any]:
        """Get paginated clases categoria with filters"""
        pass

    @abstractmethod
    async def get_by_tipo_id(
        self,
        tipo_id: int,
        is_active: Optional[bool] = None,
        include_deleted: bool = False
    ) -> List[ClaseCategoria]:
        """Get all clases for a tipo"""
        pass

    @abstractmethod
    async def soft_delete(self, id_clase: int) -> bool:
        """Soft delete clase categoria"""
        pass

    @abstractmethod
    async def restore(self, id_clase: int) -> bool:
        """Restore soft deleted clase categoria"""
        pass

    @abstractmethod
    async def activate(self, id_clase: int) -> bool:
        """Activate clase categoria"""
        pass

    @abstractmethod
    async def deactivate(self, id_clase: int) -> bool:
        """Deactivate clase categoria"""
        pass

    @abstractmethod
    async def bulk_upsert(
        self, 
        items: List[Dict[str, Any]], 
        on_conflict: Literal["ignore", "update", "error"] = "error"
    ) -> Dict[str, Any]:
        """Bulk insert or update clases categoria"""
        pass