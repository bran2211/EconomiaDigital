from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_compra_use_case, get_detalle_compra_use_case, require_permission
from app.core.database import get_database
from app.schemas.compra import (
    CompraCreate,
    CompraUpdate,
    CompraResponse,
    CompraPaginatedResponse,
    CompraOperationResult,
    CompraListParams,
    CompraEstadisticas,
    CompraWithDetalles,
    CompraCambioEstado,
    CompraCambioEstadoGeneral,
    CompraValidacion,
    CompraAutorizacion,
    DetalleCompraCreate,
    DetalleCompraUpdate,
    DetalleCompraResponse,
    EstadoCompraEnum,
    TipoCompraEnum
)
from app.use_cases.compra_use_cases import CompraUseCase, DetalleCompraUseCase

router = APIRouter(prefix="/compras", tags=["Compras"])


# ========================
# ENDPOINTS DE COMPRAS - CRUD BÁSICO
# ========================

@router.post("/", response_model=CompraResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("compras.create"))])
async def create_compra(
    compra_data: CompraCreate,
    created_by: Optional[int] = Query(None, description="ID del usuario que crea la compra"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraResponse:
    """
    Crear una nueva compra

    Validaciones automáticas:
    - Proveedor, comprador, sucursal y caja existen y están activos
    - Generación automática de número de compra con formato YYYYMM0000000001
    - Estado inicial: CREADO
    - Cálculos automáticos de totales

    Nota: La compra se crea sin detalles. Usar endpoints de detalles para agregar productos.
    """
    return await compra_use_case.create_compra(compra_data, created_by)


@router.get("/", response_model=CompraPaginatedResponse, dependencies=[Depends(require_permission("compras.read"))])
async def get_compras(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Compras por página"),
    search: Optional[str] = Query(None, max_length=100, description="Buscar en número de compra, observaciones"),
    estado: Optional[EstadoCompraEnum] = Query(None, description="Filtrar por estado específico"),
    tipo_compra: Optional[TipoCompraEnum] = Query(None, description="Filtrar por tipo de compra"),
    proveedor_id: Optional[int] = Query(None, gt=0, description="Filtrar por proveedor"),
    comprador_id: Optional[int] = Query(None, gt=0, description="Filtrar por comprador"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    caja_id: Optional[int] = Query(None, gt=0, description="Filtrar por caja"),
    fecha_desde: Optional[date] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    total_min: Optional[float] = Query(None, ge=0, description="Total mínimo"),
    total_max: Optional[float] = Query(None, gt=0, description="Total máximo"),
    procesado_inventario: Optional[bool] = Query(None, description="Filtrar por procesamiento de inventario"),
    procesado_caja: Optional[bool] = Query(None, description="Filtrar por procesamiento de caja"),
    sort_by: str = Query("fecha_compra", description="Campo de ordenamiento"),
    order: str = Query("desc", pattern="^(asc|desc)$", description="Dirección del ordenamiento"),
    include_deleted: bool = Query(False, description="Incluir compras eliminadas"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraPaginatedResponse:
    """
    Obtener compras paginadas con filtros opcionales

    Permite búsqueda y filtrado por múltiples criterios:
    - Búsqueda de texto en número de compra y observaciones
    - Estado, tipo, fechas, totales
    - Proveedor, comprador, sucursal, caja
    - Estado de procesamiento (inventario/caja)
    """
    from decimal import Decimal

    params = CompraListParams(
        page=page,
        limit=limit,
        search=search,
        estado=estado,
        tipo_compra=tipo_compra,
        proveedor_id=proveedor_id,
        comprador_id=comprador_id,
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
    return await compra_use_case.get_compras_paginated(params)


@router.get("/{compra_id}", response_model=CompraResponse)
async def get_compra(
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraResponse:
    """
    Obtener una compra específica por ID

    Incluye todos los campos de la compra pero sin detalles.
    Para obtener con detalles usar el endpoint /{compra_id}/completa
    """
    return await compra_use_case.get_compra_by_id(compra_id)


@router.get("/{compra_id}/completa", response_model=CompraWithDetalles)
async def get_compra_completa(
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraWithDetalles:
    """
    Obtener una compra con todos sus detalles

    Incluye la compra completa y la lista de todos sus items/detalles
    con cálculos automáticos de precios, descuentos e impuestos.
    """
    return await compra_use_case.get_compra_with_detalles(compra_id)


@router.get("/numero/{numero_compra}", response_model=CompraResponse)
async def get_compra_by_numero(
    numero_compra: str = Path(..., regex="^[0-9]{16}$", description="Número de compra (16 dígitos)"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraResponse:
    """
    Obtener una compra por su número único

    El número de compra tiene formato YYYYMM0000000001 (16 dígitos):
    - YYYY: Año (ej: 2025)
    - MM: Mes (01-12)
    - 0000000001: Correlativo de 10 dígitos
    """
    return await compra_use_case.get_compra_by_numero(numero_compra)


@router.put("/{compra_id}", response_model=CompraResponse, dependencies=[Depends(require_permission("compras.update"))])
async def update_compra(
    compra_data: CompraUpdate,
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    updated_by: Optional[int] = Query(None, description="ID del usuario que actualiza"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraResponse:
    """
    Actualizar una compra existente

    Solo se pueden modificar compras en estado CREADO.
    Campos modificables:
    - observaciones
    - porcentaje_impuesto (recalcula totales automáticamente)
    """
    return await compra_use_case.update_compra(compra_id, compra_data, updated_by)


@router.delete("/{compra_id}", response_model=CompraOperationResult, dependencies=[Depends(require_permission("compras.delete"))])
async def delete_compra(
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraOperationResult:
    """
    Eliminar una compra (soft delete)

    Solo se pueden eliminar compras en estado CREADO.
    La compra se marca como eliminada pero se conserva en la base de datos.
    """
    return await compra_use_case.delete_compra(compra_id)


# ========================
# ENDPOINTS DE CAMBIO DE ESTADO
# ========================

@router.post("/{compra_id}/validar", response_model=CompraOperationResult, dependencies=[Depends(require_permission("compras.authorize"))])
async def validar_compra(
    validacion_data: CompraValidacion,
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    validado_por: Optional[int] = Query(None, description="ID del usuario que valida"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraOperationResult:
    """
    Validar una compra (CREADO → VALIDADO)

    Validaciones automáticas:
    - Compra debe estar en estado CREADO
    - Debe tener al menos un detalle
    - Opcional: Verificar stock disponible
    - Opcional: Procesar inventario automáticamente

    Al validar se puede:
    - validar_stock: Verificar que hay suficiente capacidad de almacenamiento
    - procesar_inventario: Incrementar stock automáticamente
    """
    return await compra_use_case.validar_compra(compra_id, validacion_data, validado_por)


@router.post("/{compra_id}/autorizar", response_model=CompraOperationResult, dependencies=[Depends(require_permission("compras.authorize"))])
async def autorizar_compra(
    autorizacion_data: CompraAutorizacion,
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    autorizado_por: Optional[int] = Query(None, description="ID del usuario que autoriza"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraOperationResult:
    """
    Autorizar una compra (VALIDADO → AUTORIZADO)

    Validaciones automáticas:
    - Compra debe estar en estado VALIDADO
    - Opcional: Procesar caja automáticamente

    Al autorizar se puede:
    - procesar_caja: Registrar movimiento de egreso en caja
    """
    return await compra_use_case.autorizar_compra(compra_id, autorizacion_data, autorizado_por)


@router.post("/{compra_id}/anular", response_model=CompraOperationResult)
async def anular_compra(
    cambio_data: CompraCambioEstado,
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    anulado_por: Optional[int] = Query(None, description="ID del usuario que anula"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraOperationResult:
    """
    Anular una compra (cualquier estado → ANULADO)

    Validaciones automáticas:
    - Solo se pueden anular compras en estados: CREADO, VALIDADO, AUTORIZADO
    - Revierte automáticamente procesamientos de inventario y caja si existen

    La anulación es irreversible y revierte todos los procesamientos.
    """
    return await compra_use_case.anular_compra(compra_id, cambio_data, anulado_por)


@router.post("/{compra_id}/estado", response_model=CompraOperationResult)
async def cambiar_estado_compra(
    cambio_data: CompraCambioEstadoGeneral,
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    cambiado_por: Optional[int] = Query(None, description="ID del usuario que cambia el estado"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraOperationResult:
    """
    Cambiar estado de una compra (AUTORIZADO → EN_CAMINO, RECIBIDO, CERRADO)

    Validaciones automáticas:
    - Estados permitidos: EN_CAMINO, RECIBIDO, CERRADO
    - Secuencia válida de estados según flujo de negocio
    - AUTORIZADO → EN_CAMINO → RECIBIDO → CERRADO

    Este endpoint permite cambiar el estado de una compra autorizada
    a través del flujo normal de recepción.
    """
    return await compra_use_case.cambiar_estado_compra(compra_id, cambio_data, cambiado_por)


# ========================
# ENDPOINTS DE CONSULTAS ESPECIALIZADAS
# ========================

@router.get("/estado/{estado}", response_model=CompraPaginatedResponse)
async def get_compras_por_estado(
    estado: EstadoCompraEnum = Path(..., description="Estado de las compras a consultar"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Compras por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraPaginatedResponse:
    """
    Obtener compras filtradas por estado específico

    Estados disponibles:
    - creado: Compras recién creadas, pendientes de validación
    - validado: Compras validadas, pendientes de autorización
    - autorizado: Compras autorizadas, pendientes de recepción
    - en_camino: Compras en proceso de entrega
    - recibido: Compras recibidas, pendientes de cierre
    - cerrado: Compras completamente procesadas
    - anulado: Compras anuladas
    """
    return await compra_use_case.get_compras_por_estado(estado, page, limit, sucursal_id)


@router.get("/pendientes/validacion", response_model=CompraPaginatedResponse)
async def get_compras_pendientes_validacion(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Compras por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraPaginatedResponse:
    """
    Obtener compras pendientes de validación (estado CREADO)

    Útil para dashboards y notificaciones de compras que requieren atención.
    """
    return await compra_use_case.get_compras_por_estado(EstadoCompraEnum.CREADO, page, limit, sucursal_id)


@router.get("/pendientes/autorizacion", response_model=CompraPaginatedResponse)
async def get_compras_pendientes_autorizacion(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Compras por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraPaginatedResponse:
    """
    Obtener compras pendientes de autorización (estado VALIDADO)

    Útil para supervisores que deben autorizar compras validadas.
    """
    return await compra_use_case.get_compras_por_estado(EstadoCompraEnum.VALIDADO, page, limit, sucursal_id)


# ========================
# ENDPOINTS DE REPORTES Y ESTADÍSTICAS
# ========================

@router.get("/estadisticas/periodo", response_model=CompraEstadisticas)
async def get_estadisticas_compras(
    fecha_desde: date = Query(..., description="Fecha inicio del período"),
    fecha_hasta: date = Query(..., description="Fecha fin del período"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraEstadisticas:
    """
    Obtener estadísticas de compras para un período específico

    Incluye:
    - Total de compras realizadas
    - Monto total en compras
    - Promedio por compra
    - Período de consulta

    Útil para reportes gerenciales y dashboards.
    """
    return await compra_use_case.get_estadisticas_compras(fecha_desde, fecha_hasta, sucursal_id)


# ========================
# ENDPOINTS DE DETALLES DE COMPRA
# ========================

@router.post("/{compra_id}/detalles", response_model=DetalleCompraResponse, status_code=status.HTTP_201_CREATED)
async def agregar_detalle(
    detalle_data: DetalleCompraCreate,
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> DetalleCompraResponse:
    """
    Agregar un detalle/item a una compra

    Validaciones automáticas:
    - Compra debe estar en estado CREADO
    - Producto debe existir y estar activo
    - Si no se especifica precio_unitario, toma el precio de compra del producto
    - Cálculo automático de descuentos, impuestos y totales
    - Recálculo automático de totales de la compra

    Al agregar un detalle:
    - Se valida producto disponible
    - Se heredan configuraciones de impuesto de la compra
    - Se recalculan todos los totales automáticamente
    """
    return await compra_use_case.agregar_detalle(compra_id, detalle_data)


@router.get("/{compra_id}/detalles", response_model=List[DetalleCompraResponse])
async def get_detalles_compra(
    compra_id: int = Path(..., gt=0, description="ID de la compra"),
    detalle_use_case: DetalleCompraUseCase = Depends(get_detalle_compra_use_case),
) -> List[DetalleCompraResponse]:
    """
    Obtener todos los detalles de una compra específica

    Devuelve la lista completa de items/productos de la compra
    con todos los cálculos de precios, descuentos e impuestos.
    """
    return await detalle_use_case.get_detalles_by_compra(compra_id)


@router.get("/detalles/{detalle_id}", response_model=DetalleCompraResponse)
async def get_detalle(
    detalle_id: int = Path(..., gt=0, description="ID del detalle"),
    detalle_use_case: DetalleCompraUseCase = Depends(get_detalle_compra_use_case),
) -> DetalleCompraResponse:
    """
    Obtener un detalle específico por ID

    Útil para consultas puntuales de items específicos.
    """
    return await detalle_use_case.get_detalle_by_id(detalle_id)


@router.put("/detalles/{detalle_id}", response_model=DetalleCompraResponse)
async def actualizar_detalle(
    detalle_data: DetalleCompraUpdate,
    detalle_id: int = Path(..., gt=0, description="ID del detalle"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> DetalleCompraResponse:
    """
    Actualizar un detalle de compra existente

    Validaciones automáticas:
    - La compra debe estar en estado CREADO
    - Recálculo automático de totales del item
    - Recálculo automático de totales de la compra

    Campos modificables:
    - cantidad: Nueva cantidad del producto
    - precio_unitario: Nuevo precio unitario
    - porcentaje_descuento: Nuevo descuento específico del item
    - porcentaje_impuesto: Nuevo impuesto específico del item
    """
    return await compra_use_case.actualizar_detalle(detalle_id, detalle_data)


@router.delete("/detalles/{detalle_id}", response_model=CompraOperationResult)
async def eliminar_detalle(
    detalle_id: int = Path(..., gt=0, description="ID del detalle"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraOperationResult:
    """
    Eliminar un detalle de compra

    Validaciones automáticas:
    - La compra debe estar en estado CREADO
    - Recálculo automático de totales de la compra

    El detalle se elimina permanentemente de la base de datos.
    """
    return await compra_use_case.eliminar_detalle(detalle_id)


# ========================
# ENDPOINTS ADICIONALES DE UTILIDAD
# ========================

@router.get("/tipos/estados", response_model=List[str])
async def get_estados_disponibles() -> List[str]:
    """
    Obtener lista de todos los estados disponibles para compras

    Útil para formularios y filtros en frontend.
    """
    return [estado.value for estado in EstadoCompraEnum]


@router.get("/tipos/tipos-compra", response_model=List[str])
async def get_tipos_compra_disponibles() -> List[str]:
    """
    Obtener lista de todos los tipos de compra disponibles

    Útil para formularios y filtros en frontend.
    """
    return [tipo.value for tipo in TipoCompraEnum]


@router.get("/online/pendientes", response_model=CompraPaginatedResponse)
async def get_compras_online_pendientes(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Compras por página"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
) -> CompraPaginatedResponse:
    """
    Obtener compras en línea pendientes de validación/autorización

    Filtra automáticamente por:
    - Origen: ONLINE
    - Estados: CREADO, VALIDADO (pendientes de procesar)
    """
    from decimal import Decimal

    params = CompraListParams(
        page=page,
        limit=limit,
        sucursal_id=sucursal_id,
        sort_by="fecha_compra",
        order="desc"
    )
    return await compra_use_case.get_compras_paginated(params)


# ========================
# ENDPOINTS DE EXPORTACIÓN
# ========================

@router.get("/{compra_id}/pdf")
async def generate_compra_pdf(
    compra_id: int = Path(..., description="ID de la compra"),
    compra_use_case: CompraUseCase = Depends(get_compra_use_case),
    db: AsyncSession = Depends(get_database),
) -> Response:
    """
    Generar PDF profesional de una compra con todos sus detalles

    Genera un documento PDF completamente formateado que incluye:
    - Información de la empresa
    - Datos completos de la compra
    - Tabla de productos con precios y descuentos
    - Resumen de totales
    - Estado de la compra con color

    El PDF se puede descargar directamente desde el navegador.
    """
    try:
        # Obtener compra completa con detalles
        compra_completa = await compra_use_case.get_compra_with_detalles(compra_id)

        if not compra_completa:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Compra con ID {compra_id} no encontrada"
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
        pdf_bytes = await pdf_service.generate_compra_pdf(
            compra=compra_completa.compra,
            detalles=compra_completa.detalles,
            proveedor_nombre=getattr(compra_completa.compra, "proveedor_nombre", None),
            comprador_nombre=getattr(compra_completa.compra, "comprador_nombre", None),
            sucursal_nombre=getattr(compra_completa.compra, "sucursal_nombre", None),
            caja_nombre=getattr(compra_completa.compra, "caja_nombre", None),
            config=config
        )

        # Crear nombre del archivo
        numero_compra = compra_completa.compra.numero_compra or str(compra_id)
        filename = f"compra_{numero_compra}.pdf"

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
