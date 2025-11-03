from datetime import datetime
from typing import Optional, Dict, Any, List, Literal

from fastapi import HTTPException, status

from app.domain.entities.tipo_categoria import TipoCategoria
from app.domain.repositories.tipo_categoria_repository import TipoCategoriaRepository
from app.schemas.tipo_categoria import (
    TipoCategoriaCreate, 
    TipoCategoriaResponse, 
    TipoCategoriaUpdate,
    TipoCategoriaPaginatedResponse,
    TipoCategoriaStatusResponse,
    TipoCategoriaListParams,
    BulkUpsertRequest,
    BulkUpsertResponse
)


class TipoCategoriaUseCase:
    def __init__(self, tipo_categoria_repository: TipoCategoriaRepository):
        self.tipo_categoria_repository = tipo_categoria_repository

    async def create_tipo_categoria(self, tipo_data: TipoCategoriaCreate) -> TipoCategoriaResponse:
        """Create a new tipo categoria"""
        # Check if id_tipo already exists
        if await self.tipo_categoria_repository.id_tipo_exists(tipo_data.id_tipo):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El id_tipo {tipo_data.id_tipo} ya existe"
            )

        # Check if slug already exists
        if await self.tipo_categoria_repository.slug_exists(tipo_data.slug):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El slug '{tipo_data.slug}' ya está en uso"
            )

        # Check if nombre already exists
        if await self.tipo_categoria_repository.nombre_exists(tipo_data.nombre):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El nombre '{tipo_data.nombre}' ya está en uso"
            )

        # Create tipo categoria entity
        tipo_categoria = TipoCategoria(
            id_tipo=tipo_data.id_tipo,
            nombre=tipo_data.nombre,
            slug=tipo_data.slug,
            descripcion=tipo_data.descripcion,
            orden=tipo_data.orden,
            is_active=tipo_data.is_active,
            meta_title=tipo_data.meta_title,
            meta_description=tipo_data.meta_description,
            created_at=datetime.utcnow(),
        )

        # Save to database
        created_tipo = await self.tipo_categoria_repository.create(tipo_categoria)

        return TipoCategoriaResponse(
            id_tipo=created_tipo.id_tipo,
            nombre=created_tipo.nombre,
            slug=created_tipo.slug,
            descripcion=created_tipo.descripcion,
            orden=created_tipo.orden,
            is_active=created_tipo.is_active,
            meta_title=created_tipo.meta_title,
            meta_description=created_tipo.meta_description,
            created_at=created_tipo.created_at,
            updated_at=created_tipo.updated_at,
            deleted_at=created_tipo.deleted_at,
        )

    async def get_tipo_categoria_by_id(self, id_tipo: int) -> Optional[TipoCategoriaResponse]:
        """Get tipo categoria by id_tipo"""
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(id_tipo)
        if not tipo_categoria:
            return None

        return TipoCategoriaResponse(
            id_tipo=tipo_categoria.id_tipo,
            nombre=tipo_categoria.nombre,
            slug=tipo_categoria.slug,
            descripcion=tipo_categoria.descripcion,
            orden=tipo_categoria.orden,
            is_active=tipo_categoria.is_active,
            meta_title=tipo_categoria.meta_title,
            meta_description=tipo_categoria.meta_description,
            created_at=tipo_categoria.created_at,
            updated_at=tipo_categoria.updated_at,
            deleted_at=tipo_categoria.deleted_at,
        )

    async def update_tipo_categoria(self, id_tipo: int, tipo_data: TipoCategoriaUpdate) -> TipoCategoriaResponse:
        """Update tipo categoria"""
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(id_tipo)
        if not tipo_categoria or tipo_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tipo de categoría no encontrado"
            )

        # Check if slug already exists (excluding current tipo)
        if tipo_data.slug and tipo_data.slug != tipo_categoria.slug:
            if await self.tipo_categoria_repository.slug_exists(tipo_data.slug, exclude_id_tipo=id_tipo):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"El slug '{tipo_data.slug}' ya está en uso"
                )

        # Check if nombre already exists (excluding current tipo)
        if tipo_data.nombre and tipo_data.nombre != tipo_categoria.nombre:
            if await self.tipo_categoria_repository.nombre_exists(tipo_data.nombre, exclude_id_tipo=id_tipo):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"El nombre '{tipo_data.nombre}' ya está en uso"
                )

        # Update fields
        if tipo_data.nombre is not None:
            tipo_categoria.nombre = tipo_data.nombre
        if tipo_data.slug is not None:
            tipo_categoria.slug = tipo_data.slug
        if tipo_data.descripcion is not None:
            tipo_categoria.descripcion = tipo_data.descripcion
        if tipo_data.orden is not None:
            tipo_categoria.orden = tipo_data.orden
        if tipo_data.is_active is not None:
            tipo_categoria.is_active = tipo_data.is_active
        if tipo_data.meta_title is not None:
            tipo_categoria.meta_title = tipo_data.meta_title
        if tipo_data.meta_description is not None:
            tipo_categoria.meta_description = tipo_data.meta_description

        tipo_categoria.updated_at = datetime.utcnow()

        updated_tipo = await self.tipo_categoria_repository.update(tipo_categoria)
        
        return TipoCategoriaResponse(
            id_tipo=updated_tipo.id_tipo,
            nombre=updated_tipo.nombre,
            slug=updated_tipo.slug,
            descripcion=updated_tipo.descripcion,
            orden=updated_tipo.orden,
            is_active=updated_tipo.is_active,
            meta_title=updated_tipo.meta_title,
            meta_description=updated_tipo.meta_description,
            created_at=updated_tipo.created_at,
            updated_at=updated_tipo.updated_at,
            deleted_at=updated_tipo.deleted_at,
        )

    async def get_tipos_categoria_paginated(self, params: TipoCategoriaListParams) -> TipoCategoriaPaginatedResponse:
        """Get paginated tipos categoria with filters"""
        result = await self.tipo_categoria_repository.get_paginated(
            page=params.page,
            limit=params.limit,
            search=params.search,
            is_active=params.is_active,
            fecha_desde=params.fecha_desde,
            fecha_hasta=params.fecha_hasta,
            con_clases=params.con_clases,
            include_deleted=params.include_deleted,
            sort_by=params.sort_by,
            order=params.order
        )
        
        tipos = [
            TipoCategoriaResponse(
                id_tipo=tipo.id_tipo,
                nombre=tipo.nombre,
                slug=tipo.slug,
                descripcion=tipo.descripcion,
                orden=tipo.orden,
                is_active=tipo.is_active,
                meta_title=tipo.meta_title,
                meta_description=tipo.meta_description,
                created_at=tipo.created_at,
                updated_at=tipo.updated_at,
                deleted_at=tipo.deleted_at,
            ) for tipo in result["tipos"]
        ]
        
        return TipoCategoriaPaginatedResponse(
            tipos=tipos,
            pagination=result["pagination"]
        )

    async def soft_delete_tipo_categoria(self, id_tipo: int, cascade: bool = False) -> TipoCategoriaStatusResponse:
        """Soft delete tipo categoria"""
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(id_tipo)
        if not tipo_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tipo de categoría no encontrado"
            )
        
        if tipo_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El tipo de categoría ya está eliminado"
            )

        # Check if has active classes
        if not cascade:
            has_active_clases = await self.tipo_categoria_repository.has_active_clases(id_tipo)
            if has_active_clases:
                clases_count = await self.tipo_categoria_repository.count_clases(id_tipo)
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"No se puede eliminar el tipo porque tiene {clases_count} clase(s) activa(s). Use cascade=true para eliminar en cascada."
                )

        success = await self.tipo_categoria_repository.soft_delete(id_tipo)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo eliminar el tipo de categoría"
            )

        return TipoCategoriaStatusResponse(
            success=True,
            message="Tipo de categoría eliminado exitosamente"
        )

    async def restore_tipo_categoria(self, id_tipo: int) -> TipoCategoriaStatusResponse:
        """Restore soft deleted tipo categoria"""
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(id_tipo, include_deleted=True)
        if not tipo_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tipo de categoría no encontrado"
            )
        
        if not tipo_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El tipo de categoría no está eliminado"
            )

        success = await self.tipo_categoria_repository.restore(id_tipo)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo restaurar el tipo de categoría"
            )

        return TipoCategoriaStatusResponse(
            success=True,
            message="Tipo de categoría restaurado exitosamente"
        )

    async def activate_tipo_categoria(self, id_tipo: int) -> TipoCategoriaStatusResponse:
        """Activate tipo categoria"""
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(id_tipo)
        if not tipo_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tipo de categoría no encontrado"
            )
        
        if tipo_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede activar un tipo eliminado. Primero restaurarlo."
            )

        if tipo_categoria.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El tipo de categoría ya está activo"
            )

        success = await self.tipo_categoria_repository.activate(id_tipo)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo activar el tipo de categoría"
            )

        return TipoCategoriaStatusResponse(
            success=True,
            message="Tipo de categoría activado exitosamente"
        )

    async def deactivate_tipo_categoria(self, id_tipo: int) -> TipoCategoriaStatusResponse:
        """Deactivate tipo categoria"""
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(id_tipo)
        if not tipo_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tipo de categoría no encontrado"
            )
        
        if tipo_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede desactivar un tipo eliminado"
            )

        if not tipo_categoria.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El tipo de categoría ya está inactivo"
            )

        success = await self.tipo_categoria_repository.deactivate(id_tipo)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo desactivar el tipo de categoría"
            )

        return TipoCategoriaStatusResponse(
            success=True,
            message="Tipo de categoría desactivado exitosamente"
        )

    async def bulk_upsert_tipos_categoria(self, request: BulkUpsertRequest) -> BulkUpsertResponse:
        """Bulk insert or update tipos categoria"""
        try:
            result = await self.tipo_categoria_repository.bulk_upsert(
                items=request.items,
                on_conflict=request.on_conflict
            )
            
            return BulkUpsertResponse(
                created=result["created"],
                updated=result["updated"],
                errors=result["errors"],
                total_processed=result["total_processed"],
                success=len(result["errors"]) == 0
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error en operación bulk: {str(e)}"
            )