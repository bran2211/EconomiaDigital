from typing import List, Optional, Dict, Any
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Path
from fastapi.responses import JSONResponse

from app.use_cases.producto_use_cases import ProductoUseCases
from app.use_cases.producto_stock_use_cases import ProductoStockUseCases
from app.use_cases.branch_use_cases import BranchUseCase
from app.use_cases.kardex_use_cases import KardexUseCases
from app.schemas.producto import (
    ProductoCreate,
    ProductoUpdate,
    ProductoResponse,
    ProductoDetailResponse,
    ProductoFilter,
    ProductoImagenResponse,
    ProductoListResponse,
    ProductoStatusUpdate
)
from app.schemas.kardex import KardexResponse, KardexFilter, TipoMovimientoKardex
from app.core.dependencies import (
    get_producto_use_cases,
    get_producto_stock_use_cases,
    get_branch_use_case,
    get_kardex_use_cases,
    require_permission
)

# Mock data para sucursales (temporal hasta tener el módulo completo)
MOCK_SUCURSALES = [
    {"id": 3, "name": "Sucursal Centro", "address": "Centro ciudad", "is_active": True},
    {"id": 4, "name": "Sucursal Norte", "address": "Norte ciudad", "is_active": True},  
    {"id": 5, "name": "Sucursal Sur", "address": "Sur ciudad", "is_active": True},
]


router = APIRouter(prefix="/productos", tags=["productos"])


@router.get("/sucursales",
    summary="Obtener sucursales disponibles",
    description="Obtiene lista de todas las sucursales activas"
)
async def get_sucursales(
    branch_use_case: BranchUseCase = Depends(get_branch_use_case)
):
    """
    Obtener lista de sucursales disponibles.
    """
    branches = await branch_use_case.get_all_branches(is_active=True)
    return [{"id": branch.id, "name": branch.name, "address": branch.address, "is_active": branch.is_active} for branch in branches]


