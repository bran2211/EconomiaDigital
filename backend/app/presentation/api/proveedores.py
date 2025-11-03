from decimal import Decimal
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, Path

from app.core.dependencies import get_proveedor_use_case
from app.schemas.proveedor import (
    ProveedorCreate,
    ProveedorUpdate,
    ProveedorResponse,
    ProveedorListResponse,
    ProveedorPaginatedResponse,
    ProveedorListParams,
    ProveedorStatusResponse,
    ProveedorCreditoRequest,
    ProveedorEstadoCuentaResponse,
    ProveedorContactoCreate,
    ProveedorContactoUpdate,
    ProveedorContactoResponse,
    ProveedorDireccionCreate,
    ProveedorDireccionUpdate,
    ProveedorDireccionResponse,
    ProveedorBancoCreate,
    ProveedorBancoUpdate,
    ProveedorBancoResponse,
    ProveedorSucursalLink,
    ProveedorImportRequest,
    ProveedorImportResponse,
    ProveedorStatsResponse,
    CategoriaProveedorEnum,
    TerminoPagoEnum,
    TipoPersonaEnum
)
from app.use_cases.proveedor_use_cases import ProveedorUseCase

router = APIRouter(prefix="/proveedores", tags=["Proveedores"])


# ========================
# ENDPOINTS PRINCIPALES CRUD
# ========================

