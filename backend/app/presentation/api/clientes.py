from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.core.dependencies import get_cliente_use_case
from app.schemas.cliente import (
    ClienteCreate,
    ClienteUpdate,
    ClienteResponse,
    ClientePaginatedResponse,
    ClienteOperationResult,
    ClienteListParams,
    ClienteCreditoUpdate,
    ClienteEstadisticas,
    GeneroEnum
)
from app.use_cases.cliente_use_cases import ClienteUseCase

router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.post("/", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED)
async def create_cliente(
    cliente_data: ClienteCreate,
    created_by: Optional[int] = Query(None, description="ID del usuario que crea el cliente"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteResponse:
    """
    Crear un nuevo cliente
    
    Validaciones automáticas:
    - Email, teléfono, NIT, DPI únicos
    - Formatos guatemaltecos válidos
    - Sucursal activa si se especifica
    """
    return await cliente_use_case.create_cliente(cliente_data, created_by)


@router.get("/", response_model=ClientePaginatedResponse)
async def get_clientes(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Clientes por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en nombre, email, teléfono, código, NIT, DPI"),
    is_status: Optional[bool] = Query(None, description="Filtrar por estado activo/inactivo"),
    tiene_credito: Optional[bool] = Query(None, description="Filtrar por clientes con/sin crédito"),
    lista_negra: Optional[bool] = Query(None, description="Filtrar por lista negra"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    score_min: Optional[int] = Query(None, ge=0, le=100, description="Score de riesgo mínimo"),
    score_max: Optional[int] = Query(None, ge=0, le=100, description="Score de riesgo máximo"),
    plazo_max_meses: Optional[int] = Query(None, ge=3, le=18, description="Plazo máximo específico"),
    created_from: Optional[date] = Query(None, description="Fecha de creación desde"),
    created_to: Optional[date] = Query(None, description="Fecha de creación hasta"),
    sort_by: str = Query("nombre_completo", description="Campo de ordenamiento", 
                        pattern="^(nombre_completo|email|telefono|codigo|created_at|score_riesgo|limite_credito)$"),
    order: str = Query("asc", description="Dirección del ordenamiento", pattern="^(asc|desc)$"),
    include_deleted: bool = Query(False, description="Incluir registros eliminados"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClientePaginatedResponse:
    """
    Obtener clientes paginados con filtros opcionales
    
    Permite búsqueda y filtrado por múltiples criterios:
    - Búsqueda de texto en campos principales
    - Estado (activo/inactivo, eliminado)
    - Configuración de crédito
    - Sucursal, fechas, scores de riesgo
    """
    params = ClienteListParams(
        page=page,
        limit=limit,
        search=search,
        is_status=is_status,
        tiene_credito=tiene_credito,
        lista_negra=lista_negra,
        sucursal_id=sucursal_id,
        score_min=score_min,
        score_max=score_max,
        plazo_max_meses=plazo_max_meses,
        created_from=created_from,
        created_to=created_to,
        sort_by=sort_by,
        order=order,
        include_deleted=include_deleted
    )
    return await cliente_use_case.get_clientes_paginated(params)


@router.get("/con-credito", response_model=ClientePaginatedResponse)
async def get_clientes_con_credito(
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Clientes por página"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClientePaginatedResponse:
    """
    Obtener clientes que tienen crédito activo
    """
    return await cliente_use_case.get_clientes_con_credito(sucursal_id, page, limit)


@router.get("/lista-negra", response_model=ClientePaginatedResponse)
async def get_clientes_lista_negra(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Clientes por página"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClientePaginatedResponse:
    """
    Obtener clientes en lista negra
    """
    return await cliente_use_case.get_clientes_lista_negra(page, limit)


@router.get("/sin-actividad", response_model=ClientePaginatedResponse)
async def get_clientes_sin_actividad(
    dias: int = Query(90, ge=1, le=365, description="Días sin actividad"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Clientes por página"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClientePaginatedResponse:
    """
    Obtener clientes sin actividad en los últimos N días
    """
    return await cliente_use_case.get_clientes_sin_actividad(dias, page, limit)


@router.get("/estadisticas/credito", response_model=ClienteEstadisticas)
async def get_estadisticas_credito(
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteEstadisticas:
    """
    Obtener estadísticas generales de crédito
    """
    return await cliente_use_case.get_estadisticas_credito()


@router.get("/codigo/{codigo}", response_model=ClienteResponse)
async def get_cliente_by_codigo(
    codigo: str,
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteResponse:
    """
    Obtener cliente por código único
    """
    cliente = await cliente_use_case.get_cliente_by_codigo(codigo)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cliente no encontrado"
        )
    return cliente


@router.get("/{cliente_id}", response_model=ClienteResponse)
async def get_cliente(
    cliente_id: int,
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteResponse:
    """
    Obtener cliente por ID
    """
    cliente = await cliente_use_case.get_cliente_by_id(cliente_id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cliente no encontrado"
        )
    return cliente


@router.put("/{cliente_id}", response_model=ClienteResponse)
async def update_cliente(
    cliente_id: int,
    cliente_data: ClienteUpdate,
    updated_by: Optional[int] = Query(None, description="ID del usuario que actualiza"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteResponse:
    """
    Actualizar información del cliente
    
    Validaciones:
    - Campos únicos no duplicados
    - Formatos válidos
    - Reglas de negocio de crédito
    """
    return await cliente_use_case.update_cliente(cliente_id, cliente_data, updated_by)


@router.delete("/{cliente_id}", response_model=ClienteOperationResult)
async def soft_delete_cliente(
    cliente_id: int,
    deleted_by: Optional[int] = Query(None, description="ID del usuario que elimina"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Eliminación suave del cliente
    
    El cliente se marca como eliminado pero no se borra físicamente.
    Si tiene crédito activo, se desactiva automáticamente.
    """
    return await cliente_use_case.soft_delete_cliente(cliente_id, deleted_by)


@router.patch("/{cliente_id}/restore", response_model=ClienteOperationResult)
async def restore_cliente(
    cliente_id: int,
    updated_by: Optional[int] = Query(None, description="ID del usuario que restaura"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Restaurar cliente eliminado
    
    Restaura un cliente que fue eliminado con soft delete.
    """
    return await cliente_use_case.restore_cliente(cliente_id, updated_by)


@router.patch("/{cliente_id}/activate", response_model=ClienteOperationResult)
async def activate_cliente(
    cliente_id: int,
    updated_by: Optional[int] = Query(None, description="ID del usuario que activa"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Activar cliente
    
    Activa un cliente que estaba inactivo.
    No restaura automáticamente el crédito si lo tenía.
    """
    return await cliente_use_case.activate_cliente(cliente_id, updated_by)


@router.patch("/{cliente_id}/deactivate", response_model=ClienteOperationResult)
async def deactivate_cliente(
    cliente_id: int,
    updated_by: Optional[int] = Query(None, description="ID del usuario que desactiva"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Desactivar cliente
    
    Desactiva el cliente e invalida su crédito si lo tiene.
    """
    return await cliente_use_case.deactivate_cliente(cliente_id, updated_by)


# ========================
# Operaciones de Crédito
# ========================

@router.patch("/{cliente_id}/credito", response_model=ClienteOperationResult)
async def actualizar_credito(
    cliente_id: int,
    credito_data: ClienteCreditoUpdate,
    updated_by: Optional[int] = Query(None, description="ID del usuario que actualiza"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Otorgar o actualizar configuración de crédito
    
    Validaciones automáticas:
    - Cliente activo y no en lista negra
    - Mayor de edad si tiene fecha de nacimiento
    - Límites de plazo (3-18 meses)
    """
    return await cliente_use_case.actualizar_credito(cliente_id, credito_data, updated_by)


@router.delete("/{cliente_id}/credito", response_model=ClienteOperationResult)
async def desactivar_credito(
    cliente_id: int,
    updated_by: Optional[int] = Query(None, description="ID del usuario que desactiva"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Desactivar crédito del cliente
    
    Revoca el crédito activo del cliente, estableciendo límite en 0.
    """
    return await cliente_use_case.desactivar_credito(cliente_id, updated_by)


@router.patch("/{cliente_id}/lista-negra", response_model=ClienteOperationResult)
async def agregar_a_lista_negra(
    cliente_id: int,
    updated_by: Optional[int] = Query(None, description="ID del usuario que agrega"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Agregar cliente a lista negra
    
    Agrega el cliente a la lista negra y revoca automáticamente
    su crédito si lo tiene.
    """
    return await cliente_use_case.agregar_a_lista_negra(cliente_id, updated_by)


@router.delete("/{cliente_id}/lista-negra", response_model=ClienteOperationResult)
async def quitar_de_lista_negra(
    cliente_id: int,
    updated_by: Optional[int] = Query(None, description="ID del usuario que quita"),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> ClienteOperationResult:
    """
    Quitar cliente de lista negra
    
    Remueve el cliente de la lista negra.
    No restaura automáticamente el crédito.
    """
    return await cliente_use_case.quitar_de_lista_negra(cliente_id, updated_by)