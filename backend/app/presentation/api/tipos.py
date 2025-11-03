from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.core.dependencies import get_tipo_categoria_repository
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
from app.use_cases.tipo_categoria_use_cases import TipoCategoriaUseCase

router = APIRouter(prefix="/tipos", tags=["Tipos de Categoría"])


def get_tipo_categoria_use_case(
    tipo_categoria_repository: TipoCategoriaRepository = Depends(get_tipo_categoria_repository),
) -> TipoCategoriaUseCase:
    return TipoCategoriaUseCase(tipo_categoria_repository)


@router.post("/", response_model=TipoCategoriaResponse, status_code=status.HTTP_201_CREATED)
async def create_tipo_categoria(
    tipo_data: TipoCategoriaCreate,
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaResponse:
    """
    Create a new tipo categoria
    
    - **id_tipo**: ID único del tipo (definido por negocio, positivo)
    - **nombre**: Nombre del tipo (mín. 3 chars, único, se normaliza a mayúsculas)
    - **slug**: Slug URL-friendly (único, auto-generado si se omite)
    - **descripcion**: Descripción opcional
    - **orden**: Orden de visualización (default: 0)
    - **is_active**: Estado activo/inactivo (default: true)
    """
    return await tipo_use_case.create_tipo_categoria(tipo_data)


@router.get("/", response_model=TipoCategoriaPaginatedResponse)
async def get_tipos_categoria(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(10, ge=1, le=100, description="Tipos por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en nombre y slug"),
    is_active: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    con_clases: Optional[bool] = Query(None, description="Filtrar tipos con/sin clases"),
    include_deleted: bool = Query(False, description="Incluir tipos eliminados"),
    sort_by: str = Query("orden", pattern="^(id_tipo|nombre|slug|orden|created_at|updated_at)$"),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaPaginatedResponse:
    """
    Get paginated tipos categoria with advanced filters
    
    **Filtros disponibles:**
    - **search**: Busca en nombre, slug y descripción
    - **is_active**: true=activos, false=inactivos, null=todos
    - **con_clases**: true=con clases, false=sin clases, null=todos
    - **include_deleted**: incluir tipos eliminados (soft delete)
    
    **Ordenamiento:**
    - **sort_by**: campo de ordenamiento
    - **order**: asc o desc
    """
    params = TipoCategoriaListParams(
        page=page,
        limit=limit,
        search=search,
        is_active=is_active,
        con_clases=con_clases,
        include_deleted=include_deleted,
        sort_by=sort_by,
        order=order
    )
    return await tipo_use_case.get_tipos_categoria_paginated(params)


@router.get("/{id_tipo}", response_model=TipoCategoriaResponse)
async def get_tipo_categoria(
    id_tipo: int,
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaResponse:
    """
    Get tipo categoria by id_tipo
    """
    tipo = await tipo_use_case.get_tipo_categoria_by_id(id_tipo)
    if not tipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tipo de categoría no encontrado"
        )
    return tipo


@router.put("/{id_tipo}", response_model=TipoCategoriaResponse)
async def update_tipo_categoria(
    id_tipo: int,
    tipo_data: TipoCategoriaUpdate,
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaResponse:
    """
    Update tipo categoria
    
    - Solo se actualizan los campos proporcionados
    - **nombre** y **slug** deben ser únicos si se modifican
    - Se valida integridad referencial
    """
    return await tipo_use_case.update_tipo_categoria(id_tipo, tipo_data)


@router.delete("/{id_tipo}", response_model=TipoCategoriaStatusResponse)
async def soft_delete_tipo_categoria(
    id_tipo: int,
    cascade: bool = Query(False, description="Eliminar en cascada si tiene clases activas"),
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaStatusResponse:
    """
    Soft delete tipo categoria
    
    **Reglas de negocio:**
    - No se puede eliminar si tiene clases activas (salvo cascade=true)
    - Eliminación suave: se marca deleted_at
    - Se puede restaurar posteriormente
    """
    return await tipo_use_case.soft_delete_tipo_categoria(id_tipo, cascade)


@router.patch("/{id_tipo}/restore", response_model=TipoCategoriaStatusResponse)
async def restore_tipo_categoria(
    id_tipo: int,
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaStatusResponse:
    """
    Restore soft deleted tipo categoria
    """
    return await tipo_use_case.restore_tipo_categoria(id_tipo)


@router.patch("/{id_tipo}/activate", response_model=TipoCategoriaStatusResponse)
async def activate_tipo_categoria(
    id_tipo: int,
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaStatusResponse:
    """
    Activate tipo categoria (set is_active = true)
    """
    return await tipo_use_case.activate_tipo_categoria(id_tipo)


@router.patch("/{id_tipo}/deactivate", response_model=TipoCategoriaStatusResponse)
async def deactivate_tipo_categoria(
    id_tipo: int,
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> TipoCategoriaStatusResponse:
    """
    Deactivate tipo categoria (set is_active = false)
    """
    return await tipo_use_case.deactivate_tipo_categoria(id_tipo)


@router.post("/bulk-upsert", response_model=BulkUpsertResponse)
async def bulk_upsert_tipos_categoria(
    request: BulkUpsertRequest,
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
) -> BulkUpsertResponse:
    """
    Bulk insert or update tipos categoria
    
    **Ejemplo de uso:**
    ```json
    {
      "items": [
        {
          "id_tipo": 100,
          "nombre": "ELECTRODOMÉSTICOS",
          "orden": 1,
          "is_active": true
        },
        {
          "id_tipo": 200,
          "nombre": "MUEBLES",
          "descripcion": "Muebles para el hogar",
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
    """
    return await tipo_use_case.bulk_upsert_tipos_categoria(request)