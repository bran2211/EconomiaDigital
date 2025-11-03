from typing import Optional, Dict, Any, List, Literal
from datetime import datetime
import math
import re
import unicodedata

from sqlalchemy import or_, select, and_, func, asc, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.domain.entities.clase_categoria import ClaseCategoria
from app.domain.repositories.clase_categoria_repository import ClaseCategoriaRepository
from app.infrastructure.orm.models import ClaseCategoriaModel, TipoCategoriaModel


class ClaseCategoriaRepositoryImpl(ClaseCategoriaRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    def _model_to_entity(self, model: ClaseCategoriaModel) -> ClaseCategoria:
        return ClaseCategoria(
            id_clase=model.id_clase,
            tipo_id=model.tipo_id,
            nombre=model.nombre,
            slug=model.slug,
            descripcion=model.descripcion,
            orden=model.orden,
            is_active=model.is_active,
            meta_title=model.meta_title,
            meta_description=model.meta_description,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
        )

    def _entity_to_model(self, entity: ClaseCategoria) -> ClaseCategoriaModel:
        model_data = {
            "id_clase": entity.id_clase,
            "tipo_id": entity.tipo_id,
            "nombre": entity.nombre.strip(),
            "slug": entity.slug,
            "descripcion": entity.descripcion,
            "orden": entity.orden,
            "is_active": entity.is_active,
            "meta_title": entity.meta_title,
            "meta_description": entity.meta_description,
            "deleted_at": entity.deleted_at,
        }
        
        if entity.created_at:
            model_data["created_at"] = entity.created_at
        if entity.updated_at:
            model_data["updated_at"] = entity.updated_at
            
        return ClaseCategoriaModel(**model_data)

    def _normalize_nombre(self, nombre: str) -> str:
        """Normalize nombre: trim and collapse spaces"""
        return ' '.join(nombre.strip().split())

    def _generate_slug(self, nombre: str) -> str:
        """Generate URL-friendly slug from nombre"""
        # Normalize unicode and convert to lowercase
        slug = unicodedata.normalize('NFKD', nombre.lower())
        # Remove accents
        slug = ''.join(c for c in slug if not unicodedata.combining(c))
        # Replace spaces and special chars with hyphens
        slug = re.sub(r'[^\w\s-]', '', slug)
        slug = re.sub(r'[-\s]+', '-', slug)
        # Remove leading/trailing hyphens and limit length
        slug = slug.strip('-')[:150]
        return slug

    async def get_by_id(self, id: int) -> Optional[ClaseCategoria]:
        """Base repository method - maps to get_by_id_clase"""
        return await self.get_by_id_clase(id)

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[ClaseCategoria]:
        """Get all clase categorias with pagination"""
        query = select(ClaseCategoriaModel).where(
            ClaseCategoriaModel.deleted_at.is_(None)
        ).order_by(asc(ClaseCategoriaModel.orden)).offset(skip).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    async def get_by_id_clase(self, id_clase: int, include_deleted: bool = False) -> Optional[ClaseCategoria]:
        query = select(ClaseCategoriaModel).where(ClaseCategoriaModel.id_clase == id_clase)
        if not include_deleted:
            query = query.where(ClaseCategoriaModel.deleted_at.is_(None))
        
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_slug_and_tipo(self, slug: str, tipo_id: int, include_deleted: bool = False) -> Optional[ClaseCategoria]:
        query = select(ClaseCategoriaModel).where(
            and_(
                ClaseCategoriaModel.slug == slug.lower(),
                ClaseCategoriaModel.tipo_id == tipo_id
            )
        )
        if not include_deleted:
            query = query.where(ClaseCategoriaModel.deleted_at.is_(None))
        
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_nombre_and_tipo(self, nombre: str, tipo_id: int, include_deleted: bool = False) -> Optional[ClaseCategoria]:
        normalized = self._normalize_nombre(nombre)
        query = select(ClaseCategoriaModel).where(
            and_(
                func.lower(ClaseCategoriaModel.nombre) == normalized.lower(),
                ClaseCategoriaModel.tipo_id == tipo_id
            )
        )
        if not include_deleted:
            query = query.where(ClaseCategoriaModel.deleted_at.is_(None))
        
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def slug_exists_in_tipo(self, slug: str, tipo_id: int, exclude_id_clase: Optional[int] = None) -> bool:
        query = select(ClaseCategoriaModel.id_clase).where(
            and_(
                ClaseCategoriaModel.slug == slug.lower(),
                ClaseCategoriaModel.tipo_id == tipo_id,
                ClaseCategoriaModel.deleted_at.is_(None)
            )
        )
        if exclude_id_clase:
            query = query.where(ClaseCategoriaModel.id_clase != exclude_id_clase)
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def nombre_exists_in_tipo(self, nombre: str, tipo_id: int, exclude_id_clase: Optional[int] = None) -> bool:
        normalized = self._normalize_nombre(nombre)
        query = select(ClaseCategoriaModel.id_clase).where(
            and_(
                func.lower(ClaseCategoriaModel.nombre) == normalized.lower(),
                ClaseCategoriaModel.tipo_id == tipo_id,
                ClaseCategoriaModel.deleted_at.is_(None)
            )
        )
        if exclude_id_clase:
            query = query.where(ClaseCategoriaModel.id_clase != exclude_id_clase)
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def id_clase_exists(self, id_clase: int) -> bool:
        query = select(ClaseCategoriaModel.id_clase).where(ClaseCategoriaModel.id_clase == id_clase)
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def create(self, entity: ClaseCategoria) -> ClaseCategoria:
        # Normalize and generate slug if needed
        entity.nombre = self._normalize_nombre(entity.nombre)
        if not entity.slug:
            entity.slug = self._generate_slug(entity.nombre)

        entity.created_at = datetime.utcnow()
        model = self._entity_to_model(entity)
        
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def update(self, entity: ClaseCategoria) -> ClaseCategoria:
        result = await self.session.execute(
            select(ClaseCategoriaModel).where(ClaseCategoriaModel.id_clase == entity.id_clase)
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Clase categoría con id_clase {entity.id_clase} no encontrado")

        # Normalize and update fields
        entity.nombre = self._normalize_nombre(entity.nombre)
        if not entity.slug:
            entity.slug = self._generate_slug(entity.nombre)

        entity.updated_at = datetime.utcnow()

        model.tipo_id = entity.tipo_id
        model.nombre = entity.nombre
        model.slug = entity.slug
        model.descripcion = entity.descripcion
        model.orden = entity.orden
        model.is_active = entity.is_active
        model.meta_title = entity.meta_title
        model.meta_description = entity.meta_description
        model.updated_at = entity.updated_at

        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def delete(self, id: int) -> bool:
        """Base repository method - maps to soft_delete"""
        return await self.soft_delete(id)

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
        
        query = select(ClaseCategoriaModel)
        
        if not include_deleted:
            query = query.where(ClaseCategoriaModel.deleted_at.is_(None))
        
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    ClaseCategoriaModel.nombre.ilike(search_pattern),
                    ClaseCategoriaModel.slug.ilike(search_pattern),
                    ClaseCategoriaModel.descripcion.ilike(search_pattern),
                    ClaseCategoriaModel.id_clase.like(search_pattern)
                )
            )
        
        if tipo_id is not None:
            query = query.where(ClaseCategoriaModel.tipo_id == tipo_id)
        
        if is_active is not None:
            query = query.where(ClaseCategoriaModel.is_active == is_active)
        
        if fecha_desde:
            query = query.where(ClaseCategoriaModel.created_at >= fecha_desde)
        
        if fecha_hasta:
            query = query.where(ClaseCategoriaModel.created_at <= fecha_hasta)
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        
        # Ordenamiento
        order_column = getattr(ClaseCategoriaModel, sort_by, ClaseCategoriaModel.orden)
        if order.lower() == "desc":
            query = query.order_by(desc(order_column))
        else:
            query = query.order_by(asc(order_column))
        
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        clases = [self._model_to_entity(model) for model in models]
        
        total_pages = math.ceil(total / limit) if total > 0 else 1
        
        return {
            "clases": clases,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            }
        }

    async def get_by_tipo_id(
        self,
        tipo_id: int,
        is_active: Optional[bool] = None,
        include_deleted: bool = False
    ) -> List[ClaseCategoria]:
        query = select(ClaseCategoriaModel).where(ClaseCategoriaModel.tipo_id == tipo_id)
        
        if not include_deleted:
            query = query.where(ClaseCategoriaModel.deleted_at.is_(None))
        
        if is_active is not None:
            query = query.where(ClaseCategoriaModel.is_active == is_active)
        
        query = query.order_by(asc(ClaseCategoriaModel.orden))
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        return [self._model_to_entity(model) for model in models]

    async def soft_delete(self, id_clase: int) -> bool:
        result = await self.session.execute(
            select(ClaseCategoriaModel).where(
                and_(
                    ClaseCategoriaModel.id_clase == id_clase,
                    ClaseCategoriaModel.deleted_at.is_(None)
                )
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        model.deleted_at = datetime.utcnow()
        await self.session.flush()
        return True

    async def restore(self, id_clase: int) -> bool:
        result = await self.session.execute(
            select(ClaseCategoriaModel).where(
                and_(
                    ClaseCategoriaModel.id_clase == id_clase,
                    ClaseCategoriaModel.deleted_at.is_not(None)
                )
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        model.deleted_at = None
        model.updated_at = datetime.utcnow()
        await self.session.flush()
        return True

    async def activate(self, id_clase: int) -> bool:
        result = await self.session.execute(
            select(ClaseCategoriaModel).where(ClaseCategoriaModel.id_clase == id_clase)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        model.is_active = True
        model.updated_at = datetime.utcnow()
        await self.session.flush()
        return True

    async def deactivate(self, id_clase: int) -> bool:
        result = await self.session.execute(
            select(ClaseCategoriaModel).where(ClaseCategoriaModel.id_clase == id_clase)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False

        model.is_active = False
        model.updated_at = datetime.utcnow()
        await self.session.flush()
        return True

    async def bulk_upsert(
        self, 
        items: List[Dict[str, Any]], 
        on_conflict: Literal["ignore", "update", "error"] = "error"
    ) -> Dict[str, Any]:
        created = 0
        updated = 0
        errors = []
        
        for item_data in items:
            try:
                id_clase = item_data["id_clase"]
                
                # Check if exists
                existing = await self.get_by_id_clase(id_clase)
                
                if existing:
                    if on_conflict == "ignore":
                        continue
                    elif on_conflict == "error":
                        errors.append(f"Clase categoría {id_clase} ya existe")
                        continue
                    else:  # update
                        # Update existing
                        for key, value in item_data.items():
                            if hasattr(existing, key) and key != 'id_clase':
                                setattr(existing, key, value)
                        
                        await self.update(existing)
                        updated += 1
                else:
                    # Create new
                    item_data["nombre"] = self._normalize_nombre(item_data["nombre"])
                    if not item_data.get("slug"):
                        item_data["slug"] = self._generate_slug(item_data["nombre"])
                    
                    entity = ClaseCategoria(**item_data)
                    await self.create(entity)
                    created += 1
                    
            except Exception as e:
                errors.append(f"Error procesando item {item_data}: {str(e)}")
        
        return {
            "created": created,
            "updated": updated,
            "errors": errors,
            "total_processed": len(items)
        }