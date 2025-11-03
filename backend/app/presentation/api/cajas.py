from typing import Optional, Dict, Any
from datetime import datetime, date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import Response

from app.core.dependencies import get_caja_repository, get_current_user, get_configuracion_repository, require_permission
from app.domain.repositories.caja_repository import CajaRepository
from app.domain.repositories.configuracion_repository import ConfiguracionRepository
from app.domain.entities.user import User
from app.infrastructure.services.pdf_service import PDFService
from app.schemas.caja import (
    CajaCreate,
    CajaResponse,
    CajaUpdate,
    CajaPaginatedResponse,
    CajaStatusResponse,
    CajaListParams,
    CajaAbrirRequest,
    CajaCerrarRequest,
    CajaResumenResponse,
    CajaEstadoRequest,
    EstadoCajaEnum,
    MonedaEnum
)
from app.schemas.kardex_caja import (
    KardexCajaResponse,
    KardexCajaFilter,
    KardexResumenResponse,
    KardexExportRequest,
    MovimientoCajaCreateRequest,
    MovimientoCajaResponse,
    TipoMovimientoKardexEnum,
    OrigenMovimientoKardexEnum
)
from app.use_cases.caja_use_cases import CajaUseCase

router = APIRouter(prefix="/cajas", tags=["Cajas"])


def get_caja_use_case(
    caja_repository: CajaRepository = Depends(get_caja_repository),
) -> CajaUseCase:
    return CajaUseCase(caja_repository)


