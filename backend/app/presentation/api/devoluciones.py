from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.core.permissions import require_permission
from app.infrastructure.repositories.devolucion_repository_impl import (
    DevolucionRepositoryImpl,
    DetalleDevolucionRepositoryImpl
)
from app.infrastructure.repositories.producto_repository_impl import ProductoRepositoryImpl
from app.infrastructure.repositories.movimiento_inventario_repository_impl import MovimientoInventarioRepositoryImpl
from app.infrastructure.repositories.transaccion_repository_impl import TransaccionRepositoryImpl
from app.use_cases.devolucion_use_cases import DevolucionUseCase
from app.schemas.devolucion import (
    DevolucionCreate,
    DevolucionUpdate,
    DevolucionResponse,
    DevolucionWithDetallesResponse,
    DevolucionPaginatedResponse,
    DevolucionValidar,
    DevolucionAutorizar,
    DevolucionAprobar,
    DevolucionRechazar,
    EvidenciaCreate,
    EvidenciaDelete,
    DevolucionFilter,
    EstadoDevolucionEnum,
    MotivoDevolucionEnum,
    MetodoReembolsoEnum
)
from app.schemas.user import UserResponse

router = APIRouter(
    prefix="/devoluciones",
    tags=["devoluciones"]
)


def get_devolucion_use_case(db: AsyncSession = Depends(get_database)) -> DevolucionUseCase:
    """Dependency para obtener el caso de uso de devoluciones con todos los repositorios necesarios"""
    devolucion_repo = DevolucionRepositoryImpl(db)
    detalle_repo = DetalleDevolucionRepositoryImpl(db)
    producto_repo = ProductoRepositoryImpl(db)
    movimiento_inventario_repo = MovimientoInventarioRepositoryImpl(db)
    transaccion_repo = TransaccionRepositoryImpl(db)

    return DevolucionUseCase(
        devolucion_repo,
        detalle_repo,
        producto_repo,
        movimiento_inventario_repo,
        transaccion_repo
    )


# ========================
# Endpoints de Consulta
# ========================