@router.post("/",
    response_model=ProductoDetailResponse,
    status_code=201,
    summary="Crear nuevo producto",
    description="Crea un nuevo producto con validaciones de negocio",
    dependencies=[Depends(require_permission("productos.create"))]
)
async def create_producto(
    producto_data: ProductoCreate,
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Crear un nuevo producto.
    
    - **codigo**: Código único del producto (requerido)
    - **nombre**: Nombre del producto (requerido)
    - **precio_unitario**: Precio unitario del producto (requerido)
    - **tipo_id**: ID del tipo de producto (requerido)
    - **clase_id**: ID de la clase de producto (requerido)
    - **marca**: Marca del producto (opcional)
    - **modelo**: Modelo del producto (opcional)
    - **descripcion**: Descripción detallada (opcional)
    - **saldo**: Cantidad en inventario (opcional, default: 0)
    - **imagenes**: Lista de archivos de imagen (opcional)
    """
    return await use_cases.create_producto(producto_data, None)


@router.get("/",
    response_model=ProductoListResponse,
    summary="Listar productos paginados",
    description="Obtiene una lista paginada de productos con filtros opcionales",
    dependencies=[Depends(require_permission("productos.read"))]
)
async def get_productos(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Elementos por página"),
    tipo_id: Optional[int] = Query(None, description="Filtrar por tipo de producto"),
    clase_id: Optional[int] = Query(None, description="Filtrar por clase de producto"),
    marca: Optional[str] = Query(None, description="Filtrar por marca"),
    modelo: Optional[str] = Query(None, description="Filtrar por modelo"),
    precio_min: Optional[float] = Query(None, ge=0, description="Precio mínimo"),
    precio_max: Optional[float] = Query(None, ge=0, description="Precio máximo"),
    saldo_min: Optional[int] = Query(None, ge=0, description="Saldo mínimo en inventario"),
    is_status: Optional[bool] = Query(None, description="Filtrar por status (activo/inactivo)"),
    search: Optional[str] = Query(None, min_length=2, description="Término de búsqueda"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoListResponse:
    """
    Obtener lista paginada de productos con filtros opcionales.
    
    Parámetros de filtrado disponibles:
    - **tipo_id**: Filtrar productos por tipo
    - **clase_id**: Filtrar productos por clase  
    - **marca**: Filtrar por marca exacta
    - **modelo**: Filtrar por modelo exacto
    - **precio_min/precio_max**: Rango de precios
    - **saldo_min**: Productos con inventario mínimo
    - **is_status**: true=activos, false=inactivos
    - **search**: Búsqueda por código, nombre, marca o modelo
    """
    # Crear filtros
    filtros = ProductoFilter(
        tipo_id=tipo_id,
        clase_id=clase_id,
        marca=marca,
        modelo=modelo,
        precio_min=precio_min,
        precio_max=precio_max,
        saldo_min=saldo_min,
        is_status=is_status,
        search=search
    )
    
    return await use_cases.get_productos_paginated(page, limit, filtros)


@router.get("/search",
    response_model=List[ProductoResponse],
    summary="Buscar productos",
    description="Busca productos por término de búsqueda en código, nombre, marca y modelo",
    dependencies=[Depends(require_permission("productos.read"))]
)
async def search_productos(
    q: str = Query(..., min_length=2, description="Término de búsqueda"),
    limit: int = Query(20, ge=1, le=50, description="Límite de resultados"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> List[ProductoResponse]:
    """
    Buscar productos por término.
    
    - **q**: Término de búsqueda (mínimo 2 caracteres)
    - **limit**: Número máximo de resultados (1-50)
    
    La búsqueda se realiza en:
    - Código del producto
    - Nombre del producto
    - Marca
    - Modelo
    """
    return await use_cases.search_productos(q, limit)


@router.get("/stats",
    summary="Estadísticas de productos",
    description="Obtiene estadísticas generales del inventario de productos"
)
async def get_productos_stats(
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> dict:
    """
    Obtener estadísticas generales de productos.
    
    Incluye:
    - Total de productos
    - Productos activos/inactivos
    - Productos eliminados
    - Porcentajes
    """
    return await use_cases.get_productos_stats()


@router.get("/tipo/{tipo_id}",
    response_model=List[ProductoResponse],
    summary="Productos por tipo",
    description="Obtiene todos los productos de un tipo específico"
)
async def get_productos_by_tipo(
    tipo_id: int = Path(..., description="ID del tipo de producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> List[ProductoResponse]:
    """
    Obtener productos por tipo.
    
    - **tipo_id**: ID del tipo de producto
    """
    return await use_cases.get_productos_by_tipo(tipo_id)


@router.get("/clase/{clase_id}",
    response_model=List[ProductoResponse],
    summary="Productos por clase",
    description="Obtiene todos los productos de una clase específica"
)
async def get_productos_by_clase(
    clase_id: int = Path(..., description="ID de la clase de producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> List[ProductoResponse]:
    """
    Obtener productos por clase.

    - **clase_id**: ID de la clase de producto
    """
    return await use_cases.get_productos_by_clase(clase_id)


@router.get("/ofertas",
    response_model=ProductoListResponse,
    summary="Productos en oferta",
    description="Obtiene todos los productos que están actualmente en oferta"
)
async def get_productos_en_oferta(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(20, ge=1, le=100, description="Elementos por página"),
    solo_vigentes: bool = Query(True, description="Solo ofertas vigentes en la fecha actual"),
    tipo_id: Optional[int] = Query(None, description="Filtrar por tipo de producto"),
    clase_id: Optional[int] = Query(None, description="Filtrar por clase de producto"),
    precio_min: Optional[float] = Query(None, ge=0, description="Precio de oferta mínimo"),
    precio_max: Optional[float] = Query(None, ge=0, description="Precio de oferta máximo"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoListResponse:
    """
    Obtener productos en oferta.

    - **solo_vigentes**: Si es True, solo muestra ofertas con fechas vigentes
    - **tipo_id**: Filtrar ofertas por tipo de producto
    - **clase_id**: Filtrar ofertas por clase de producto
    - **precio_min/precio_max**: Rango de precios de oferta

    Retorna productos que:
    - Tienen en_oferta = True
    - Opcionalmente, fechas de oferta vigentes
    - Ordenados por descuento_porcentaje descendente
    """
    return await use_cases.get_productos_en_oferta(
        page=page,
        limit=limit,
        solo_vigentes=solo_vigentes,
        tipo_id=tipo_id,
        clase_id=clase_id,
        precio_min=precio_min,
        precio_max=precio_max
    )


@router.get("/{producto_id}",
    response_model=ProductoDetailResponse,
    summary="Obtener producto por ID",
    description="Obtiene un producto específico con todos sus detalles e imágenes"
)
async def get_producto_by_id(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Obtener producto por ID.
    
    - **producto_id**: ID único del producto
    
    Incluye toda la información del producto:
    - Datos básicos
    - Información de tipo y clase
    - Lista de imágenes
    - Metadatos (fechas, status)
    """
    return await use_cases.get_producto_by_id(producto_id)


@router.get("/codigo/{codigo}",
    response_model=ProductoDetailResponse,
    summary="Obtener producto por código",
    description="Obtiene un producto específico usando su código único"
)
async def get_producto_by_codigo(
    codigo: str = Path(..., description="Código del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Obtener producto por código.
    
    - **codigo**: Código único del producto
    """
    return await use_cases.get_producto_by_codigo(codigo)


@router.put("/{producto_id}",
    response_model=ProductoDetailResponse,
    summary="Actualizar producto",
    description="Actualiza los datos de un producto existente",
    dependencies=[Depends(require_permission("productos.update"))]
)
async def update_producto(
    producto_id: int = Path(..., description="ID del producto"),
    producto_data: ProductoUpdate = None,
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Actualizar producto existente.

    - **producto_id**: ID del producto a actualizar
    - Solo se actualizan los campos proporcionados
    - Se mantienen validaciones de negocio (códigos únicos, consistencia tipo-clase)
    """
    # Debug temporal
    print(f"🔍 Datos recibidos para producto {producto_id}:")
    if producto_data:
        print(f"   - en_oferta: {getattr(producto_data, 'en_oferta', 'NO PRESENTE')}")
        print(f"   - precio_oferta: {getattr(producto_data, 'precio_oferta', 'NO PRESENTE')}")
        print(f"   - descuento_porcentaje: {getattr(producto_data, 'descuento_porcentaje', 'NO PRESENTE')}")
        print(f"   - Todos los campos: {producto_data.model_dump()}")

    return await use_cases.update_producto(producto_id, producto_data)


@router.patch("/{producto_id}/status",
    response_model=ProductoDetailResponse,
    summary="Cambiar status del producto",
    description="Activa o desactiva un producto",
    dependencies=[Depends(require_permission("productos.update"))]
)
async def toggle_producto_status(
    producto_id: int = Path(..., description="ID del producto"),
    status_data: ProductoStatusUpdate = None,
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Cambiar status de un producto (activar/desactivar).
    
    - **producto_id**: ID del producto
    - **is_status**: true para activar, false para desactivar
    """
    return await use_cases.toggle_status_producto(producto_id, status_data.is_status)


@router.post("/{producto_id}/activate",
    response_model=ProductoDetailResponse,
    summary="Activar producto",
    description="Activa un producto desactivado"
)
async def activate_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Activar producto.
    
    - **producto_id**: ID del producto a activar
    """
    return await use_cases.toggle_status_producto(producto_id, True)


@router.post("/{producto_id}/deactivate",
    response_model=ProductoDetailResponse,
    summary="Desactivar producto",
    description="Desactiva un producto activo"
)
async def deactivate_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Desactivar producto.
    
    - **producto_id**: ID del producto a desactivar
    """
    return await use_cases.toggle_status_producto(producto_id, False)


@router.delete("/{producto_id}",
    summary="Eliminar producto",
    description="Elimina un producto (soft delete) - el producto se marca como eliminado pero se mantiene en la BD",
    dependencies=[Depends(require_permission("productos.delete"))]
)
async def delete_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
):
    """
    Eliminar producto (soft delete).
    
    - **producto_id**: ID del producto a eliminar
    - El producto se marca como eliminado pero permanece en la base de datos
    - Las imágenes en S3 no se eliminan automáticamente
    """
    return await use_cases.delete_producto(producto_id)


@router.post("/{producto_id}/restore",
    response_model=ProductoDetailResponse,
    summary="Restaurar producto eliminado",
    description="Restaura un producto que fue eliminado previamente",
    dependencies=[Depends(require_permission("productos.delete"))]
)
async def restore_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Restaurar producto eliminado.
    
    - **producto_id**: ID del producto a restaurar
    - Solo funciona con productos que fueron eliminados con soft delete
    """
    return await use_cases.restore_producto(producto_id)


# Endpoints para manejo de imágenes

@router.post("/{producto_id}/imagenes",
    response_model=List[ProductoImagenResponse],
    status_code=201,
    summary="Agregar imágenes al producto",
    description="Sube nuevas imágenes para un producto existente",
    dependencies=[Depends(require_permission("productos.update"))]
)
async def add_imagenes_producto(
    producto_id: int = Path(..., description="ID del producto"),
    imagenes: List[UploadFile] = File(...),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> List[ProductoImagenResponse]:
    """
    Agregar imágenes a un producto.
    
    - **producto_id**: ID del producto
    - **imagenes**: Lista de archivos de imagen
    
    Formatos permitidos: JPEG, JPG, PNG, WebP
    Tamaño máximo: 5MB por archivo
    """
    return await use_cases.add_imagenes_producto(producto_id, imagenes)


@router.delete("/{producto_id}/imagenes/{imagen_id}",
    summary="Eliminar imagen del producto",
    description="Elimina una imagen específica de un producto",
    dependencies=[Depends(require_permission("productos.update"))]
)
async def remove_imagen_producto(
    producto_id: int = Path(..., description="ID del producto"),
    imagen_id: int = Path(..., description="ID de la imagen"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
):
    """
    Eliminar imagen de un producto.
    
    - **producto_id**: ID del producto
    - **imagen_id**: ID de la imagen a eliminar
    - La imagen se elimina tanto de S3 como de la base de datos
    """
    return await use_cases.remove_imagen_producto(producto_id, imagen_id)


@router.patch("/{producto_id}/imagenes/{imagen_id}/principal",
    response_model=ProductoDetailResponse,
    summary="Establecer imagen principal",
    description="Establece una imagen como la imagen principal del producto",
    dependencies=[Depends(require_permission("productos.update"))]
)
async def set_imagen_principal(
    producto_id: int = Path(..., description="ID del producto"),
    imagen_id: int = Path(..., description="ID de la imagen"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> ProductoDetailResponse:
    """
    Establecer imagen como principal.
    
    - **producto_id**: ID del producto
    - **imagen_id**: ID de la imagen a establecer como principal
    - Solo puede haber una imagen principal por producto
    - La imagen principal anterior se marca como no principal automáticamente
    """
    return await use_cases.set_imagen_principal(producto_id, imagen_id)


# Endpoints adicionales para administración

@router.get("/{producto_id}/imagenes",
    response_model=List[ProductoImagenResponse],
    summary="Obtener imágenes del producto",
    description="Lista todas las imágenes de un producto específico"
)
async def get_imagenes_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases)
) -> List[ProductoImagenResponse]:
    """
    Obtener todas las imágenes de un producto.
    
    - **producto_id**: ID del producto
    - Incluye información de orden y cuál es la imagen principal
    """
    # Obtener producto con imágenes
    producto = await use_cases.get_producto_by_id(producto_id)
    return producto.imagenes


@router.post("/bulk-upload",
    summary="Carga masiva de productos",
    description="Endpoint para carga masiva de productos desde archivos Excel o CSV (futuro)"
)
async def bulk_upload_productos():
    """
    Carga masiva de productos (futuro).
    
    Este endpoint será implementado para permitir la carga de múltiples productos
    desde archivos Excel o CSV con validaciones en lote.
    """
    raise HTTPException(
        status_code=501,
        detail="Funcionalidad no implementada aún"
    )


@router.get("/export/excel",
    summary="Exportar productos a Excel",
    description="Exporta la lista de productos a un archivo Excel (futuro)"
)
async def export_productos_excel():
    """
    Exportar productos a Excel (futuro).
    
    Este endpoint generará un archivo Excel con todos los productos
    y sus datos para descarga.
    """
    raise HTTPException(
        status_code=501,
        detail="Funcionalidad no implementada aún"
    )


# ========================
# Endpoints básicos de Stock (Mockup para desarrollo)
# ========================

@router.get("/{producto_id}/stock",
    summary="Obtener stock por sucursales",
    description="Obtiene el stock de un producto en todas las sucursales"
)
async def get_producto_stock_sucursales(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases),
    stock_use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case)
):
    """
    Obtener stock de un producto en todas las sucursales.
    """
    # Get real stock data from database
    stocks = await stock_use_cases.get_stock_producto_todas_sucursales(producto_id)
    
    # Get all branches to map names
    branches = await branch_use_case.get_all_branches()
    branch_names = {branch.id: branch.name for branch in branches}
    
    # Transform to expected format
    result = []
    for stock in stocks:
        result.append({
            "id": stock.id,
            "producto_id": stock.producto_id,
            "branch_id": stock.branch_id,
            "cantidad": stock.cantidad,
            "stock_minimo": stock.stock_minimo,
            "stock_maximo": stock.stock_maximo,
            "sucursal_nombre": branch_names.get(stock.branch_id, f"Sucursal {stock.branch_id}")
        })
    
    return result


@router.get("/{producto_id}/stock/resumen",
    summary="Resumen de stock",
    description="Obtiene un resumen completo del stock del producto en todas las sucursales"
)
async def get_resumen_stock_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoUseCases = Depends(get_producto_use_cases),
    stock_use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases),
    branch_use_case: BranchUseCase = Depends(get_branch_use_case)
):
    """
    Obtener resumen completo de stock de un producto.
    """
    # Get real stock summary from database
    resumen = await stock_use_cases.get_resumen_stock_producto(producto_id)
    
    # Get all branches to map names
    branches = await branch_use_case.get_all_branches()
    branch_names = {branch.id: branch.name for branch in branches}
    
    # Add branch names to stock_por_sucursal
    if 'stock_por_sucursal' in resumen:
        for stock_info in resumen['stock_por_sucursal']:
            stock_info['sucursal_nombre'] = branch_names.get(stock_info['branch_id'], f"Sucursal {stock_info['branch_id']}")
    
    # Rename fields to match expected format
    if 'total_stock' in resumen:
        resumen['stock_total'] = resumen.pop('total_stock')
    
    return resumen


# ========================
# Endpoints de Kardex (Movimientos de Inventario)
# ========================

@router.get("/{producto_id}/kardex/export",
    summary="Exportar kardex del producto",
    description="Exporta el kardex del producto en formato PDF o CSV"
)
async def export_kardex_producto(
    producto_id: int = Path(..., description="ID del producto"),
    formato: str = Query("pdf", pattern="^(csv|pdf)$", description="Formato de exportación: csv o pdf"),
    bodega_id: Optional[int] = Query(None, description="Filtrar por bodega específica"),
    fecha_desde: Optional[date] = Query(None, description="Fecha de inicio del filtro"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha de fin del filtro"),
    tipos: Optional[List[str]] = Query(None, description="Tipos de movimiento a incluir"),
    kardex_use_cases: KardexUseCases = Depends(get_kardex_use_cases)
):
    """
    Exportar kardex del producto en PDF o CSV.

    Genera un archivo descargable con todo el historial de movimientos del producto.
    """
    try:
        from fastapi.responses import Response, StreamingResponse
        import io

        # Obtener todos los movimientos (sin paginación)
        kardex_data = await kardex_use_cases.get_kardex_producto(
            producto_id=producto_id,
            bodega_id=bodega_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipos=tipos,
            page=1,
            page_size=10000  # Límite alto para obtener todos
        )

        if formato == "csv":
            return _export_kardex_producto_csv(kardex_data)
        elif formato == "pdf":
            return _export_kardex_producto_pdf(kardex_data)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error exportando kardex: {str(e)}"
        )


def _export_kardex_producto_csv(kardex_data: Dict[str, Any]):
    """Generar CSV del kardex de producto"""
    import io
    import csv
    from fastapi.responses import StreamingResponse

    output = io.StringIO()
    writer = csv.writer(output)

    # Headers
    writer.writerow([
        "Fecha", "Tipo", "Doc. Tipo", "Doc. Referencia", "Bodega",
        "Entrada", "Salida", "Saldo", "Costo Unitario", "Valor Total", "Observaciones"
    ])

    # Data rows
    for item in kardex_data.get("items", []):
        writer.writerow([
            item["fecha"],
            item["tipo"],
            item["doc_tipo"],
            item["doc_ref"],
            item.get("bodega", ""),
            item["in"],
            item["out"],
            item["saldo"],
            item["costo_unitario"],
            item["valor_total"],
            item.get("observaciones", "")
        ])

    # Totales
    if kardex_data.get("totales"):
        totales = kardex_data["totales"]
        writer.writerow([])
        writer.writerow(["TOTALES"])
        writer.writerow(["Total Entradas", "", "", "", "", totales["entradas"]])
        writer.writerow(["Total Salidas", "", "", "", "", "", totales["salidas"]])
        writer.writerow(["Saldo Final", "", "", "", "", "", "", totales["saldo_final"]])

    output.seek(0)

    producto = kardex_data.get("producto", {})
    filename = f"kardex_{producto.get('codigo', producto_id)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


def _export_kardex_producto_pdf(kardex_data: Dict[str, Any]):
    """Generar PDF del kardex de producto"""
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        import io
        from fastapi.responses import Response

        buffer = io.BytesIO()
        # Usar landscape para tener más espacio horizontal
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=20, leftMargin=20, topMargin=30, bottomMargin=30)

        # Estilos
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=20,
            alignment=TA_CENTER
        )

        # Contenido
        story = []

        producto = kardex_data.get("producto", {})

        # Título
        title = f"Kardex de Producto - {producto.get('nombre', 'N/A')}"
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 12))

        # Información del producto
        info_text = f"<b>Código:</b> {producto.get('codigo', 'N/A')} | "
        info_text += f"<b>Marca:</b> {producto.get('marca', 'N/A')} | "
        info_text += f"<b>Modelo:</b> {producto.get('modelo', 'N/A')} | "
        info_text += f"<b>Stock Actual:</b> {producto.get('stock_actual', 0)} unidades"
        story.append(Paragraph(info_text, styles['Normal']))
        story.append(Spacer(1, 20))

        # Tabla de movimientos
        if kardex_data.get("items"):
            # Headers
            data = [[
                Paragraph("<b>Fecha</b>", styles['Normal']),
                Paragraph("<b>Tipo</b>", styles['Normal']),
                Paragraph("<b>Documento</b>", styles['Normal']),
                Paragraph("<b>Bodega</b>", styles['Normal']),
                Paragraph("<b>Entrada</b>", styles['Normal']),
                Paragraph("<b>Salida</b>", styles['Normal']),
                Paragraph("<b>Saldo</b>", styles['Normal']),
                Paragraph("<b>Costo Unit.</b>", styles['Normal']),
            ]]

            # Filas de datos
            for item in kardex_data["items"]:
                data.append([
                    Paragraph(item["fecha"][:10], styles['Normal']),  # Solo fecha
                    Paragraph(item["tipo"], styles['Normal']),
                    Paragraph(f"{item['doc_tipo']}<br/>{item['doc_ref']}", styles['Normal']),
                    Paragraph(item.get("bodega", "-"), styles['Normal']),
                    Paragraph(str(item["in"]) if item["in"] > 0 else "-", styles['Normal']),
                    Paragraph(str(item["out"]) if item["out"] > 0 else "-", styles['Normal']),
                    Paragraph(str(item["saldo"]), styles['Normal']),
                    Paragraph(f"Q {item['costo_unitario']:.2f}", styles['Normal']),
                ])

            # Crear tabla
            table = Table(data, colWidths=[0.9*inch, 0.9*inch, 1.5*inch, 1.2*inch, 0.8*inch, 0.8*inch, 0.8*inch, 1*inch])

            # Estilo de la tabla
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
            ]))

            story.append(table)
            story.append(Spacer(1, 20))

            # Totales
            if kardex_data.get("totales"):
                totales = kardex_data["totales"]
                totales_text = f"<b>Total Entradas:</b> {totales['entradas']} | "
                totales_text += f"<b>Total Salidas:</b> {totales['salidas']} | "
                totales_text += f"<b>Saldo Final:</b> {totales['saldo_final']}"
                story.append(Paragraph(totales_text, styles['Normal']))
        else:
            story.append(Paragraph("No hay movimientos registrados.", styles['Normal']))

        # Construir PDF
        doc.build(story)
        buffer.seek(0)

        # Crear nombre de archivo
        filename = f"kardex_{producto.get('codigo', producto.get('id'))}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        return Response(
            content=buffer.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando PDF: {str(e)}"
        )



