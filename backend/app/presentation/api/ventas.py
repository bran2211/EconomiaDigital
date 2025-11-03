from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_venta_use_case,
    get_detalle_venta_use_case,
    get_current_user,
    require_permission
)
from app.core.database import get_database
from app.domain.entities.user import User
from app.services.notification_service import NotificationService
from app.schemas.venta import (
    VentaCreate,
    VentaUpdate,
    VentaResponse,
    VentaPaginatedResponse,
    VentaOperationResult,
    VentaListParams,
    VentaEstadisticas,
    VentaWithDetalles,
    VentaCambioEstado,
    VentaCambioEstadoGeneral,
    VentaValidacion,
    VentaAutorizacion,
    DetalleVentaCreate,
    DetalleVentaUpdate,
    DetalleVentaResponse,
    EstadoVentaEnum,
    TipoVentaEnum,
    OrigenVentaEnum
)
from app.use_cases.venta_use_cases import VentaUseCase, DetalleVentaUseCase

router = APIRouter(prefix="/ventas", tags=["Ventas"])


# ========================
# ENDPOINTS DE VENTAS - CRUD BÁSICO
# ========================

@router.post("/", response_model=VentaResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("ventas.create"))])
async def create_venta(
    venta_data: VentaCreate,
    created_by: Optional[int] = Query(None, description="ID del usuario que crea la venta"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user),
) -> VentaResponse:
    """
    Crear una nueva venta

    Validaciones automáticas:
    - Cliente, vendedor, sucursal y caja existen y están activos
    - Generación automática de número de venta con formato YYYYMM0000000001
    - Estado inicial: CREADO
    - Cálculos automáticos de totales

    Nota: La venta se crea sin detalles. Usar endpoints de detalles para agregar productos.
    """
    venta = await venta_use_case.create_venta(venta_data, created_by)

    # Crear notificación de nueva venta
    try:
        notification_service = NotificationService(db)
        await notification_service.notify_venta_created(
            venta_id=venta.id,
            numero_venta=venta.numero_venta,
            cliente_nombre=getattr(venta, 'cliente_nombre', 'Cliente'),
            total=float(venta.total_con_impuesto),
            usuario_id=current_user.id
        )
    except Exception as e:
        # No fallar la creación de venta si falla la notificación
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error creando notificación de venta: {e}")

    return venta