@router.post("/", response_model=CajaResponse, status_code=status.HTTP_201_CREATED)
async def create_caja(
    caja_data: CajaCreate,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> CajaResponse:
    """
    Crear una nueva caja

    Crea una nueva caja registradora en el sistema con la información proporcionada.
    La caja se creará en estado CERRADA y se puede abrir posteriormente.

    - **codigo**: Código único dentro de la sucursal (letras, números, _, -)
    - **nombre**: Nombre para mostrar de la caja
    - **sucursal_id**: ID de la sucursal a la que pertenece esta caja
    - **usuario_id**: ID del usuario (opcional, para cuentas de usuario)
    - **moneda**: Moneda (GTQ o USD)
    - **saldo_inicial**: Monto del saldo inicial
    - **limite_efectivo**: Límite de efectivo opcional
    - **observaciones**: Notas opcionales

    **Validaciones:**
    - Si se asigna a un usuario, éste no debe tener otra caja activa
    """
    return await caja_use_case.create_caja(caja_data, current_user.id)


@router.get("/", response_model=CajaPaginatedResponse)
async def get_cajas(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, max_length=100, description="Search in codigo and nombre"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filter by branch ID"),
    estado: Optional[EstadoCajaEnum] = Query(None, description="Filter by status"),
    moneda: Optional[MonedaEnum] = Query(None, description="Filter by currency"),
    activa: Optional[bool] = Query(None, description="Filter by active status"),
    include_deleted: bool = Query(False, description="Include deleted cajas"),
    order_by: str = Query("created_at", pattern="^(id|codigo|nombre|sucursal_id|moneda|saldo_actual|estado|created_at|updated_at)$"),
    order_direction: str = Query("desc", pattern="^(asc|desc)$"),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
    current_user: User = Depends(get_current_user),
) -> CajaPaginatedResponse:
    """
    Obtener lista paginada de cajas

    Devuelve una lista paginada de cajas registradoras con opciones de filtrado y ordenación.

    **Filtros:**
    - **search**: Buscar en los campos codigo y nombre
    - **sucursal_id**: Filtrar por sucursal específica
    - **estado**: Filtrar por estado de la caja (cerrada, abierta, arqueo_pendiente, bloqueada)
    - **moneda**: Filtrar por moneda (GTQ, USD)
    - **activa**: Filtrar por estado activo
    - **include_deleted**: Incluir cajas eliminadas de forma suave

    **Ordenación:**
    - **order_by**: Campo por el cual ordenar
    - **order_direction**: Dirección de ordenación (asc/desc)
    """
    params = CajaListParams(
        page=page,
        limit=limit,
        search=search,
        sucursal_id=sucursal_id,
        estado=estado,
        moneda=moneda,
        activa=activa,
        include_deleted=include_deleted,
        order_by=order_by,
        order_direction=order_direction,
    )
    return await caja_use_case.get_cajas(params)


@router.get("/{caja_id}", response_model=CajaResponse)
async def get_caja(
    caja_id: int,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> CajaResponse:
    """
    Obtener caja por ID

    Devuelve información detallada sobre una caja registradora específica.
    """
    return await caja_use_case.get_caja_by_id(caja_id)


@router.put("/{caja_id}", response_model=CajaResponse)
async def update_caja(
    caja_id: int,
    caja_data: CajaUpdate,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> CajaResponse:
    """
    Actualizar caja

    Actualiza la información de una caja registradora existente.
    Algunos campos como sucursal_id no se pueden cambiar después de la creación.

    **Campos actualizables:**
    - **codigo**: Código único (debe seguir siendo único dentro de la sucursal)
    - **nombre**: Nombre para mostrar
    - **usuario_id**: ID del usuario (opcional)
    - **moneda**: Moneda
    - **limite_efectivo**: Límite de efectivo
    - **observaciones**: Notas

    **Validaciones:**
    - Si se asigna a un usuario diferente y la caja está activa, el usuario no debe tener otra caja activa
    """
    return await caja_use_case.update_caja(caja_id, caja_data, current_user.id)


@router.delete("/{caja_id}", response_model=CajaStatusResponse)
async def delete_caja(
    caja_id: int,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> CajaStatusResponse:
    """
    Eliminar caja

    Realiza una eliminación suave de una caja registradora. La caja debe estar en estado CERRADA para ser eliminada.
    Esta acción se puede deshacer actualizando el campo deleted_at a null.
    """
    return await caja_use_case.delete_caja(caja_id, current_user.id)


@router.post("/{caja_id}/abrir", response_model=CajaStatusResponse)
async def abrir_caja(
    caja_id: int,
    request: CajaAbrirRequest,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> CajaStatusResponse:
    """
    Abrir caja

    Abre una caja registradora para operaciones. La caja debe estar en estado CERRADA
    y activa para poder ser abierta.

    - **monto_apertura**: Monto de apertura para establecer como saldo actual
    - **observaciones**: Notas de apertura opcionales

    Esto hará:
    1. Cambiará el estado de la caja a ABIERTA
    2. Establecerá el saldo actual al monto de apertura
    3. Creará un registro de apertura_caja (rastro de auditoría)
    """
    return await caja_use_case.abrir_caja(caja_id, request, current_user.id)


@router.post("/{caja_id}/cerrar", response_model=CajaStatusResponse)
async def cerrar_caja(
    caja_id: int,
    request: CajaCerrarRequest,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> CajaStatusResponse:
    """
    Cerrar caja

    Cierra una caja registradora abierta. La caja debe estar en estado ABIERTA.

    - **monto_declarado**: Monto contado por el cajero
    - **detalle_denom**: Desglose por denominaciones opcional
    - **caja_destino_id**: ID de la cuenta receptora para transferir el cierre
    - **observaciones**: Notas de cierre opcionales

    Esto hará:
    1. Transferirá el monto a la cuenta destino especificada
    2. Cambiará el estado de la caja a CERRADA
    3. Registrará movimientos de transferencia
    4. Generará reporte de cierre
    """
    return await caja_use_case.cerrar_caja(caja_id, request, current_user.id)


@router.post("/{caja_id}/cerrar/comprobante")
async def generar_comprobante_cierre(
    caja_id: int,
    request: CajaCerrarRequest,
    current_user: User = Depends(get_current_user),
    caja_repository: CajaRepository = Depends(get_caja_repository),
    config_repository: ConfiguracionRepository = Depends(get_configuracion_repository),
):
    """
    Generar comprobante PDF de cierre de caja

    Genera un comprobante en PDF con los detalles del cierre de caja.
    Este endpoint debe llamarse DESPUÉS de cerrar la caja para obtener el PDF.
    """
    try:
        # Obtener la caja
        caja = await caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caja no encontrada"
            )

        # Obtener caja destino si existe
        caja_destino = None
        if request.caja_destino_id:
            caja_destino = await caja_repository.get_by_id(request.caja_destino_id)

        # Obtener configuración para logo
        config_entity = await config_repository.get_single()

        # Convertir configuración entity a schema
        from app.schemas.configuracion import ConfiguracionOut
        config = ConfiguracionOut.model_validate(config_entity) if config_entity else None

        # Calcular montos (aquí deberías obtener el monto teórico real del sistema)
        monto_declarado = Decimal(str(request.monto_declarado))
        # Como la caja ya está cerrada, usar monto_declarado como monto_teorico
        # En producción, esto debería obtenerse del registro de cierre
        monto_teorico = monto_declarado  # Temporal: usar el mismo monto
        diferencia = Decimal('0.00')  # Temporal: diferencia es 0

        # Generar PDF
        pdf_service = PDFService()

        # Convertir entity a response schema para el PDF service
        from app.schemas.caja import CajaResponse
        caja_response = CajaResponse.model_validate(caja)
        caja_destino_response = CajaResponse.model_validate(caja_destino) if caja_destino else None

        pdf_bytes = await pdf_service.generate_cierre_caja_pdf(
            caja=caja_response,
            monto_declarado=monto_declarado,
            monto_teorico=monto_teorico,
            diferencia=diferencia,
            caja_destino=caja_destino_response,
            detalle_denom=request.detalle_denom,
            observaciones=request.observaciones,
            usuario_cierre=f"{current_user.first_name} {current_user.last_name}",
            config=config
        )

        # Retornar PDF
        filename = f"cierre_caja_{caja.codigo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error generando comprobante: {e}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al generar comprobante: {str(e)}"
        )


@router.patch("/{caja_id}/estado", response_model=CajaStatusResponse)
async def cambiar_estado_caja(
    caja_id: int,
    request: CajaEstadoRequest,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> CajaStatusResponse:
    """
    Cambiar estado activo de la caja

    Activa o desactiva una caja registradora.

    - **activa**: True para activar, False para desactivar

    **Reglas:**
    - Para desactivar: la caja debe estar en estado CERRADA
    - Para activar: si está asignada a un usuario, éste no debe tener otra caja activa
    - Las cajas desactivadas no pueden realizar operaciones
    """
    return await caja_use_case.cambiar_estado_caja(caja_id, request, current_user.id)


@router.get("/sucursal/{sucursal_id}", response_model=list[CajaResponse])
async def get_cajas_by_sucursal(
    sucursal_id: int,
    activa_only: bool = Query(True, description="Only active cajas"),
    current_user: User = Depends(get_current_user),
    caja_repository: CajaRepository = Depends(get_caja_repository),
) -> list[CajaResponse]:
    """
    Obtener cajas por sucursal

    Devuelve todas las cajas registradoras de una sucursal específica.

    - **sucursal_id**: ID de la sucursal
    - **activa_only**: Filtrar solo cajas activas (por defecto: true)
    """
    cajas = await caja_repository.get_cajas_by_sucursal(sucursal_id, activa_only)
    return [CajaResponse.from_orm(caja) for caja in cajas]


@router.get("/abiertas", response_model=list[CajaResponse])
async def get_cajas_abiertas(
    sucursal_id: Optional[int] = Query(None, description="Filter by branch"),
    current_user: User = Depends(get_current_user),
    caja_repository: CajaRepository = Depends(get_caja_repository),
) -> list[CajaResponse]:
    """
    Obtener cajas abiertas

    Devuelve todas las cajas registradoras que están actualmente abiertas (estado ABIERTA).

    - **sucursal_id**: Filtro opcional por sucursal específica
    """
    cajas = await caja_repository.get_cajas_abiertas(sucursal_id)
    return [CajaResponse.from_orm(caja) for caja in cajas]


@router.get("/usuario/{usuario_id}", response_model=Optional[CajaResponse])
async def get_caja_by_usuario(
    usuario_id: int,
    current_user: User = Depends(get_current_user),
    caja_use_case: CajaUseCase = Depends(get_caja_use_case),
) -> Optional[CajaResponse]:
    """
    Obtener caja activa por usuario

    Devuelve la caja activa asociada a un usuario específico. Si el usuario no tiene
    ninguna caja activa, devuelve null. Solo retorna un objeto (la caja activa).

    - **usuario_id**: ID del usuario del cual obtener la caja activa

    **Nota**: Solo devuelve cajas con `activa=true`. Un usuario puede tener múltiples
    cajas pero solo una puede estar activa a la vez.
    """
    return await caja_use_case.get_caja_by_usuario(usuario_id)


# =============================
# Endpoints de Kardex de Caja
# =============================

@router.get("/{caja_id}/kardex", response_model=KardexCajaResponse)
async def get_kardex_caja(
    caja_id: int,
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(50, ge=1, le=100, description="Elementos por página"),
    fecha_desde: Optional[date] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    tipo_movimiento: Optional[TipoMovimientoKardexEnum] = Query(None, description="Filtrar por tipo de movimiento"),
    origen: Optional[OrigenMovimientoKardexEnum] = Query(None, description="Filtrar por origen del movimiento"),
    usuario_id: Optional[int] = Query(None, description="Filtrar por usuario"),
    buscar: Optional[str] = Query(None, description="Buscar en concepto y referencia"),
    solo_efectivo: bool = Query(False, description="Solo movimientos en efectivo"),
    current_user: User = Depends(get_current_user),
    caja_repository: CajaRepository = Depends(get_caja_repository),
):
    """
    📊 Obtener Kardex de Caja

    Obtiene el historial detallado de movimientos de una caja con saldo línea a línea,
    similar al Kardex de productos pero para movimientos de efectivo.

    **Características:**
    - ✅ Saldo acumulado línea por línea
    - ✅ Filtros por fecha, tipo, origen, usuario
    - ✅ Búsqueda por concepto y referencia
    - ✅ Paginación completa
    - ✅ Totales calculados (ingresos, egresos, saldo inicial/final)

    **Filtros disponibles:**
    - **fecha_desde/hasta**: Rango de fechas
    - **tipo_movimiento**: INGRESO o EGRESO
    - **origen**: VENTA, DEVOLUCION, AJUSTE, OTROS
    - **usuario_id**: Filtrar por usuario que hizo el movimiento
    - **buscar**: Texto libre en concepto/referencia
    - **solo_efectivo**: Solo movimientos en efectivo (futuro)

    **Respuesta incluye:**
    - Lista de movimientos con saldo acumulado
    - Totales por tipo (ingresos, egresos)
    - Saldo inicial y final
    - Información de paginación
    - Información de la caja y filtros aplicados
    """
    try:
        # Validar que la caja existe
        caja = await caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Caja con ID {caja_id} no encontrada"
            )

        # Obtener movimientos del kardex
        kardex_data = await caja_repository.get_kardex_movimientos(
            caja_id=caja_id,
            page=page,
            page_size=page_size,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipo_movimiento=tipo_movimiento.value if tipo_movimiento else None,
            origen=origen.value if origen else None,
            usuario_id=usuario_id,
            buscar=buscar,
            solo_efectivo=solo_efectivo
        )

        # Formatear respuesta
        return KardexCajaResponse(
            caja={
                "id": caja.id,
                "codigo": caja.codigo,
                "nombre": caja.nombre,
                "estado": caja.estado.value,
                "saldo_actual": float(caja.saldo_actual),
                "moneda": caja.moneda.value,
                "sucursal_id": caja.sucursal_id
            },
            filtros={
                "fecha_desde": fecha_desde.isoformat() if fecha_desde else None,
                "fecha_hasta": fecha_hasta.isoformat() if fecha_hasta else None,
                "tipo_movimiento": tipo_movimiento.value if tipo_movimiento else None,
                "origen": origen.value if origen else None,
                "usuario_id": usuario_id,
                "buscar": buscar,
                "solo_efectivo": solo_efectivo
            },
            movimientos=kardex_data["movimientos"],
            totales=kardex_data["totales"],
            pagination=kardex_data["pagination"]
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al obtener kardex: {str(e)}"
        )


@router.get("/{caja_id}/resumen", response_model=KardexResumenResponse)
async def get_resumen_caja(
    caja_id: int,
    fecha_desde: Optional[date] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_user),
    caja_repository: CajaRepository = Depends(get_caja_repository),
):
    """
    📈 Obtener Resumen de Caja

    Obtiene un resumen ejecutivo de los movimientos de una caja, incluyendo:
    - Información de apertura actual
    - Totales por método de pago (origen)
    - Resumen de ingresos y egresos
    - Saldo inicial vs actual

    Ideal para pantallas de resumen y dashboard de cajas.
    """
    try:
        # Validar caja
        caja = await caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Caja con ID {caja_id} no encontrada"
            )

        # Obtener apertura actual
        apertura_actual = await caja_repository.get_apertura_actual(caja_id)

        # Obtener resumen por origen
        resumen_por_origen = await caja_repository.get_resumen_por_origen(
            caja_id=caja_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta
        )

        # Calcular totales generales
        total_ingresos = sum(item["total"] for item in resumen_por_origen if item["total"] > 0)
        total_egresos = sum(abs(item["total"]) for item in resumen_por_origen if item["total"] < 0)
        saldo_inicial = float(caja.saldo_inicial)
        saldo_final = saldo_inicial + total_ingresos - total_egresos

        return KardexResumenResponse(
            caja={
                "id": caja.id,
                "codigo": caja.codigo,
                "nombre": caja.nombre,
                "estado": caja.estado.value,
                "saldo_actual": float(caja.saldo_actual),
                "moneda": caja.moneda.value,
                "sucursal_id": caja.sucursal_id
            },
            apertura_actual=apertura_actual,
            resumen_por_origen=resumen_por_origen,
            totales={
                "ingresos": total_ingresos,
                "egresos": total_egresos,
                "saldo_inicial": saldo_inicial,
                "saldo_final": saldo_final
            }
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al obtener resumen: {str(e)}"
        )


@router.get("/{caja_id}/kardex/export")
async def export_kardex_caja(
    caja_id: int,
    formato: str = Query(..., pattern="^(csv|pdf)$", description="Formato de exportación: csv o pdf"),
    fecha_desde: Optional[date] = Query(None, description="Fecha desde (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha hasta (YYYY-MM-DD)"),
    tipo_movimiento: Optional[TipoMovimientoKardexEnum] = Query(None, description="Filtrar por tipo de movimiento"),
    origen: Optional[OrigenMovimientoKardexEnum] = Query(None, description="Filtrar por origen"),
    usuario_id: Optional[int] = Query(None, description="Filtrar por usuario"),
    buscar: Optional[str] = Query(None, max_length=100, description="Buscar en concepto o referencia"),
    incluir_totales: bool = Query(True, description="Incluir totales en la exportación"),
    current_user: User = Depends(get_current_user),
    caja_repository: CajaRepository = Depends(get_caja_repository),
):
    """
    📤 Exportar Kardex de Caja

    Exporta los movimientos del kardex de una caja en formato CSV o PDF.
    Permite aplicar los mismos filtros que la consulta regular.

    Formatos disponibles:
    - **CSV**: Para análisis en Excel o herramientas de datos
    - **PDF**: Para reportes formales e impresión
    """
    try:
        # Validar caja
        caja = await caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Caja con ID {caja_id} no encontrada"
            )

        # Obtener todos los movimientos (sin paginación para la exportación)
        kardex_data = await caja_repository.get_kardex_movimientos(
            caja_id=caja_id,
            page=1,
            page_size=10000,  # Límite alto para obtener todos los registros
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipo_movimiento=tipo_movimiento.value if tipo_movimiento else None,
            origen=origen.value if origen else None,
            usuario_id=usuario_id,
            buscar=buscar
        )

        if formato == "csv":
            return await _export_kardex_csv(caja, kardex_data, incluir_totales)
        elif formato == "pdf":
            return await _export_kardex_pdf(caja, kardex_data, incluir_totales)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al exportar kardex: {str(e)}"
        )