@router.post("/", response_model=ProveedorResponse, status_code=status.HTTP_201_CREATED)
async def create_proveedor(
    proveedor_data: ProveedorCreate,
    created_by: Optional[int] = Query(None, description="ID del usuario que crea el proveedor"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorResponse:
    """
    Crear un nuevo proveedor
    
    Validaciones automáticas:
    - NIT único y formato válido para Guatemala
    - Email único
    - Teléfono formato guatemalteco válido
    - Reglas de crédito y tipo de persona
    - Contacto principal único por proveedor
    
    **Campos requeridos:**
    - nombre_legal: Razón social (mín. 3 caracteres)
    - nit: NIT guatemalteco válido o CF
    - email: Email único del proveedor
    - telefono: Teléfono guatemalteco (+502XXXXXXXX)
    - categoria: Categoría del proveedor
    
    **Reglas de negocio:**
    - Si tipo_persona = consumidor_final_excepcional → termino_pago = contado y sin crédito
    - Si credito_habilitado = true → termino_pago = credito y campos de crédito requeridos
    - Solo un contacto principal por proveedor
    """
    return await proveedor_use_case.create_proveedor(proveedor_data, created_by)


@router.get("/", response_model=ProveedorPaginatedResponse)
async def get_proveedores(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Proveedores por página"),
    search: Optional[str] = Query(None, max_length=200, description="Buscar en código, nombre, NIT, email"),
    activo: Optional[bool] = Query(None, description="Filtrar por estado activo/inactivo"),
    bloqueado: Optional[bool] = Query(None, description="Filtrar por estado bloqueado/desbloqueado"),
    categoria: Optional[CategoriaProveedorEnum] = Query(None, description="Filtrar por categoría"),
    termino_pago: Optional[TerminoPagoEnum] = Query(None, description="Filtrar por término de pago"),
    credito_habilitado: Optional[bool] = Query(None, description="Filtrar por crédito habilitado/deshabilitado"),
    tipo_persona: Optional[TipoPersonaEnum] = Query(None, description="Filtrar por tipo de persona"),
    dias_credito_min: Optional[int] = Query(None, ge=0, description="Días de crédito mínimos"),
    dias_credito_max: Optional[int] = Query(None, le=120, description="Días de crédito máximos"),
    limite_credito_min: Optional[Decimal] = Query(None, ge=0, description="Límite de crédito mínimo"),
    limite_credito_max: Optional[Decimal] = Query(None, ge=0, description="Límite de crédito máximo"),
    rating_min: Optional[int] = Query(None, ge=1, le=5, description="Rating mínimo"),
    rating_max: Optional[int] = Query(None, ge=1, le=5, description="Rating máximo"),
    sucursal_id: Optional[int] = Query(None, gt=0, description="Filtrar por sucursal"),
    pais: Optional[str] = Query(None, max_length=100, description="Filtrar por país"),
    departamento: Optional[str] = Query(None, max_length=100, description="Filtrar por departamento"),
    sort_by: str = Query("nombre_legal", description="Campo de ordenamiento"),
    sort_order: str = Query("asc", regex="^(asc|desc)$", description="Dirección del ordenamiento"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorPaginatedResponse:
    """
    Obtener proveedores paginados con filtros opcionales
    
    **Búsqueda de texto:** busca en código, nombre_legal, nombre_comercial, NIT, email, teléfono
    
    **Filtros disponibles:**
    - Estado: activo, bloqueado
    - Clasificación: categoria, tipo_persona, termino_pago
    - Crédito: credito_habilitado, rangos de días y límite
    - Calidad: rangos de rating
    - Ubicación: sucursal, país, departamento
    
    **Ordenamiento:**
    - sort_by: nombre_legal, codigo, rating, saldo_actual, created_at
    - sort_order: asc, desc
    """
    params = ProveedorListParams(
        page=page,
        limit=limit,
        search=search,
        activo=activo,
        bloqueado=bloqueado,
        categoria=categoria,
        termino_pago=termino_pago,
        credito_habilitado=credito_habilitado,
        tipo_persona=tipo_persona,
        dias_credito_min=dias_credito_min,
        dias_credito_max=dias_credito_max,
        limite_credito_min=limite_credito_min,
        limite_credito_max=limite_credito_max,
        rating_min=rating_min,
        rating_max=rating_max,
        sucursal_id=sucursal_id,
        pais=pais,
        departamento=departamento,
        sort_by=sort_by,
        sort_order=sort_order
    )
    return await proveedor_use_case.get_proveedores_paginated(params)


@router.get("/search", response_model=List[ProveedorListResponse])
async def search_proveedores(
    q: str = Query(..., min_length=2, max_length=100, description="Término de búsqueda"),
    limit: int = Query(10, ge=1, le=50, description="Límite de resultados"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> List[ProveedorListResponse]:
    """
    Búsqueda rápida de proveedores
    
    Busca en: código, nombre_legal, nombre_comercial, NIT, email, teléfono
    Útil para autocompletar y selección rápida.
    """
    return await proveedor_use_case.search_proveedores(q, limit)


@router.get("/{proveedor_id}", response_model=ProveedorResponse)
async def get_proveedor_by_id(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorResponse:
    """
    Obtener un proveedor por ID
    
    Incluye toda la información del proveedor:
    - Datos básicos y de contacto
    - Configuración de crédito y estado de cuenta
    - Contactos, direcciones y cuentas bancarias
    - Métricas de calidad y cumplimiento
    """
    return await proveedor_use_case.get_proveedor_by_id(proveedor_id)


@router.put("/{proveedor_id}", response_model=ProveedorResponse)
async def update_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    proveedor_data: ProveedorUpdate = ...,
    updated_by: Optional[int] = Query(None, description="ID del usuario que actualiza"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorResponse:
    """
    Actualizar un proveedor existente
    
    **Campos actualizables:**
    - Información básica: nombres, contacto, ubicación
    - Configuración de crédito (con validaciones)
    - Términos de pago y métodos preferidos
    - Observaciones
    
    **Validaciones:**
    - NIT y email únicos (si se modifican)
    - Reglas de crédito y tipo de persona
    - Formatos válidos
    """
    return await proveedor_use_case.update_proveedor(proveedor_id, proveedor_data, updated_by)


@router.delete("/{proveedor_id}")
async def delete_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    deleted_by: Optional[int] = Query(None, description="ID del usuario que elimina"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> Dict[str, str]:
    """
    Eliminar un proveedor (soft delete)
    
    **Validaciones previas:**
    - No debe tener saldo pendiente
    - No debe tener facturas abiertas
    
    El proveedor se marca como eliminado pero se conserva el historial.
    """
    return await proveedor_use_case.delete_proveedor(proveedor_id, deleted_by)


@router.patch("/{proveedor_id}/restore", response_model=ProveedorResponse)
async def restore_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor eliminado"),
    updated_by: Optional[int] = Query(None, description="ID del usuario que restaura"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorResponse:
    """
    Restaurar un proveedor eliminado
    
    Reactiva un proveedor que fue eliminado mediante soft delete.
    """
    return await proveedor_use_case.restore_proveedor(proveedor_id, updated_by)


# ========================
# ENDPOINTS DE ESTADO
# ========================

@router.patch("/{proveedor_id}/activate", response_model=ProveedorStatusResponse)
async def activate_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    updated_by: Optional[int] = Query(None, description="ID del usuario que activa"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorStatusResponse:
    """
    Activar un proveedor
    
    Permite que el proveedor realice nuevas operaciones comerciales.
    """
    return await proveedor_use_case.activate_proveedor(proveedor_id, updated_by)


@router.patch("/{proveedor_id}/deactivate", response_model=ProveedorStatusResponse)
async def deactivate_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    updated_by: Optional[int] = Query(None, description="ID del usuario que desactiva"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorStatusResponse:
    """
    Desactivar un proveedor
    
    Suspende las operaciones del proveedor sin eliminarlo.
    """
    return await proveedor_use_case.deactivate_proveedor(proveedor_id, updated_by)


@router.patch("/{proveedor_id}/block", response_model=ProveedorStatusResponse)
async def block_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    updated_by: Optional[int] = Query(None, description="ID del usuario que bloquea"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorStatusResponse:
    """
    Bloquear un proveedor
    
    Impide que el proveedor genere nuevas órdenes de compra o facturas.
    Acción administrativa para control de operaciones.
    """
    return await proveedor_use_case.block_proveedor(proveedor_id, updated_by)


@router.patch("/{proveedor_id}/unblock", response_model=ProveedorStatusResponse)
async def unblock_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    updated_by: Optional[int] = Query(None, description="ID del usuario que desbloquea"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorStatusResponse:
    """
    Desbloquear un proveedor
    
    Permite que el proveedor vuelva a generar órdenes de compra y facturas.
    """
    return await proveedor_use_case.unblock_proveedor(proveedor_id, updated_by)


# ========================
# ENDPOINTS DE CRÉDITO
# ========================

@router.patch("/{proveedor_id}/credito", response_model=ProveedorResponse)
async def update_proveedor_credito(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    credito_data: ProveedorCreditoRequest = ...,
    updated_by: Optional[int] = Query(None, description="ID del usuario que actualiza"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorResponse:
    """
    Actualizar configuración de crédito del proveedor
    
    **Para habilitar crédito:**
    - credito_habilitado: true
    - dias_credito: 1-120 días
    - limite_credito: > 0 GTQ
    
    **Para deshabilitar:**
    - credito_habilitado: false
    
    **Validaciones:**
    - No aplicable a consumidor_final_excepcional
    - Término de pago se ajusta automáticamente
    """
    return await proveedor_use_case.update_proveedor_credito(proveedor_id, credito_data, updated_by)


@router.get("/{proveedor_id}/estado-cuenta", response_model=ProveedorEstadoCuentaResponse)
async def get_estado_cuenta_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorEstadoCuentaResponse:
    """
    Obtener estado de cuenta del proveedor
    
    **Información incluida:**
    - Saldo actual y límite de crédito
    - Crédito disponible
    - Facturas abiertas y vencidas
    - Estadísticas de pago
    - Totales de compras (mes/año)
    
    Útil para evaluación crediticia y seguimiento de la relación comercial.
    """
    return await proveedor_use_case.get_estado_cuenta_proveedor(proveedor_id)


# ========================
# ENDPOINTS DE CONTACTOS
# ========================

@router.post("/{proveedor_id}/contactos", response_model=ProveedorContactoResponse, status_code=status.HTTP_201_CREATED)
async def add_proveedor_contacto(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    contacto_data: ProveedorContactoCreate = ...,
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorContactoResponse:
    """
    Agregar contacto al proveedor
    
    **Validaciones:**
    - Email único por proveedor
    - Solo un contacto principal por proveedor
    - Teléfono formato guatemalteco (si se proporciona)
    """
    return await proveedor_use_case.add_proveedor_contacto(proveedor_id, contacto_data)


@router.put("/contactos/{contacto_id}", response_model=ProveedorContactoResponse)
async def update_proveedor_contacto(
    contacto_id: int = Path(..., gt=0, description="ID del contacto"),
    contacto_data: ProveedorContactoUpdate = ...,
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorContactoResponse:
    """
    Actualizar contacto del proveedor
    
    **Campos actualizables:**
    - nombre, cargo, email, telefono
    - whatsapp, notas, principal
    
    **Validaciones:**
    - Email único por proveedor
    - Solo un contacto principal por proveedor
    """
    return await proveedor_use_case.update_proveedor_contacto(contacto_id, contacto_data)


@router.delete("/contactos/{contacto_id}")
async def delete_proveedor_contacto(
    contacto_id: int = Path(..., gt=0, description="ID del contacto"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> Dict[str, str]:
    """
    Eliminar contacto del proveedor
    
    Elimina permanentemente el contacto del proveedor.
    """
    return await proveedor_use_case.delete_proveedor_contacto(contacto_id)


# ========================
# ENDPOINTS DE DIRECCIONES
# ========================

@router.post("/{proveedor_id}/direcciones", response_model=ProveedorDireccionResponse, status_code=status.HTTP_201_CREATED)
async def add_proveedor_direccion(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    direccion_data: ProveedorDireccionCreate = ...,
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorDireccionResponse:
    """
    Agregar dirección al proveedor
    
    **Campos requeridos:**
    - etiqueta: nombre identificativo
    - linea1: dirección principal
    
    **Tipos de dirección:**
    - es_facturacion: para envío de facturas
    - es_envio: para entrega de mercancías
    """
    return await proveedor_use_case.add_proveedor_direccion(proveedor_id, direccion_data)


@router.put("/direcciones/{direccion_id}", response_model=ProveedorDireccionResponse)
async def update_proveedor_direccion(
    direccion_id: int = Path(..., gt=0, description="ID de la dirección"),
    direccion_data: ProveedorDireccionUpdate = ...,
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorDireccionResponse:
    """
    Actualizar dirección del proveedor
    
    Permite modificar cualquier campo de la dirección.
    """
    return await proveedor_use_case.update_proveedor_direccion(direccion_id, direccion_data)


@router.delete("/direcciones/{direccion_id}")
async def delete_proveedor_direccion(
    direccion_id: int = Path(..., gt=0, description="ID de la dirección"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> Dict[str, str]:
    """
    Eliminar dirección del proveedor
    
    Elimina permanentemente la dirección del proveedor.
    """
    return await proveedor_use_case.delete_proveedor_direccion(direccion_id)


# ========================
# ENDPOINTS DE BANCOS
# ========================

@router.post("/{proveedor_id}/bancos", response_model=ProveedorBancoResponse, status_code=status.HTTP_201_CREATED)
async def add_proveedor_banco(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    banco_data: ProveedorBancoCreate = ...,
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorBancoResponse:
    """
    Agregar cuenta bancaria al proveedor
    
    **Información requerida:**
    - banco: nombre del banco
    - tipo_cuenta: tipo de cuenta bancaria
    - numero_cuenta: número completo
    - titular: nombre del titular
    
    **Monedas soportadas:** GTQ (default), USD
    
    **Nota:** El número de cuenta se enmascara en las respuestas por seguridad.
    """
    return await proveedor_use_case.add_proveedor_banco(proveedor_id, banco_data)


@router.put("/bancos/{banco_id}", response_model=ProveedorBancoResponse)
async def update_proveedor_banco(
    banco_id: int = Path(..., gt=0, description="ID de la cuenta bancaria"),
    banco_data: ProveedorBancoUpdate = ...,
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorBancoResponse:
    """
    Actualizar cuenta bancaria del proveedor
    
    Permite modificar la información bancaria del proveedor.
    """
    return await proveedor_use_case.update_proveedor_banco(banco_id, banco_data)


@router.delete("/bancos/{banco_id}")
async def delete_proveedor_banco(
    banco_id: int = Path(..., gt=0, description="ID de la cuenta bancaria"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> Dict[str, str]:
    """
    Eliminar cuenta bancaria del proveedor
    
    Elimina permanentemente la cuenta bancaria del proveedor.
    """
    return await proveedor_use_case.delete_proveedor_banco(banco_id)


# ========================
# ENDPOINTS DE SUCURSALES
# ========================

@router.post("/{proveedor_id}/sucursales/{sucursal_id}", status_code=status.HTTP_201_CREATED)
async def link_proveedor_sucursal(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    sucursal_id: int = Path(..., gt=0, description="ID de la sucursal"),
    link_data: ProveedorSucursalLink = ...,
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> Dict[str, str]:
    """
    Asociar proveedor con sucursal
    
    **Información adicional:**
    - condiciones_especiales: términos específicos para esta sucursal
    - dias_visita: horarios y días de visita del proveedor
    
    Permite gestionar la relación comercial por sucursal.
    """
    return await proveedor_use_case.link_proveedor_sucursal(proveedor_id, sucursal_id, link_data)


@router.delete("/{proveedor_id}/sucursales/{sucursal_id}")
async def unlink_proveedor_sucursal(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    sucursal_id: int = Path(..., gt=0, description="ID de la sucursal"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> Dict[str, str]:
    """
    Desasociar proveedor de sucursal
    
    Elimina la asociación entre el proveedor y la sucursal.
    """
    return await proveedor_use_case.unlink_proveedor_sucursal(proveedor_id, sucursal_id)


@router.get("/{proveedor_id}/sucursales", response_model=List[Dict[str, Any]])
async def get_sucursales_by_proveedor(
    proveedor_id: int = Path(..., gt=0, description="ID del proveedor"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> List[Dict[str, Any]]:
    """
    Obtener sucursales asociadas al proveedor
    
    **Información incluida:**
    - Datos básicos de la sucursal
    - Condiciones especiales
    - Días y horarios de visita
    """
    return await proveedor_use_case.get_sucursales_by_proveedor(proveedor_id)


# ========================
# ENDPOINTS DE IMPORTACIÓN Y ESTADÍSTICAS
# ========================

@router.post("/import", response_model=ProveedorImportResponse, status_code=status.HTTP_201_CREATED)
async def import_proveedores(
    import_data: ProveedorImportRequest = ...,
    created_by: Optional[int] = Query(None, description="ID del usuario que importa"),
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorImportResponse:
    """
    Importación masiva de proveedores
    
    **Proceso:**
    1. Validación de datos por fila
    2. Verificación de duplicados (NIT, email)
    3. Aplicación de reglas de negocio
    4. Creación en lote
    
    **Opciones:**
    - validate_only: true → Solo validar sin importar
    - validate_only: false → Validar e importar
    
    **Respuesta incluye:**
    - Totales procesados, importados y errores
    - Detalle de errores por fila
    """
    return await proveedor_use_case.import_proveedores(import_data, created_by)


@router.get("/stats", response_model=ProveedorStatsResponse)
async def get_proveedores_stats(
    proveedor_use_case: ProveedorUseCase = Depends(get_proveedor_use_case),
) -> ProveedorStatsResponse:
    """
    Obtener estadísticas generales de proveedores
    
    **Métricas incluidas:**
    - Totales por estado (activos, inactivos)
    - Distribución por categoría
    - Proveedores con crédito habilitado
    - Promedios de rating y performance
    
    Útil para dashboards y reportes ejecutivos.
    """
    return await proveedor_use_case.get_proveedores_stats()