@router.get("/{producto_id}/kardex",
    response_model=KardexResponse,
    summary="Obtener kardex del producto",
    description="Obtiene el historial detallado de movimientos de inventario (kardex) para un producto específico"
)
async def get_kardex_producto(
    producto_id: int = Path(..., description="ID del producto"),
    bodega_id: Optional[int] = Query(None, description="Filtrar por bodega específica"),
    fecha_desde: Optional[date] = Query(None, description="Fecha de inicio del filtro (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha de fin del filtro (YYYY-MM-DD)"),
    tipos: Optional[List[str]] = Query(None, description="Tipos de movimiento a incluir (ENTRADA, SALIDA, AJUSTE, etc.)"),
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(50, ge=1, le=100, description="Tamaño de página"),
    kardex_use_cases: KardexUseCases = Depends(get_kardex_use_cases)
) -> KardexResponse:
    """
    Obtener kardex completo de un producto.

    El kardex muestra el historial detallado de todos los movimientos de inventario:
    - **Entradas**: Compras, devoluciones de clientes, ajustes positivos
    - **Salidas**: Ventas, devoluciones a proveedores, ajustes negativos
    - **Transferencias**: Movimientos entre bodegas/sucursales
    - **Ajustes**: Correcciones de inventario

    ### Parámetros de filtro:
    - **bodega_id**: Filtrar movimientos de una bodega específica
    - **fecha_desde/fecha_hasta**: Rango de fechas para el reporte
    - **tipos**: Lista de tipos de movimiento a incluir
    - **page/page_size**: Paginación de resultados

    ### Respuesta incluye:
    - **Items**: Lista de movimientos con fecha, tipo, cantidades y saldos
    - **Totales**: Resumen de entradas, salidas, ajustes y saldos
    - **Paginación**: Información de navegación entre páginas
    - **Producto**: Datos básicos del producto y stock actual

    ### Colores sugeridos para UI:
    - Verde: ENTRADA, COMPRA
    - Rojo: SALIDA, VENTA
    - Ámbar: AJUSTE
    - Azul: TRANSFERENCIA
    """
    try:
        return await kardex_use_cases.get_kardex_producto(
            producto_id=producto_id,
            bodega_id=bodega_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipos=tipos,
            page=page,
            page_size=page_size
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error interno al obtener kardex: {str(e)}"
        )


# Nota: Los exception handlers se manejan a nivel de aplicación en main.py
# Los errores específicos se manejan dentro de cada endpoint usando try/catch