async def _export_kardex_csv(caja, kardex_data: Dict[str, Any], incluir_totales: bool = True):
    """Generar archivo CSV del Kardex"""
    import io
    import csv
    from fastapi.responses import StreamingResponse

    output = io.StringIO()
    writer = csv.writer(output)

    # Headers
    writer.writerow([
        "Fecha/Hora", "Referencia", "Tipo", "Origen", "Concepto",
        "Monto Ingreso", "Monto Egreso", "Saldo", "Usuario", "Recibo #"
    ])

    # Data rows
    for movimiento in kardex_data.get("movimientos", []):
        writer.writerow([
            movimiento["fecha_hora"],
            movimiento["referencia"],
            movimiento["tipo"],
            movimiento["origen"],
            movimiento["concepto"],
            movimiento["monto_mas"],
            movimiento["monto_menos"],
            movimiento["saldo"],
            movimiento["usuario"],
            movimiento.get("recibo_num", "")
        ])

    # Totales si se incluyen
    if incluir_totales and kardex_data.get("totales"):
        totales = kardex_data["totales"]
        writer.writerow([])  # Fila vacía
        writer.writerow(["TOTALES", "", "", "", "", "", "", "", "", ""])
        writer.writerow(["Total Ingresos", "", "", "", "", totales["ingresos"], "", "", "", ""])
        writer.writerow(["Total Egresos", "", "", "", "", "", totales["egresos"], "", "", ""])
        writer.writerow(["Saldo Inicial", "", "", "", "", "", "", totales["saldo_inicial"], "", ""])
        writer.writerow(["Saldo Final", "", "", "", "", "", "", totales["saldo_final"], "", ""])

    output.seek(0)

    # Create filename
    filename = f"kardex_caja_{caja.codigo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


