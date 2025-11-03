from datetime import datetime
from typing import Optional, Dict, Any, List, Literal

from fastapi import HTTPException, status

from app.domain.entities.clase_categoria import ClaseCategoria
from app.domain.repositories.clase_categoria_repository import ClaseCategoriaRepository
from app.domain.repositories.tipo_categoria_repository import TipoCategoriaRepository
from app.schemas.clase_categoria import (
    ClaseCategoriaCreate, 
    ClaseCategoriaResponse, 
    ClaseCategoriaUpdate,
    ClaseCategoriaPaginatedResponse,
    ClaseCategoriaStatusResponse,
    ClaseCategoriaListParams,
    ClaseBulkUpsertRequest,
    ClaseBulkUpsertResponse
)


class ClaseCategoriaUseCase:
    def __init__(
        self, 
        clase_categoria_repository: ClaseCategoriaRepository,
        tipo_categoria_repository: TipoCategoriaRepository
    ):
        self.clase_categoria_repository = clase_categoria_repository
        self.tipo_categoria_repository = tipo_categoria_repository

    async def create_clase_categoria(self, clase_data: ClaseCategoriaCreate) -> ClaseCategoriaResponse:
        """Create a new clase categoria"""
        # Check if tipo_id exists and is active
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(clase_data.tipo_id)
        if not tipo_categoria or tipo_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"El tipo de categoría {clase_data.tipo_id} no existe"
            )
        
        if not tipo_categoria.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El tipo de categoría {clase_data.tipo_id} no está activo"
            )

        # Check if id_clase already exists
        if await self.clase_categoria_repository.id_clase_exists(clase_data.id_clase):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El id_clase {clase_data.id_clase} ya existe"
            )

        # Check if slug already exists within tipo
        if await self.clase_categoria_repository.slug_exists_in_tipo(clase_data.slug, clase_data.tipo_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El slug '{clase_data.slug}' ya está en uso en este tipo de categoría"
            )

        # Check if nombre already exists within tipo
        if await self.clase_categoria_repository.nombre_exists_in_tipo(clase_data.nombre, clase_data.tipo_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El nombre '{clase_data.nombre}' ya está en uso en este tipo de categoría"
            )

        # Create clase categoria entity
        clase_categoria = ClaseCategoria(
            id_clase=clase_data.id_clase,
            tipo_id=clase_data.tipo_id,
            nombre=clase_data.nombre,
            slug=clase_data.slug,
            descripcion=clase_data.descripcion,
            orden=clase_data.orden,
            is_active=clase_data.is_active,
            meta_title=clase_data.meta_title,
            meta_description=clase_data.meta_description,
            created_at=datetime.utcnow(),
        )

        # Save to database
        created_clase = await self.clase_categoria_repository.create(clase_categoria)

        return ClaseCategoriaResponse(
            id_clase=created_clase.id_clase,
            tipo_id=created_clase.tipo_id,
            nombre=created_clase.nombre,
            slug=created_clase.slug,
            descripcion=created_clase.descripcion,
            orden=created_clase.orden,
            is_active=created_clase.is_active,
            meta_title=created_clase.meta_title,
            meta_description=created_clase.meta_description,
            created_at=created_clase.created_at,
            updated_at=created_clase.updated_at,
            deleted_at=created_clase.deleted_at,
        )

    async def get_clase_categoria_by_id(self, id_clase: int) -> Optional[ClaseCategoriaResponse]:
        """Get clase categoria by id_clase"""
        clase_categoria = await self.clase_categoria_repository.get_by_id_clase(id_clase)
        if not clase_categoria:
            return None

        return ClaseCategoriaResponse(
            id_clase=clase_categoria.id_clase,
            tipo_id=clase_categoria.tipo_id,
            nombre=clase_categoria.nombre,
            slug=clase_categoria.slug,
            descripcion=clase_categoria.descripcion,
            orden=clase_categoria.orden,
            is_active=clase_categoria.is_active,
            meta_title=clase_categoria.meta_title,
            meta_description=clase_categoria.meta_description,
            created_at=clase_categoria.created_at,
            updated_at=clase_categoria.updated_at,
            deleted_at=clase_categoria.deleted_at,
        )

    async def update_clase_categoria(self, id_clase: int, clase_data: ClaseCategoriaUpdate) -> ClaseCategoriaResponse:
        """Update clase categoria"""
        clase_categoria = await self.clase_categoria_repository.get_by_id_clase(id_clase)
        if not clase_categoria or clase_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clase de categoría no encontrada"
            )

        # Check if changing tipo_id
        if clase_data.tipo_id and clase_data.tipo_id != clase_categoria.tipo_id:
            tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(clase_data.tipo_id)
            if not tipo_categoria or tipo_categoria.is_deleted:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El tipo de categoría {clase_data.tipo_id} no existe"
                )
            
            if not tipo_categoria.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El tipo de categoría {clase_data.tipo_id} no está activo"
                )

        # Determine which tipo_id to use for validation
        validation_tipo_id = clase_data.tipo_id if clase_data.tipo_id else clase_categoria.tipo_id

        # Check if slug already exists within tipo (excluding current clase)
        if clase_data.slug and clase_data.slug != clase_categoria.slug:
            if await self.clase_categoria_repository.slug_exists_in_tipo(clase_data.slug, validation_tipo_id, exclude_id_clase=id_clase):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"El slug '{clase_data.slug}' ya está en uso en este tipo de categoría"
                )

        # Check if nombre already exists within tipo (excluding current clase)
        if clase_data.nombre and clase_data.nombre != clase_categoria.nombre:
            if await self.clase_categoria_repository.nombre_exists_in_tipo(clase_data.nombre, validation_tipo_id, exclude_id_clase=id_clase):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"El nombre '{clase_data.nombre}' ya está en uso en este tipo de categoría"
                )

        # Update fields
        if clase_data.tipo_id is not None:
            clase_categoria.tipo_id = clase_data.tipo_id
        if clase_data.nombre is not None:
            clase_categoria.nombre = clase_data.nombre
        if clase_data.slug is not None:
            clase_categoria.slug = clase_data.slug
        if clase_data.descripcion is not None:
            clase_categoria.descripcion = clase_data.descripcion
        if clase_data.orden is not None:
            clase_categoria.orden = clase_data.orden
        if clase_data.is_active is not None:
            clase_categoria.is_active = clase_data.is_active
        if clase_data.meta_title is not None:
            clase_categoria.meta_title = clase_data.meta_title
        if clase_data.meta_description is not None:
            clase_categoria.meta_description = clase_data.meta_description

        clase_categoria.updated_at = datetime.utcnow()

        updated_clase = await self.clase_categoria_repository.update(clase_categoria)
        
        return ClaseCategoriaResponse(
            id_clase=updated_clase.id_clase,
            tipo_id=updated_clase.tipo_id,
            nombre=updated_clase.nombre,
            slug=updated_clase.slug,
            descripcion=updated_clase.descripcion,
            orden=updated_clase.orden,
            is_active=updated_clase.is_active,
            meta_title=updated_clase.meta_title,
            meta_description=updated_clase.meta_description,
            created_at=updated_clase.created_at,
            updated_at=updated_clase.updated_at,
            deleted_at=updated_clase.deleted_at,
        )

    async def get_clases_categoria_paginated(self, params: ClaseCategoriaListParams) -> ClaseCategoriaPaginatedResponse:
        """Get paginated clases categoria with filters"""
        result = await self.clase_categoria_repository.get_paginated(
            page=params.page,
            limit=params.limit,
            search=params.search,
            tipo_id=params.tipo_id,
            is_active=params.is_active,
            fecha_desde=params.fecha_desde,
            fecha_hasta=params.fecha_hasta,
            include_deleted=params.include_deleted,
            sort_by=params.sort_by,
            order=params.order
        )
        
        clases = [
            ClaseCategoriaResponse(
                id_clase=clase.id_clase,
                tipo_id=clase.tipo_id,
                nombre=clase.nombre,
                slug=clase.slug,
                descripcion=clase.descripcion,
                orden=clase.orden,
                is_active=clase.is_active,
                meta_title=clase.meta_title,
                meta_description=clase.meta_description,
                created_at=clase.created_at,
                updated_at=clase.updated_at,
                deleted_at=clase.deleted_at,
            ) for clase in result["clases"]
        ]
        
        return ClaseCategoriaPaginatedResponse(
            clases=clases,
            pagination=result["pagination"]
        )

    async def soft_delete_clase_categoria(self, id_clase: int) -> ClaseCategoriaStatusResponse:
        """Soft delete clase categoria"""
        clase_categoria = await self.clase_categoria_repository.get_by_id_clase(id_clase)
        if not clase_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clase de categoría no encontrada"
            )
        
        if clase_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La clase de categoría ya está eliminada"
            )

        success = await self.clase_categoria_repository.soft_delete(id_clase)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo eliminar la clase de categoría"
            )

        return ClaseCategoriaStatusResponse(
            success=True,
            message="Clase de categoría eliminada exitosamente"
        )

    async def restore_clase_categoria(self, id_clase: int) -> ClaseCategoriaStatusResponse:
        """Restore soft deleted clase categoria"""
        clase_categoria = await self.clase_categoria_repository.get_by_id_clase(id_clase, include_deleted=True)
        if not clase_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clase de categoría no encontrada"
            )
        
        if not clase_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La clase de categoría no está eliminada"
            )

        # Check if parent tipo is available
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(clase_categoria.tipo_id)
        if not tipo_categoria or tipo_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede restaurar la clase porque el tipo de categoría padre no está disponible"
            )

        success = await self.clase_categoria_repository.restore(id_clase)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo restaurar la clase de categoría"
            )

        return ClaseCategoriaStatusResponse(
            success=True,
            message="Clase de categoría restaurada exitosamente"
        )

    async def activate_clase_categoria(self, id_clase: int) -> ClaseCategoriaStatusResponse:
        """Activate clase categoria"""
        clase_categoria = await self.clase_categoria_repository.get_by_id_clase(id_clase)
        if not clase_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clase de categoría no encontrada"
            )
        
        if clase_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede activar una clase eliminada. Primero restaurarla."
            )

        # Check if parent tipo is active
        tipo_categoria = await self.tipo_categoria_repository.get_by_id_tipo(clase_categoria.tipo_id)
        if not tipo_categoria or not tipo_categoria.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede activar la clase porque el tipo de categoría padre no está activo"
            )

        if clase_categoria.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La clase de categoría ya está activa"
            )

        success = await self.clase_categoria_repository.activate(id_clase)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo activar la clase de categoría"
            )

        return ClaseCategoriaStatusResponse(
            success=True,
            message="Clase de categoría activada exitosamente"
        )

    async def deactivate_clase_categoria(self, id_clase: int) -> ClaseCategoriaStatusResponse:
        """Deactivate clase categoria"""
        clase_categoria = await self.clase_categoria_repository.get_by_id_clase(id_clase)
        if not clase_categoria:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clase de categoría no encontrada"
            )
        
        if clase_categoria.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede desactivar una clase eliminada"
            )

        if not clase_categoria.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La clase de categoría ya está inactiva"
            )

        success = await self.clase_categoria_repository.deactivate(id_clase)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo desactivar la clase de categoría"
            )

        return ClaseCategoriaStatusResponse(
            success=True,
            message="Clase de categoría desactivada exitosamente"
        )

    async def bulk_upsert_clases_categoria(self, request: ClaseBulkUpsertRequest) -> ClaseBulkUpsertResponse:
        """Bulk insert or update clases categoria"""
        try:
            result = await self.clase_categoria_repository.bulk_upsert(
                items=request.items,
                on_conflict=request.on_conflict
            )
            
            return ClaseBulkUpsertResponse(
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