@router.get("/", response_model=VentaPaginatedResponse, dependencies=[Depends(require_permission("ventas.read"))])
async def get_ventas(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Ventas por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en número de venta, nombre de cliente, observaciones"),
    estado: Optional[EstadoVentaEnum] = Query(None, description="Filtrar por estado específico"),
    tipo_venta: Optional[TipoVentaEnum] = Query(None, description="Filtrar por tipo de venta"),
    origen_venta: Optional[OrigenVentaEnum] = Query(None, description="Filtrar por origen de venta"),
    cliente_id: Optional[int] = Query(None, gt=0, description="Filtrar por cliente"),
    vendedor_id: Optional[int] = Query(None, gt=0, description="Filtrar por vendedor"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    caja_id: Optional[int] = Query(None, gt=0, description="Filtrar por caja"),
    fecha_desde: Optional[date] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    total_min: Optional[float] = Query(None, ge=0, description="Total mínimo"),
    total_max: Optional[float] = Query(None, gt=0, description="Total máximo"),
    procesado_inventario: Optional[bool] = Query(None, description="Filtrar por procesamiento de inventario"),
    procesado_caja: Optional[bool] = Query(None, description="Filtrar por procesamiento de caja"),
    sort_by: str = Query("fecha_venta", description="Campo de ordenamiento"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Dirección del ordenamiento"),
    include_deleted: bool = Query(False, description="Incluir ventas eliminadas"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaPaginatedResponse:
    """
    Obtener ventas paginadas con filtros opcionales

    Permite búsqueda y filtrado por múltiples criterios:
    - Búsqueda de texto en número de venta y observaciones
    - Estado, tipo, fechas, totales
    - Cliente, vendedor, sucursal, caja
    - Estado de procesamiento (inventario/caja)
    """
    from decimal import Decimal

    params = VentaListParams(
        page=page,
        limit=limit,
        search=search,
        estado=estado,
        tipo_venta=tipo_venta,
        origen_venta=origen_venta,
        cliente_id=cliente_id,
        vendedor_id=vendedor_id,
        sucursal_id=sucursal_id,
        caja_id=caja_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        total_min=Decimal(str(total_min)) if total_min is not None else None,
        total_max=Decimal(str(total_max)) if total_max is not None else None,
        procesado_inventario=procesado_inventario,
        procesado_caja=procesado_caja,
        sort_by=sort_by,
        order=order,
        include_deleted=include_deleted
    )
    return await venta_use_case.get_ventas_paginated(params)


@router.get("/{venta_id}", response_model=VentaResponse)
async def get_venta(
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaResponse:
    """
    Obtener una venta específica por ID

    Incluye todos los campos de la venta pero sin detalles.
    Para obtener con detalles usar el endpoint /{venta_id}/completa
    """
    return await venta_use_case.get_venta_by_id(venta_id)


@router.get("/{venta_id}/completa", response_model=VentaWithDetalles)
async def get_venta_completa(
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaWithDetalles:
    """
    Obtener una venta con todos sus detalles

    Incluye la venta completa y la lista de todos sus items/detalles
    con cálculos automáticos de precios, descuentos e impuestos.
    """
    return await venta_use_case.get_venta_with_detalles(venta_id)


@router.get("/numero/{numero_venta}", response_model=VentaResponse)
async def get_venta_by_numero(
    numero_venta: str = Path(..., regex="^[0-9]{16}$", description="Número de venta (16 dígitos)"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaResponse:
    """
    Obtener una venta por su número único

    El número de venta tiene formato YYYYMM0000000001 (16 dígitos):
    - YYYY: Año (ej: 2025)
    - MM: Mes (01-12)
    - 0000000001: Correlativo de 10 dígitos
    """
    return await venta_use_case.get_venta_by_numero(numero_venta)


@router.put("/{venta_id}", response_model=VentaResponse, dependencies=[Depends(require_permission("ventas.update"))])
async def update_venta(
    venta_data: VentaUpdate,
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    updated_by: Optional[int] = Query(None, description="ID del usuario que actualiza"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaResponse:
    """
    Actualizar una venta existente

    Solo se pueden modificar ventas en estado CREADO.
    Campos modificables:
    - observaciones
    - porcentaje_impuesto (recalcula totales automáticamente)
    """
    return await venta_use_case.update_venta(venta_id, venta_data, updated_by)


@router.delete("/{venta_id}", response_model=VentaOperationResult, dependencies=[Depends(require_permission("ventas.delete"))])
async def delete_venta(
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaOperationResult:
    """
    Eliminar una venta (soft delete)

    Solo se pueden eliminar ventas en estado CREADO.
    La venta se marca como eliminada pero se conserva en la base de datos.
    """
    return await venta_use_case.delete_venta(venta_id)


# ========================
# ENDPOINTS DE CAMBIO DE ESTADO
# ========================

@router.post("/{venta_id}/validar", response_model=VentaOperationResult, dependencies=[Depends(require_permission("ventas.authorize"))])
async def validar_venta(
    validacion_data: VentaValidacion,
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    validado_por: Optional[int] = Query(None, description="ID del usuario que valida"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user),
) -> VentaOperationResult:
    """
    Validar una venta (CREADO → VALIDADO)

    Validaciones automáticas:
    - Venta debe estar en estado CREADO
    - Debe tener al menos un detalle
    - Opcional: Verificar stock disponible
    - Opcional: Procesar inventario automáticamente

    Al validar se puede:
    - validar_stock: Verificar que hay suficiente stock
    - procesar_inventario: Descontar stock automáticamente
    """
    result = await venta_use_case.validar_venta(venta_id, validacion_data, validado_por)

    # Notificar que la venta requiere autorización
    try:
        venta = await venta_use_case.get_venta_by_id(venta_id)
        notification_service = NotificationService(db)
        await notification_service.notify_venta_pendiente_autorizacion(
            venta_id=venta.id,
            numero_venta=venta.numero_venta,
            vendedor_nombre=getattr(venta, 'vendedor_nombre', 'Vendedor'),
            total=float(venta.total_con_impuesto)
        )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error creando notificación de validación: {e}")

    return result


@router.post("/{venta_id}/autorizar", response_model=VentaOperationResult, dependencies=[Depends(require_permission("ventas.authorize"))])
async def autorizar_venta(
    autorizacion_data: VentaAutorizacion,
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    autorizado_por: Optional[int] = Query(None, description="ID del usuario que autoriza"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user),
) -> VentaOperationResult:
    """
    Autorizar una venta (VALIDADO → AUTORIZADO)

    Validaciones automáticas:
    - Venta debe estar en estado VALIDADO
    - Opcional: Procesar caja automáticamente

    Al autorizar se puede:
    - procesar_caja: Registrar movimiento de ingreso en caja
    """
    result = await venta_use_case.autorizar_venta(venta_id, autorizacion_data, autorizado_por)

    # Notificar al vendedor que su venta fue autorizada
    try:
        venta = await venta_use_case.get_venta_by_id(venta_id)
        notification_service = NotificationService(db)

        # Notificar al vendedor
        if hasattr(venta, 'vendedor_id') and venta.vendedor_id:
            await notification_service.notify_venta_autorizada(
                venta_id=venta.id,
                numero_venta=venta.numero_venta,
                autorizada_por=f"{current_user.first_name} {current_user.last_name}",
                usuario_vendedor_id=venta.vendedor_id
            )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error creando notificación de autorización: {e}")

    return result


@router.post("/{venta_id}/anular", response_model=VentaOperationResult, dependencies=[Depends(require_permission("ventas.delete"))])
async def anular_venta(
    cambio_data: VentaCambioEstado,
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    anulado_por: Optional[int] = Query(None, description="ID del usuario que anula"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user),
) -> VentaOperationResult:
    """
    Anular una venta (cualquier estado → ANULADO)

    Validaciones automáticas:
    - Solo se pueden anular ventas en estados: CREADO, VALIDADO, AUTORIZADO
    - Revierte automáticamente procesamientos de inventario y caja si existen

    La anulación es irreversible y revierte todos los procesamientos.
    """
    result = await venta_use_case.anular_venta(venta_id, cambio_data, anulado_por)

    # Notificar al vendedor que su venta fue rechazada/anulada
    try:
        venta = await venta_use_case.get_venta_by_id(venta_id)
        notification_service = NotificationService(db)

        # Notificar al vendedor
        if hasattr(venta, 'vendedor_id') and venta.vendedor_id:
            await notification_service.notify_venta_rechazada(
                venta_id=venta.id,
                numero_venta=venta.numero_venta,
                rechazada_por=f"{current_user.first_name} {current_user.last_name}",
                motivo=cambio_data.observaciones,
                usuario_vendedor_id=venta.vendedor_id
            )
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error creando notificación de anulación: {e}")

    return result


@router.post("/{venta_id}/estado", response_model=VentaOperationResult)
async def cambiar_estado_venta(
    cambio_data: VentaCambioEstadoGeneral,
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    cambiado_por: Optional[int] = Query(None, description="ID del usuario que cambia el estado"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaOperationResult:
    """
    Cambiar estado de una venta (AUTORIZADO → EN_CAMINO, ENTREGADO, CERRADO)

    Validaciones automáticas:
    - Estados permitidos: EN_CAMINO, ENTREGADO, CERRADO
    - Secuencia válida de estados según flujo de negocio
    - AUTORIZADO → EN_CAMINO → ENTREGADO → CERRADO

    Este endpoint permite cambiar el estado de una venta autorizada
    a través del flujo normal de entrega.
    """
    return await venta_use_case.cambiar_estado_venta(venta_id, cambio_data, cambiado_por)


# ========================
# ENDPOINTS DE CONSULTAS ESPECIALIZADAS
# ========================

@router.get("/estado/{estado}", response_model=VentaPaginatedResponse)
async def get_ventas_por_estado(
    estado: EstadoVentaEnum = Path(..., description="Estado de las ventas a consultar"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Ventas por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaPaginatedResponse:
    """
    Obtener ventas filtradas por estado específico

    Estados disponibles:
    - creado: Ventas recién creadas, pendientes de validación
    - validado: Ventas validadas, pendientes de autorización
    - autorizado: Ventas autorizadas, pendientes de envío
    - en_camino: Ventas en proceso de entrega
    - entregado: Ventas entregadas, pendientes de cierre
    - cerrado: Ventas completamente procesadas
    - anulado: Ventas anuladas
    """
    return await venta_use_case.get_ventas_por_estado(estado, page, limit, sucursal_id)


@router.get("/pendientes/validacion", response_model=VentaPaginatedResponse)
async def get_ventas_pendientes_validacion(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Ventas por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaPaginatedResponse:
    """
    Obtener ventas pendientes de validación (estado CREADO)

    Útil para dashboards y notificaciones de ventas que requieren atención.
    """
    return await venta_use_case.get_ventas_por_estado(EstadoVentaEnum.CREADO, page, limit, sucursal_id)


@router.get("/pendientes/autorizacion", response_model=VentaPaginatedResponse)
async def get_ventas_pendientes_autorizacion(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Ventas por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaPaginatedResponse:
    """
    Obtener ventas pendientes de autorización (estado VALIDADO)

    Útil para supervisores que deben autorizar ventas validadas.
    """
    return await venta_use_case.get_ventas_por_estado(EstadoVentaEnum.VALIDADO, page, limit, sucursal_id)


# ========================
# ENDPOINTS DE REPORTES Y ESTADÍSTICAS
# ========================

@router.get("/estadisticas/periodo", response_model=VentaEstadisticas)
async def get_estadisticas_ventas(
    fecha_desde: date = Query(..., description="Fecha inicio del período"),
    fecha_hasta: date = Query(..., description="Fecha fin del período"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaEstadisticas:
    """
    Obtener estadísticas de ventas para un período específico

    Incluye:
    - Total de ventas realizadas
    - Monto total vendido
    - Promedio por venta
    - Período de consulta

    Útil para reportes gerenciales y dashboards.
    """
    return await venta_use_case.get_estadisticas_ventas(fecha_desde, fecha_hasta, sucursal_id)


# ========================
# ENDPOINTS DE DETALLES DE VENTA
# ========================

@router.post("/{venta_id}/detalles", response_model=DetalleVentaResponse, status_code=status.HTTP_201_CREATED)
async def agregar_detalle(
    detalle_data: DetalleVentaCreate,
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> DetalleVentaResponse:
    """
    Agregar un detalle/item a una venta

    Validaciones automáticas:
    - Venta debe estar en estado CREADO
    - Producto debe existir y estar activo
    - Si no se especifica precio_unitario, toma el precio actual del producto
    - Cálculo automático de descuentos, impuestos y totales
    - Recálculo automático de totales de la venta

    Al agregar un detalle:
    - Se valida stock del producto
    - Se heredan configuraciones de impuesto de la venta
    - Se recalculan todos los totales automáticamente
    """
    return await venta_use_case.agregar_detalle(venta_id, detalle_data)


@router.get("/{venta_id}/detalles", response_model=List[DetalleVentaResponse])
async def get_detalles_venta(
    venta_id: int = Path(..., gt=0, description="ID de la venta"),
    detalle_use_case: DetalleVentaUseCase = Depends(get_detalle_venta_use_case),
) -> List[DetalleVentaResponse]:
    """
    Obtener todos los detalles de una venta específica

    Devuelve la lista completa de items/productos de la venta
    con todos los cálculos de precios, descuentos e impuestos.
    """
    return await detalle_use_case.get_detalles_by_venta(venta_id)


@router.get("/detalles/{detalle_id}", response_model=DetalleVentaResponse)
async def get_detalle(
    detalle_id: int = Path(..., gt=0, description="ID del detalle"),
    detalle_use_case: DetalleVentaUseCase = Depends(get_detalle_venta_use_case),
) -> DetalleVentaResponse:
    """
    Obtener un detalle específico por ID

    Útil para consultas puntuales de items específicos.
    """
    return await detalle_use_case.get_detalle_by_id(detalle_id)


@router.put("/detalles/{detalle_id}", response_model=DetalleVentaResponse)
async def actualizar_detalle(
    detalle_data: DetalleVentaUpdate,
    detalle_id: int = Path(..., gt=0, description="ID del detalle"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> DetalleVentaResponse:
    """
    Actualizar un detalle de venta existente

    Validaciones automáticas:
    - La venta debe estar en estado CREADO
    - Recálculo automático de totales del item
    - Recálculo automático de totales de la venta

    Campos modificables:
    - cantidad: Nueva cantidad del producto
    - precio_unitario: Nuevo precio unitario
    - porcentaje_descuento: Nuevo descuento específico del item
    - porcentaje_impuesto: Nuevo impuesto específico del item
    """
    return await venta_use_case.actualizar_detalle(detalle_id, detalle_data)


@router.delete("/detalles/{detalle_id}", response_model=VentaOperationResult)
async def eliminar_detalle(
    detalle_id: int = Path(..., gt=0, description="ID del detalle"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaOperationResult:
    """
    Eliminar un detalle de venta

    Validaciones automáticas:
    - La venta debe estar en estado CREADO
    - Recálculo automático de totales de la venta

    El detalle se elimina permanentemente de la base de datos.
    """
    return await venta_use_case.eliminar_detalle(detalle_id)


# ========================
# ENDPOINTS ADICIONALES DE UTILIDAD
# ========================

@router.get("/tipos/estados", response_model=List[str])
async def get_estados_disponibles() -> List[str]:
    """
    Obtener lista de todos los estados disponibles para ventas

    Útil para formularios y filtros en frontend.
    """
    return [estado.value for estado in EstadoVentaEnum]


@router.get("/tipos/tipos-venta", response_model=List[str])
async def get_tipos_venta_disponibles() -> List[str]:
    """
    Obtener lista de todos los tipos de venta disponibles

    Útil para formularios y filtros en frontend.
    """
    return [tipo.value for tipo in TipoVentaEnum]


@router.get("/online/pendientes", response_model=VentaPaginatedResponse)
async def get_ventas_online_pendientes(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Ventas por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> VentaPaginatedResponse:
    """
    Obtener ventas en línea pendientes de validación/autorización

    Filtra automáticamente por:
    - Origen: ONLINE
    - Estados: CREADO, VALIDADO (pendientes de procesar)
    """
    from decimal import Decimal

    params = VentaListParams(
        page=page,
        limit=limit,
        origen_venta=OrigenVentaEnum.ONLINE,
        sucursal_id=sucursal_id,
        sort_by="fecha_venta",
        order="desc"
    )
    return await venta_use_case.get_ventas_paginated(params)


# ========================
# ENDPOINTS DE EXPORTACIÓN
# ========================

@router.get("/{venta_id}/pdf")
async def generate_venta_pdf(
    venta_id: int = Path(..., description="ID de la venta"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
    db: AsyncSession = Depends(get_database),
) -> Response:
    """
    Generar PDF profesional de una venta con todos sus detalles

    Genera un documento PDF completamente formateado que incluye:
    - Información de la empresa
    - Datos completos de la venta
    - Tabla de productos con precios y descuentos
    - Resumen de totales
    - Estado de la venta con color

    El PDF se puede descargar directamente desde el navegador.
    """
    try:
        # Obtener venta completa con detalles
        venta_completa = await venta_use_case.get_venta_with_detalles(venta_id)

        if not venta_completa:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Venta con ID {venta_id} no encontrada"
            )

        # Obtener configuración del sistema
        from app.use_cases.configuracion_use_cases import ConfiguracionUseCases
        from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl

        config_repo = ConfiguracionRepositoryImpl(db)
        config_use_case = ConfiguracionUseCases(config_repo)
        config = await config_use_case.get_configuracion()

        # Importar el servicio PDF
        from app.infrastructure.services.pdf_service import PDFService

        pdf_service = PDFService()

        # Generar PDF con configuración
        pdf_bytes = await pdf_service.generate_venta_pdf(
            venta=venta_completa.venta,
            detalles=venta_completa.detalles,
            cliente_nombre=getattr(venta_completa.venta, "cliente_nombre", None),
            vendedor_nombre=getattr(venta_completa.venta, "vendedor_nombre", None),
            sucursal_nombre=getattr(venta_completa.venta, "sucursal_nombre", None),
            caja_nombre=getattr(venta_completa.venta, "caja_nombre", None),
            config=config
        )

        # Crear nombre del archivo
        numero_venta = venta_completa.venta.numero_venta or str(venta_id)
        filename = f"venta_{numero_venta}.pdf"

        # Retornar respuesta con PDF
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Type": "application/pdf"
            }
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando PDF: {str(e)}"
        )