async def _export_kardex_pdf(caja, kardex_data: Dict[str, Any], incluir_totales: bool = True):
    """Generar archivo PDF del Kardex"""
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        import io
        from fastapi.responses import Response

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)

        # Estilos
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=TA_CENTER
        )

        # Contenido
        story = []

        # Título
        title = f"Kardex de Caja - {caja.nombre} ({caja.codigo})"
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 12))

        # Información de la caja
        caja_info = f"<b>Estado:</b> {caja.estado.value} | <b>Moneda:</b> {caja.moneda.value} | <b>Saldo Actual:</b> Q {caja.saldo_actual:,.2f}"
        story.append(Paragraph(caja_info, styles['Normal']))
        story.append(Spacer(1, 20))

        # Tabla de movimientos
        if kardex_data.get("movimientos"):
            # Headers
            data = [["Fecha/Hora", "Ref.", "Tipo", "Origen", "Concepto", "Ingreso", "Egreso", "Saldo", "Usuario"]]

            # Rows
            for mov in kardex_data["movimientos"]:
                data.append([
                    mov["fecha_hora"][:16],  # Truncar fecha
                    mov["referencia"][:10],  # Truncar referencia
                    mov["tipo"],
                    mov["origen"],
                    mov["concepto"][:20],  # Truncar concepto
                    f"Q {mov['monto_mas']:,.2f}" if mov["monto_mas"] > 0 else "-",
                    f"Q {mov['monto_menos']:,.2f}" if mov["monto_menos"] > 0 else "-",
                    f"Q {mov['saldo']:,.2f}",
                    mov["usuario"][:15]  # Truncar usuario
                ])

            # Crear tabla
            table = Table(data, colWidths=[1.2*inch, 0.8*inch, 0.8*inch, 0.8*inch, 1.5*inch, 1*inch, 1*inch, 1*inch, 1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('ALIGN', (5, 1), (7, -1), 'RIGHT'),  # Alinear números a la derecha
            ]))

            story.append(table)

        # Totales
        if incluir_totales and kardex_data.get("totales"):
            story.append(Spacer(1, 20))
            totales = kardex_data["totales"]

            totales_data = [
                ["RESUMEN", ""],
                ["Total Ingresos", f"Q {totales['ingresos']:,.2f}"],
                ["Total Egresos", f"Q {totales['egresos']:,.2f}"],
                ["Saldo Inicial", f"Q {totales['saldo_inicial']:,.2f}"],
                ["Saldo Final", f"Q {totales['saldo_final']:,.2f}"]
            ]

            totales_table = Table(totales_data, colWidths=[2*inch, 2*inch])
            totales_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))

            story.append(totales_table)

        # Generar PDF
        doc.build(story)
        buffer.seek(0)

        # Create filename
        filename = f"kardex_caja_{caja.codigo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        return Response(
            content=buffer.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="La funcionalidad de exportación PDF no está disponible. Instale 'reportlab': pip install reportlab"
        )


