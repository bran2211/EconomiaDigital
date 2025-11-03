from abc import abstractmethod
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime

from app.domain.entities.tipo_categoria import TipoCategoria
from app.domain.repositories.base import BaseRepository


class TipoCategoriaRepository(BaseRepository[TipoCategoria]):
    @abstractmethod
    async def get_by_id_tipo(self, id_tipo: int, include_deleted: bool = False) -> Optional[TipoCategoria]:
        """Get tipo categoria by id_tipo"""
        pass

    @abstractmethod
    async def get_by_slug(self, slug: str, include_deleted: bool = False) -> Optional[TipoCategoria]:
        """Get tipo categoria by slug"""
        pass

    @abstractmethod
    async def get_by_nombre(self, nombre: str, include_deleted: bool = False) -> Optional[TipoCategoria]:
        """Get tipo categoria by nombre (case insensitive)"""
        pass

    @abstractmethod
    async def slug_exists(self, slug: str, exclude_id_tipo: Optional[int] = None) -> bool:
        """Check if slug exists"""
        pass

    @abstractmethod
    async def nombre_exists(self, nombre: str, exclude_id_tipo: Optional[int] = None) -> bool:
        """Check if nombre exists (case insensitive)"""
        pass

    @abstractmethod
    async def id_tipo_exists(self, id_tipo: int) -> bool:
        """Check if id_tipo exists"""
        pass

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        fecha_desde: Optional[datetime] = None,
        fecha_hasta: Optional[datetime] = None,
        con_clases: Optional[bool] = None,
        include_deleted: bool = False,
        sort_by: str = "orden",
        order: str = "asc"
    ) -> Dict[str, Any]:
        """Get paginated tipos categoria with filters"""
        pass

    @abstractmethod
    async def soft_delete(self, id_tipo: int) -> bool:
        """Soft delete tipo categoria"""
        pass

    @abstractmethod
    async def restore(self, id_tipo: int) -> bool:
        """Restore soft deleted tipo categoria"""
        pass

    @abstractmethod
    async def activate(self, id_tipo: int) -> bool:
        """Activate tipo categoria"""
        pass

    @abstractmethod
    async def deactivate(self, id_tipo: int) -> bool:
        """Deactivate tipo categoria"""
        pass

    @abstractmethod
    async def has_active_clases(self, id_tipo: int) -> bool:
        """Check if tipo has active clases"""
        pass

    @abstractmethod
    async def count_clases(self, id_tipo: int, only_active: bool = True) -> int:
        """Count clases for tipo"""
        pass

    @abstractmethod
    async def bulk_upsert(
        self, 
        items: List[Dict[str, Any]], 
        on_conflict: Literal["ignore", "update", "error"] = "error"
    ) -> Dict[str, Any]:
        """Bulk insert or update tipos categoria"""
        pass