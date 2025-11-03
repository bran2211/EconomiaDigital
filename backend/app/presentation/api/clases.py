from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.core.dependencies import get_clase_categoria_repository, get_tipo_categoria_repository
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
from app.use_cases.clase_categoria_use_cases import ClaseCategoriaUseCase

router = APIRouter(prefix="/clases", tags=["Clases de Categoría"])


def get_clase_categoria_use_case(
    clase_categoria_repository: ClaseCategoriaRepository = Depends(get_clase_categoria_repository),
    tipo_categoria_repository: TipoCategoriaRepository = Depends(get_tipo_categoria_repository),
) -> ClaseCategoriaUseCase:
    return ClaseCategoriaUseCase(clase_categoria_repository, tipo_categoria_repository)


@router.post("/", response_model=ClaseCategoriaResponse, status_code=status.HTTP_201_CREATED)
async def create_clase_categoria(
    clase_data: ClaseCategoriaCreate,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaResponse:
    """
    Create a new clase categoria
    
    - **id_clase**: ID único de la clase (definido por negocio, positivo)
    - **tipo_id**: ID del tipo padre (debe existir y estar activo)
    - **nombre**: Nombre de la clase (mín. 3 chars, único por tipo)
    - **slug**: Slug URL-friendly (único por tipo, auto-generado si se omite)
    - **descripcion**: Descripción opcional
    - **orden**: Orden de visualización (default: 0)
    - **is_active**: Estado activo/inactivo (default: true)
    """
    return await clase_use_case.create_clase_categoria(clase_data)


@router.get("/", response_model=ClaseCategoriaPaginatedResponse)
async def get_clases_categoria(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(10, ge=1, le=100, description="Clases por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en nombre, slug e id_clase"),
    tipo_id: Optional[int] = Query(None, gt=0, description="Filtrar por tipo de categoría"),
    is_active: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    include_deleted: bool = Query(False, description="Incluir clases eliminadas"),
    sort_by: str = Query("orden", pattern="^(id_clase|tipo_id|nombre|slug|orden|created_at|updated_at)$"),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaPaginatedResponse:
    """
    Get paginated clases categoria with advanced filters
    
    **Filtros disponibles:**
    - **search**: Busca en nombre, slug, descripción e id_clase
    - **tipo_id**: Filtrar por tipo de categoría específico
    - **is_active**: true=activas, false=inactivas, null=todas
    - **include_deleted**: incluir clases eliminadas (soft delete)
    
    **Ordenamiento:**
    - **sort_by**: campo de ordenamiento
    - **order**: asc o desc
    """
    params = ClaseCategoriaListParams(
        page=page,
        limit=limit,
        search=search,
        tipo_id=tipo_id,
        is_active=is_active,
        include_deleted=include_deleted,
        sort_by=sort_by,
        order=order
    )
    return await clase_use_case.get_clases_categoria_paginated(params)


@router.get("/{id_clase}", response_model=ClaseCategoriaResponse)
async def get_clase_categoria(
    id_clase: int,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaResponse:
    """
    Get clase categoria by id_clase
    """
    clase = await clase_use_case.get_clase_categoria_by_id(id_clase)
    if not clase:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clase de categoría no encontrada"
        )
    return clase


@router.put("/{id_clase}", response_model=ClaseCategoriaResponse)
async def update_clase_categoria(
    id_clase: int,
    clase_data: ClaseCategoriaUpdate,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaResponse:
    """
    Update clase categoria
    
    - Solo se actualizan los campos proporcionados
    - **nombre** y **slug** deben ser únicos por tipo si se modifican
    - Al cambiar **tipo_id**, el nuevo tipo debe existir y estar activo
    - Se valida integridad referencial
    """
    return await clase_use_case.update_clase_categoria(id_clase, clase_data)


@router.delete("/{id_clase}", response_model=ClaseCategoriaStatusResponse)
async def soft_delete_clase_categoria(
    id_clase: int,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaStatusResponse:
    """
    Soft delete clase categoria
    
    **Reglas de negocio:**
    - Eliminación suave: se marca deleted_at
    - Se puede restaurar posteriormente
    - TODO: Validar relaciones con productos en el futuro
    """
    return await clase_use_case.soft_delete_clase_categoria(id_clase)


@router.patch("/{id_clase}/restore", response_model=ClaseCategoriaStatusResponse)
async def restore_clase_categoria(
    id_clase: int,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaStatusResponse:
    """
    Restore soft deleted clase categoria
    
    **Validaciones:**
    - El tipo padre debe existir y estar disponible
    """
    return await clase_use_case.restore_clase_categoria(id_clase)


@router.patch("/{id_clase}/activate", response_model=ClaseCategoriaStatusResponse)
async def activate_clase_categoria(
    id_clase: int,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaStatusResponse:
    """
    Activate clase categoria (set is_active = true)
    
    **Validaciones:**
    - El tipo padre debe estar activo
    """
    return await clase_use_case.activate_clase_categoria(id_clase)


@router.patch("/{id_clase}/deactivate", response_model=ClaseCategoriaStatusResponse)
async def deactivate_clase_categoria(
    id_clase: int,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseCategoriaStatusResponse:
    """
    Deactivate clase categoria (set is_active = false)
    """
    return await clase_use_case.deactivate_clase_categoria(id_clase)


@router.post("/bulk-upsert", response_model=ClaseBulkUpsertResponse)
async def bulk_upsert_clases_categoria(
    request: ClaseBulkUpsertRequest,
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
) -> ClaseBulkUpsertResponse:
    """
    Bulk insert or update clases categoria
    
    **Ejemplo de uso:**
    ```json
    {
      "items": [
        {
          "id_clase": 100001,
          "tipo_id": 100,
          "nombre": "REFRIGERADORES",
          "orden": 1,
          "is_active": true
        },
        {
          "id_clase": 100002,
          "tipo_id": 100,
          "nombre": "CONGELADORES",
          "descripcion": "Congeladores verticales y horizontales",
          "orden": 2,
          "is_active": true
        }
      ],
      "on_conflict": "update"
    }
    ```
    
    **Comportamiento en conflictos:**
    - **ignore**: Ignora items existentes
    - **update**: Actualiza items existentes
    - **error**: Falla si encuentra duplicados
    
    **Validaciones por item:**
    - tipo_id debe existir (se valida durante procesamiento)
    - Unicidades por tipo se respetan
    """
    return await clase_use_case.bulk_upsert_clases_categoria(request)