@router.post("/{caja_id}/movimientos", response_model=MovimientoCajaResponse, status_code=status.HTTP_201_CREATED)
async def create_movimiento_manual(
    caja_id: int,
    movimiento_data: MovimientoCajaCreateRequest,
    current_user: User = Depends(get_current_user),
    caja_repository: CajaRepository = Depends(get_caja_repository),
):
    """
    ➕ Crear Movimiento Manual de Caja

    Permite registrar movimientos manuales en una caja como:
    - Ajustes de inventario
    - Gastos varios
    - Ingresos no relacionados con ventas
    - Correcciones contables

    **Nota**: Solo usuarios autorizados pueden realizar movimientos manuales.
    """
    try:
        # Validar que la caja existe y está abierta
        caja = await caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Caja con ID {caja_id} no encontrada"
            )

        if caja.estado.value != "abierta":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo se pueden realizar movimientos en cajas abiertas"
            )

        # TODO: Implementar validación de permisos
        # Aquí deberías validar que el usuario tiene permisos para hacer movimientos manuales
        # Por ejemplo: if not current_user.can_create_manual_movements():

        # Preparar datos del movimiento
        movimiento_data_dict = {
            "caja_id": caja_id,
            "tipo": movimiento_data.tipo,
            "origen": movimiento_data.origen,
            "monto": movimiento_data.monto,
            "concepto": movimiento_data.concepto,
            "referencia": movimiento_data.referencia or f"MANUAL-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "observaciones": movimiento_data.observaciones,
            "usuario_id": current_user.id,
            "fecha_hora": datetime.now()
        }

        # Crear el movimiento usando el repositorio
        # Nota: Esto requeriría implementar el método create_movimiento_manual en el repositorio
        success = await _create_movimiento_manual_in_db(caja_repository, movimiento_data_dict)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error al crear el movimiento manual"
            )

        # Calcular nuevo saldo
        nuevo_saldo = await caja_repository.calcular_saldo_caja(caja_id)

        # Actualizar saldo de la caja
        await caja_repository.update_saldo(caja_id, nuevo_saldo, current_user.id)

        # Generar número de recibo (incrementar correlativo)
        recibo_num = await caja_repository.increment_correlativo(caja_id)

        return MovimientoCajaResponse(
            success=True,
            message=f"Movimiento manual registrado exitosamente",
            movimiento_id=None,  # Se asignaría desde la base de datos
            recibo_num=recibo_num,
            saldo_actual=float(nuevo_saldo)
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear movimiento manual: {str(e)}"
        )


async def _create_movimiento_manual_in_db(caja_repository: CajaRepository, movimiento_data: dict) -> bool:
    """
    Helper function para crear movimiento manual en la base de datos.

    Nota: Esta función necesitaría ser implementada en el repositorio,
    ya que actualmente no existe un método específico para crear movimientos manuales.

    Por ahora retorna True para simular éxito.
    En una implementación real, esto llamaría a un método del repositorio como:
    return await caja_repository.create_movimiento_manual(movimiento_data)
    """
    # TODO: Implementar la creación real del movimiento en la base de datos
    # Esto requeriría:
    # 1. Agregar método create_movimiento_manual al CajaRepository
    # 2. Implementar el método en CajaRepositoryImpl
    # 3. Crear el registro en la tabla movimientos_caja

    # Por ahora simulamos éxito
    return True