@router.get("/", response_model=DevolucionPaginatedResponse)
@require_permission("devoluciones.read")
async def get_devoluciones(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    estado: Optional[EstadoDevolucionEnum] = None,
    motivo: Optional[MotivoDevolucionEnum] = None,
    metodo_reembolso: Optional[MetodoReembolsoEnum] = None,
    cliente_id: Optional[int] = None,
    usuario_registra_id: Optional[int] = None,
    sucursal_id: Optional[int] = None,
    venta_id: Optional[int] = None,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Obtiene lista paginada de devoluciones con filtros"""
    filters = DevolucionFilter(
        page=page,
        limit=limit,
        search=search,
        estado=estado,
        motivo=motivo,
        metodo_reembolso=metodo_reembolso,
        cliente_id=cliente_id,
        usuario_registra_id=usuario_registra_id,
        sucursal_id=sucursal_id,
        venta_id=venta_id
    )

    return await use_case.get_devoluciones_paginated(filters)


@router.get("/pendientes-validacion", response_model=DevolucionPaginatedResponse)
@require_permission("devoluciones.validate")
async def get_pendientes_validacion(
    sucursal_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Obtiene devoluciones pendientes de validación"""
    return await use_case.get_pendientes_validacion(
        sucursal_id=sucursal_id,
        page=page,
        limit=limit
    )


@router.get("/pendientes-autorizacion", response_model=DevolucionPaginatedResponse)
@require_permission("devoluciones.authorize")
async def get_pendientes_autorizacion(
    sucursal_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Obtiene devoluciones pendientes de autorización"""
    return await use_case.get_pendientes_autorizacion(
        sucursal_id=sucursal_id,
        page=page,
        limit=limit
    )


@router.get("/pendientes-aprobacion", response_model=DevolucionPaginatedResponse)
@require_permission("devoluciones.approve")
async def get_pendientes_aprobacion(
    sucursal_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Obtiene devoluciones pendientes de aprobación"""
    return await use_case.get_pendientes_aprobacion(
        sucursal_id=sucursal_id,
        page=page,
        limit=limit
    )


@router.get("/{devolucion_id}", response_model=DevolucionWithDetallesResponse)
@require_permission("devoluciones.read")
async def get_devolucion(
    devolucion_id: int,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Obtiene una devolución específica por ID con sus detalles"""
    return await use_case.get_devolucion(devolucion_id)


# ========================
# Endpoints de Creación y Modificación
# ========================

@router.post("/", response_model=DevolucionWithDetallesResponse, status_code=status.HTTP_201_CREATED)
@require_permission("devoluciones.create")
async def create_devolucion(
    devolucion_data: DevolucionCreate,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Crea una nueva devolución"""
    return await use_case.create_devolucion(
        devolucion_data,
        created_by=current_user.id
    )


@router.put("/{devolucion_id}", response_model=DevolucionResponse)
@require_permission("devoluciones.update")
async def update_devolucion(
    devolucion_id: int,
    devolucion_data: DevolucionUpdate,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Actualiza una devolución existente (solo en estado CREADO)"""
    return await use_case.update_devolucion(
        devolucion_id,
        devolucion_data,
        updated_by=current_user.id
    )


@router.delete("/{devolucion_id}")
@require_permission("devoluciones.delete")
async def delete_devolucion(
    devolucion_id: int,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Elimina (soft delete) una devolución"""
    return await use_case.delete_devolucion(
        devolucion_id,
        deleted_by=current_user.id
    )


# ========================
# Endpoints de Cambio de Estado
# ========================

@router.post("/{devolucion_id}/validar", response_model=DevolucionResponse)
@require_permission("devoluciones.validate")
async def validar_devolucion(
    devolucion_id: int,
    data: Optional[DevolucionValidar] = None,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Valida una devolución (CREADO → VALIDADO)"""
    return await use_case.validar_devolucion(
        devolucion_id,
        validado_por=current_user.id,
        data=data
    )


@router.post("/{devolucion_id}/autorizar", response_model=DevolucionResponse)
@require_permission("devoluciones.authorize")
async def autorizar_devolucion(
    devolucion_id: int,
    data: Optional[DevolucionAutorizar] = None,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Autoriza una devolución (VALIDADO → AUTORIZADO)"""
    return await use_case.autorizar_devolucion(
        devolucion_id,
        autorizado_por=current_user.id,
        data=data
    )


@router.post("/{devolucion_id}/aprobar", response_model=DevolucionResponse)
@require_permission("devoluciones.approve")
async def aprobar_devolucion(
    devolucion_id: int,
    data: Optional[DevolucionAprobar] = None,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Aprueba una devolución (AUTORIZADO → APROBADO). Procesa inventario y reembolso automáticamente"""
    return await use_case.aprobar_devolucion(
        devolucion_id,
        aprobado_por=current_user.id,
        data=data
    )


@router.post("/{devolucion_id}/rechazar", response_model=DevolucionResponse)
@require_permission("devoluciones.validate")  # Cualquiera que pueda validar puede rechazar
async def rechazar_devolucion(
    devolucion_id: int,
    data: DevolucionRechazar,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Rechaza una devolución"""
    return await use_case.rechazar_devolucion(
        devolucion_id,
        rechazado_por=current_user.id,
        data=data
    )


# ========================
# Endpoints de Evidencias
# ========================

@router.post("/{devolucion_id}/evidencias", response_model=DevolucionResponse)
@require_permission("devoluciones.update")
async def agregar_evidencia(
    devolucion_id: int,
    evidencia_data: EvidenciaCreate,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Agrega una evidencia (URL de imagen en MinIO) a la devolución"""
    return await use_case.agregar_evidencia(devolucion_id, evidencia_data)


@router.delete("/{devolucion_id}/evidencias", response_model=DevolucionResponse)
@require_permission("devoluciones.update")
async def remover_evidencia(
    devolucion_id: int,
    evidencia_data: EvidenciaDelete,
    use_case: DevolucionUseCase = Depends(get_devolucion_use_case),
    current_user: UserResponse = Depends(get_current_user)
):
    """Remueve una evidencia de la devolución"""
    return await use_case.remover_evidencia(devolucion_id, evidencia_data.url)
