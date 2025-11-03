from typing import Optional, List, Dict, Any
from datetime import date, datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse

from app.core.dependencies import get_transaccion_use_cases, get_current_user, require_permission
from app.use_cases.transaccion_use_cases import TransaccionUseCases
from app.schemas.transaccion import (
    TransaccionCreate,
    TransaccionUpdate,
    TransaccionResponse,
    TransaccionListResponse,
    TransaccionConfirmar,
    TransaccionAnular,
    SaldoCajaResponse,
    StockProductoResponse,
    FiltrosTransaccion,
    ReporteTotalesResponse,
    FlujoCajaResponse,
    ValidacionTransferencia
)
from app.domain.entities.transaccion import (
    TipoTransaccionEnum,
    EstadoTransaccionEnum,
    ReferenciaEnum,
    MonedaEnum
)
from app.infrastructure.orm.models import UserModel

router = APIRouter(prefix="/transacciones", tags=["Transacciones"])


@router.post("/", response_model=TransaccionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaccion(
    transaccion_data: TransaccionCreate,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Crear nueva transacción
    """
    try:
        transaccion = await use_cases.create_transaccion(
            tipo=transaccion_data.tipo,
            sucursal_id=transaccion_data.sucursal_id,
            monto_total=transaccion_data.monto_total,
            created_by=current_user.id,
            origen=transaccion_data.origen,
            moneda=transaccion_data.moneda,
            subtipo=transaccion_data.subtipo,
            descripcion=transaccion_data.descripcion,
            caja_origen_id=transaccion_data.caja_origen_id,
            caja_destino_id=transaccion_data.caja_destino_id,
            cliente_id=transaccion_data.cliente_id,
            proveedor_id=transaccion_data.proveedor_id,
            referencia_tipo=transaccion_data.referencia_tipo,
            referencia_id=transaccion_data.referencia_id,
            tipo_cambio=transaccion_data.tipo_cambio,
            comprobante_url=transaccion_data.comprobante_url,
            metadata=transaccion_data.metadata,
            detalles=transaccion_data.detalles,
            idempotency_key=transaccion_data.idempotency_key
        )
        return transaccion

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.get("/{transaccion_id}", response_model=TransaccionResponse)
async def get_transaccion(
    transaccion_id: int,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Obtener transacción por ID
    """
    transaccion = await use_cases.get_transaccion_by_id(transaccion_id)
    if not transaccion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transacción no encontrada"
        )
    return transaccion


@router.get("/numero/{numero_transaccion}", response_model=TransaccionResponse)
async def get_transaccion_by_numero(
    numero_transaccion: str,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Obtener transacción por número
    """
    transaccion = await use_cases.get_transaccion_by_numero(numero_transaccion)
    if not transaccion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transacción no encontrada"
        )
    return transaccion


@router.put("/{transaccion_id}", response_model=TransaccionResponse)
async def update_transaccion(
    transaccion_id: int,
    transaccion_data: TransaccionUpdate,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Actualizar transacción (solo campos permitidos)
    """
    try:
        transaccion = await use_cases.update_transaccion(
            transaccion_id=transaccion_id,
            updated_by=current_user.id,
            subtipo=transaccion_data.subtipo,
            descripcion=transaccion_data.descripcion,
            comprobante_url=transaccion_data.comprobante_url,
            metadata=transaccion_data.metadata
        )
        return transaccion

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{transaccion_id}")
async def delete_transaccion(
    transaccion_id: int,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Eliminar transacción (soft delete)
    """
    try:
        success = await use_cases.delete_transaccion(transaccion_id, current_user.id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transacción no encontrada"
            )
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"message": "Transacción eliminada correctamente"}
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{transaccion_id}/restore")
async def restore_transaccion(
    transaccion_id: int,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Restaurar transacción eliminada
    """
    success = await use_cases.restore_transaccion(transaccion_id, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transacción no encontrada o no eliminada"
        )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"message": "Transacción restaurada correctamente"}
    )


@router.get("/", response_model=TransaccionListResponse)
async def get_transacciones(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(20, ge=1, le=100, description="Tamaño de página"),
    tipo: Optional[TipoTransaccionEnum] = Query(None, description="Filtrar por tipo"),
    estado: Optional[EstadoTransaccionEnum] = Query(None, description="Filtrar por estado"),
    sucursal_id: Optional[int] = Query(None, ge=1, description="Filtrar por sucursal"),
    caja_id: Optional[int] = Query(None, ge=1, description="Filtrar por caja"),
    cliente_id: Optional[int] = Query(None, ge=1, description="Filtrar por cliente"),
    proveedor_id: Optional[int] = Query(None, ge=1, description="Filtrar por proveedor"),
    fecha_desde: Optional[date] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    order_by: str = Query("fecha", description="Campo de ordenamiento"),
    order_direction: str = Query("desc", regex="^(asc|desc)$", description="Dirección de ordenamiento"),
    include_deleted: bool = Query(False, description="Incluir transacciones eliminadas"),
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Obtener transacciones paginadas con filtros
    """
    try:
        filters = {}
        if tipo:
            filters["tipo"] = tipo.value
        if estado:
            filters["estado"] = estado.value
        if sucursal_id:
            filters["sucursal_id"] = sucursal_id
        if caja_id:
            filters["caja_id"] = caja_id
        if cliente_id:
            filters["cliente_id"] = cliente_id
        if proveedor_id:
            filters["proveedor_id"] = proveedor_id
        if fecha_desde:
            filters["fecha_desde"] = fecha_desde
        if fecha_hasta:
            filters["fecha_hasta"] = fecha_hasta

        transacciones, pagination_info = await use_cases.get_transacciones_paginated(
            page=page,
            page_size=page_size,
            filters=filters if filters else None,
            order_by=order_by,
            order_direction=order_direction,
            include_deleted=include_deleted
        )

        return TransaccionListResponse(
            transacciones=transacciones,
            total=pagination_info["total"],
            page=pagination_info["page"],
            page_size=pagination_info["page_size"],
            total_pages=pagination_info["total_pages"]
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/search", response_model=List[TransaccionResponse])
async def search_transacciones(
    filtros: FiltrosTransaccion,
    limit: int = Query(100, ge=1, le=100, description="Límite de resultados"),
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases)
    # TODO: Re-enable auth when auth system is working
    # current_user: UserModel = Depends(get_current_user)
):
    """
    Búsqueda avanzada con filtros múltiples
    """
    try:
        transacciones = await use_cases.search_transacciones(
            fecha_desde=filtros.fecha_desde,
            fecha_hasta=filtros.fecha_hasta,
            tipo=filtros.tipo,
            estado=filtros.estado,
            sucursal_id=filtros.sucursal_id,
            caja_id=filtros.caja_id,
            cliente_id=filtros.cliente_id,
            proveedor_id=filtros.proveedor_id,
            numero_transaccion=filtros.numero_transaccion,
            referencia_tipo=filtros.referencia_tipo,
            referencia_id=filtros.referencia_id,
            moneda=filtros.moneda,
            limit=limit
        )
        return transacciones

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@router.post("/{transaccion_id}/confirmar", response_model=TransaccionResponse)
async def confirmar_transaccion(
    transaccion_id: int,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Confirmar/Postear transacción
    """
    try:
        transaccion = await use_cases.confirmar_transaccion(
            transaccion_id=transaccion_id,
            confirmed_by=current_user.id
        )
        return transaccion

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{transaccion_id}/anular", response_model=TransaccionResponse)
async def anular_transaccion(
    transaccion_id: int,
    data: TransaccionAnular,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Anular transacción
    """
    try:
        transaccion = await use_cases.anular_transaccion(
            transaccion_id=transaccion_id,
            cancelled_by=current_user.id,
            motivo=data.motivo
        )
        return transaccion

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# Endpoints específicos por tipo de transacción

@router.post("/transferencias", response_model=TransaccionResponse, status_code=status.HTTP_201_CREATED)
async def create_transferencia(
    sucursal_id: int,
    caja_origen_id: int,
    caja_destino_id: int,
    monto: Decimal,
    descripcion: str,
    metadata: Optional[Dict[str, Any]] = None,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Crear transferencia entre cajas
    """
    try:
        transaccion = await use_cases.create_transferencia(
            sucursal_id=sucursal_id,
            caja_origen_id=caja_origen_id,
            caja_destino_id=caja_destino_id,
            monto=monto,
            descripcion=descripcion,
            created_by=current_user.id,
            metadata=metadata
        )
        return transaccion

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/ajustes-inventario", response_model=TransaccionResponse, status_code=status.HTTP_201_CREATED)
async def create_ajuste_inventario(
    sucursal_id: int,
    producto_id: int,
    bodega_id: int,
    cantidad_ajuste: int,
    costo_unitario: Decimal,
    motivo: str,
    observaciones: Optional[str] = None,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Crear ajuste de inventario
    """
    try:
        transaccion = await use_cases.create_ajuste_inventario(
            sucursal_id=sucursal_id,
            producto_id=producto_id,
            bodega_id=bodega_id,
            cantidad_ajuste=cantidad_ajuste,
            costo_unitario=costo_unitario,
            motivo=motivo,
            created_by=current_user.id,
            observaciones=observaciones
        )
        return transaccion

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# Endpoints de consulta

@router.get("/cajas/{caja_id}/saldo", response_model=SaldoCajaResponse)
async def get_saldo_caja(
    caja_id: int,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Obtener saldo actual de una caja
    """
    try:
        saldo = await use_cases.get_saldo_caja(caja_id)
        return SaldoCajaResponse(
            caja_id=caja_id,
            saldo=saldo,
            moneda=MonedaEnum.GTQ,
            fecha_calculo=datetime.utcnow()
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener saldo de caja"
        )


@router.get("/productos/{producto_id}/stock", response_model=StockProductoResponse)
async def get_stock_producto(
    producto_id: int,
    bodega_id: Optional[int] = Query(None, description="ID de bodega específica"),
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Obtener stock disponible de un producto
    """
    try:
        stock = await use_cases.get_stock_producto(producto_id, bodega_id)
        return StockProductoResponse(
            producto_id=producto_id,
            bodega_id=bodega_id,
            stock_disponible=stock,
            fecha_calculo=datetime.utcnow()
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener stock de producto"
        )


@router.post("/transferencias/validar", response_model=ValidacionTransferencia)
async def validar_transferencia(
    caja_origen_id: int,
    caja_destino_id: int,
    monto: Decimal,
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Validar transferencia entre cajas
    """
    try:
        validacion = await use_cases.transaccion_repository.validate_transferencia(
            caja_origen_id, caja_destino_id, monto
        )
        return ValidacionTransferencia(
            es_valida=validacion["es_valida"],
            mensaje=validacion["mensaje"],
            detalles=validacion["detalles"]
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al validar transferencia"
        )


# Endpoints de reportes

@router.get("/reportes/totales", response_model=List[ReporteTotalesResponse])
async def get_reportes_totales(
    fecha_desde: date = Query(..., description="Fecha inicio del reporte"),
    fecha_hasta: date = Query(..., description="Fecha fin del reporte"),
    sucursal_id: Optional[int] = Query(None, description="Filtrar por sucursal"),
    grupo_por: str = Query("tipo", regex="^(tipo|dia|semana|mes|caja)$", description="Agrupar por"),
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Obtener totales para reportes
    """
    try:
        reportes = await use_cases.get_reportes_totales(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            sucursal_id=sucursal_id,
            grupo_por=grupo_por
        )
        return [
            ReporteTotalesResponse(
                grupo=reporte["grupo"],
                periodo=reporte["periodo"],
                tipo_transaccion=reporte.get("tipo_transaccion"),
                total_ingresos=reporte.get("total_monto", Decimal('0.00')),
                total_egresos=Decimal('0.00'),  # Se calculará en función del tipo
                cantidad_transacciones=reporte["cantidad_transacciones"],
                moneda=MonedaEnum(reporte["moneda"])
            )
            for reporte in reportes
        ]

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/cajas/{caja_id}/flujo", response_model=FlujoCajaResponse)
async def get_flujo_caja(
    caja_id: int,
    fecha_desde: date = Query(..., description="Fecha inicio del periodo"),
    fecha_hasta: date = Query(..., description="Fecha fin del periodo"),
    use_cases: TransaccionUseCases = Depends(get_transaccion_use_cases),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Obtener flujo de caja por periodo
    """
    try:
        flujo = await use_cases.get_flujo_caja(
            caja_id=caja_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta
        )
        return FlujoCajaResponse(
            caja_id=flujo["caja_id"],
            fecha_desde=flujo["fecha_desde"],
            fecha_hasta=flujo["fecha_hasta"],
            saldo_inicial=Decimal('0.00'),  # Se calculará
            total_ingresos=flujo["total_ingresos"],
            total_egresos=flujo["total_egresos"],
            saldo_final=flujo["saldo_neto"],
            movimientos_detalle=[],
            moneda=MonedaEnum.GTQ
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )