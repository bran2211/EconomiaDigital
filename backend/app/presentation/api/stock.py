from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from fastapi.responses import JSONResponse

from app.use_cases.producto_stock_use_cases import ProductoStockUseCases
from app.schemas.producto_stock import (
    ProductoStockCreate,
    ProductoStockUpdate, 
    ProductoStockResponse,
    MovimientoStockResponse,
    StockAjusteRequest,
    StockMovimientoRequest,
    TransferenciaStockRequest,
    TransferenciaResponse,
    DisponibilidadResponse,
    StockResumenResponse,
    StockOperationResponse,
    StockCriticoResponse,
    ValidacionTransferenciaResponse,
    StockFilterParams,
    MovimientoFilterParams
)
from app.core.dependencies import get_producto_stock_use_cases


router = APIRouter(prefix="/stock", tags=["stock"])


# ========================
# Consultas de stock
# ========================

@router.get("/producto/{producto_id}/branch/{branch_id}",
    response_model=ProductoStockResponse,
    summary="Obtener stock de producto en sucursal",
    description="Obtiene el stock actual de un producto específico en una sucursal"
)
async def get_stock_producto_sucursal(
    producto_id: int = Path(..., description="ID del producto"),
    branch_id: int = Path(..., description="ID de la sucursal"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> ProductoStockResponse:
    """
    Obtener stock de un producto en una sucursal específica.
    
    - **producto_id**: ID del producto
    - **branch_id**: ID de la sucursal
    
    Retorna información detallada del stock incluyendo cantidad actual,
    límites mínimo y máximo, y estado del stock.
    """
    stock = await use_cases.get_stock_producto_sucursal(producto_id, branch_id)
    if not stock:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontró stock del producto {producto_id} en la sucursal {branch_id}"
        )
    
    return ProductoStockResponse.from_orm(stock)


@router.get("/producto/{producto_id}",
    response_model=List[ProductoStockResponse],
    summary="Stock de producto en todas las sucursales",
    description="Obtiene el stock de un producto en todas las sucursales donde esté disponible"
)
async def get_stock_producto_todas_sucursales(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> List[ProductoStockResponse]:
    """
    Obtener stock de un producto en todas las sucursales.
    
    - **producto_id**: ID del producto
    
    Retorna una lista con el stock en cada sucursal donde el producto esté disponible.
    """
    stocks = await use_cases.get_stock_producto_todas_sucursales(producto_id)
    return [ProductoStockResponse.from_orm(stock) for stock in stocks]


@router.get("/branch/{branch_id}",
    response_model=List[ProductoStockResponse],
    summary="Inventario completo de sucursal",
    description="Obtiene el inventario completo de una sucursal específica"
)
async def get_inventario_sucursal(
    branch_id: int = Path(..., description="ID de la sucursal"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(50, ge=1, le=200, description="Elementos por página"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> List[ProductoStockResponse]:
    """
    Obtener inventario completo de una sucursal.
    
    - **branch_id**: ID de la sucursal
    - **page**: Número de página para paginación
    - **limit**: Cantidad de elementos por página
    
    Retorna todos los productos con stock en la sucursal especificada.
    """
    stocks = await use_cases.get_inventario_sucursal(branch_id)
    
    # Aplicar paginación manual (en una implementación real esto debería ser en el repositorio)
    start = (page - 1) * limit
    end = start + limit
    stocks_paginados = stocks[start:end]
    
    return [ProductoStockResponse.from_orm(stock) for stock in stocks_paginados]


@router.get("/producto/{producto_id}/total",
    summary="Stock total de producto",
    description="Obtiene el stock total de un producto sumando todas las sucursales"
)
async def get_stock_total_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> dict:
    """
    Obtener stock total de un producto.
    
    - **producto_id**: ID del producto
    
    Retorna la cantidad total sumando el stock de todas las sucursales.
    """
    total = await use_cases.get_stock_total_producto(producto_id)
    return {
        "producto_id": producto_id,
        "stock_total": total
    }


@router.get("/disponibilidad/{producto_id}/{branch_id}",
    response_model=DisponibilidadResponse,
    summary="Verificar disponibilidad de producto",
    description="Verifica si hay suficiente stock disponible para una cantidad específica"
)
async def verificar_disponibilidad_producto(
    producto_id: int = Path(..., description="ID del producto"),
    branch_id: int = Path(..., description="ID de la sucursal"),
    cantidad: int = Query(..., ge=1, description="Cantidad requerida"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> DisponibilidadResponse:
    """
    Verificar disponibilidad de un producto.
    
    - **producto_id**: ID del producto
    - **branch_id**: ID de la sucursal
    - **cantidad**: Cantidad requerida
    
    Retorna información detallada sobre disponibilidad, stock actual y faltante.
    """
    disponibilidad = await use_cases.verificar_disponibilidad_producto(
        producto_id, branch_id, cantidad
    )
    return DisponibilidadResponse(**disponibilidad)


# ========================
# Operaciones de stock
# ========================

@router.post("/inicializar",
    response_model=ProductoStockResponse,
    status_code=201,
    summary="Inicializar stock de producto",
    description="Establece el stock inicial de un producto en una sucursal"
)
async def inicializar_stock_producto(
    stock_data: ProductoStockCreate,
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> ProductoStockResponse:
    """
    Inicializar stock de un producto en una sucursal.
    
    Esta operación solo debe usarse para productos nuevos o para
    establecer stock por primera vez en una sucursal.
    """
    try:
        stock = await use_cases.inicializar_stock_producto(
            producto_id=stock_data.producto_id,
            branch_id=stock_data.branch_id,
            cantidad_inicial=stock_data.cantidad,
            stock_minimo=stock_data.stock_minimo,
            stock_maximo=stock_data.stock_maximo,
            motivo=stock_data.motivo
        )
        return ProductoStockResponse.from_orm(stock)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/producto/{producto_id}/branch/{branch_id}/ajustar",
    response_model=StockOperationResponse,
    summary="Ajustar stock de producto",
    description="Ajusta el stock de un producto a una cantidad específica"
)
async def ajustar_stock_producto(
    ajuste_data: StockAjusteRequest,
    producto_id: int = Path(..., description="ID del producto"),
    branch_id: int = Path(..., description="ID de la sucursal"), 
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> StockOperationResponse:
    """
    Ajustar stock de un producto.
    
    - **producto_id**: ID del producto
    - **branch_id**: ID de la sucursal
    - **nueva_cantidad**: Cantidad final deseada
    - **motivo**: Motivo del ajuste
    
    Registra automáticamente el movimiento de ajuste correspondiente.
    """
    try:
        resultado = await use_cases.ajustar_stock_producto(
            producto_id=producto_id,
            branch_id=branch_id,
            nueva_cantidad=ajuste_data.nueva_cantidad,
            motivo=ajuste_data.motivo,
            referencia=ajuste_data.referencia,
            observaciones=ajuste_data.observaciones
        )
        
        return StockOperationResponse(
            success=True,
            mensaje=resultado['mensaje'],
            stock_actualizado=ProductoStockResponse.from_orm(resultado['stock_actualizado']),
            cantidad_anterior=resultado['cantidad_anterior'],
            cantidad_nueva=resultado['cantidad_nueva'],
            diferencia=resultado['diferencia'],
            tipo_operacion=resultado['tipo_ajuste']
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{producto_id}/branch/{branch_id}/entrada",
    response_model=StockOperationResponse,
    summary="Registrar entrada de stock",
    description="Registra una entrada de mercancía (compra, devolución, etc.)"
)
async def entrada_stock(
    entrada_data: StockMovimientoRequest,
    producto_id: int = Path(..., description="ID del producto"),
    branch_id: int = Path(..., description="ID de la sucursal"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> StockOperationResponse:
    """
    Registrar entrada de stock.
    
    - **producto_id**: ID del producto
    - **branch_id**: ID de la sucursal
    - **cantidad**: Cantidad que ingresa
    - **motivo**: Motivo de la entrada
    
    Incrementa el stock actual y registra el movimiento.
    """
    try:
        resultado = await use_cases.entrada_stock(
            producto_id=producto_id,
            branch_id=branch_id,
            cantidad=entrada_data.cantidad,
            motivo=entrada_data.motivo,
            referencia=entrada_data.referencia,
            observaciones=entrada_data.observaciones
        )
        
        return StockOperationResponse(
            success=True,
            mensaje=resultado['mensaje'],
            stock_actualizado=ProductoStockResponse.from_orm(resultado['stock_actualizado']),
            cantidad_anterior=resultado['cantidad_anterior'],
            cantidad_nueva=resultado['cantidad_nueva'],
            diferencia=resultado['cantidad_entrada'],
            tipo_operacion='entrada'
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{producto_id}/branch/{branch_id}/salida",
    response_model=StockOperationResponse,
    summary="Registrar salida de stock",
    description="Registra una salida de mercancía (venta, transferencia, etc.)"
)
async def salida_stock(
    salida_data: StockMovimientoRequest,
    producto_id: int = Path(..., description="ID del producto"),
    branch_id: int = Path(..., description="ID de la sucursal"),
    validar_disponibilidad: bool = Query(True, description="Validar disponibilidad antes de la salida"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> StockOperationResponse:
    """
    Registrar salida de stock.
    
    - **producto_id**: ID del producto
    - **branch_id**: ID de la sucursal
    - **cantidad**: Cantidad que sale
    - **motivo**: Motivo de la salida
    - **validar_disponibilidad**: Si validar stock antes de procesar
    
    Decrementa el stock actual y registra el movimiento.
    """
    try:
        resultado = await use_cases.salida_stock(
            producto_id=producto_id,
            branch_id=branch_id,
            cantidad=salida_data.cantidad,
            motivo=salida_data.motivo,
            referencia=salida_data.referencia,
            observaciones=salida_data.observaciones,
            validar_disponibilidad=validar_disponibilidad
        )
        
        return StockOperationResponse(
            success=True,
            mensaje=resultado['mensaje'],
            stock_actualizado=ProductoStockResponse.from_orm(resultado['stock_actualizado']),
            cantidad_anterior=resultado['cantidad_anterior'],
            cantidad_nueva=resultado['cantidad_nueva'],
            diferencia=-resultado['cantidad_salida'],  # Negativo porque es salida
            tipo_operacion='salida'
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================
# Transferencias entre sucursales
# ========================

@router.post("/transferir/{producto_id}/from/{branch_origen_id}",
    response_model=TransferenciaResponse,
    summary="Transferir stock entre sucursales",
    description="Transfiere stock de un producto de una sucursal a otra"
)
async def transferir_stock(
    transferencia_data: TransferenciaStockRequest,
    producto_id: int = Path(..., description="ID del producto"),
    branch_origen_id: int = Path(..., description="ID de la sucursal origen"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> TransferenciaResponse:
    """
    Transferir stock entre sucursales.
    
    - **producto_id**: ID del producto a transferir
    - **branch_origen_id**: ID de la sucursal origen
    - **branch_destino_id**: ID de la sucursal destino
    - **cantidad**: Cantidad a transferir
    
    Realiza la transferencia actualizando el stock en ambas sucursales
    y registrando los movimientos correspondientes.
    """
    try:
        resultado = await use_cases.transferir_stock_entre_sucursales(
            producto_id=producto_id,
            branch_origen_id=branch_origen_id,
            branch_destino_id=transferencia_data.branch_destino_id,
            cantidad=transferencia_data.cantidad,
            motivo=transferencia_data.motivo,
            referencia=transferencia_data.referencia,
            observaciones=transferencia_data.observaciones
        )
        
        return TransferenciaResponse(
            transferencia_exitosa=resultado['transferencia_exitosa'],
            stock_origen=ProductoStockResponse.from_orm(resultado['stock_origen']),
            stock_destino=ProductoStockResponse.from_orm(resultado['stock_destino']),
            cantidad_transferida=resultado['cantidad_transferida'],
            referencia=resultado['referencia'],
            mensaje=resultado['mensaje']
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/validar-transferencia/{producto_id}/from/{branch_origen_id}/to/{branch_destino_id}",
    response_model=ValidacionTransferenciaResponse,
    summary="Validar transferencia",
    description="Valida si una transferencia es posible sin ejecutarla"
)
async def validar_transferencia(
    producto_id: int = Path(..., description="ID del producto"),
    branch_origen_id: int = Path(..., description="ID de la sucursal origen"),
    branch_destino_id: int = Path(..., description="ID de la sucursal destino"),
    cantidad: int = Query(..., ge=1, description="Cantidad a validar"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> ValidacionTransferenciaResponse:
    """
    Validar si una transferencia es posible.
    
    - **producto_id**: ID del producto
    - **branch_origen_id**: Sucursal origen
    - **branch_destino_id**: Sucursal destino  
    - **cantidad**: Cantidad a transferir
    
    Retorna validaciones, errores y recomendaciones sin ejecutar la transferencia.
    """
    validacion = await use_cases.validar_transferencia(
        producto_id, branch_origen_id, branch_destino_id, cantidad
    )
    
    return ValidacionTransferenciaResponse(**validacion)


# ========================
# Reportes y estadísticas
# ========================

@router.get("/resumen/{producto_id}",
    response_model=StockResumenResponse,
    summary="Resumen de stock de producto",
    description="Obtiene un resumen completo del stock de un producto en todas las sucursales"
)
async def get_resumen_stock_producto(
    producto_id: int = Path(..., description="ID del producto"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> StockResumenResponse:
    """
    Obtener resumen de stock de un producto.
    
    - **producto_id**: ID del producto
    
    Incluye stock total, distribución por sucursal y alertas.
    """
    resumen = await use_cases.get_resumen_stock_producto(producto_id)
    return StockResumenResponse(**resumen)


@router.get("/critico",
    response_model=List[StockCriticoResponse],
    summary="Productos con stock crítico",
    description="Obtiene productos sin stock o con stock por debajo del mínimo"
)
async def get_productos_stock_critico(
    branch_id: Optional[int] = Query(None, description="Filtrar por sucursal específica"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> List[StockCriticoResponse]:
    """
    Obtener productos con stock crítico.
    
    - **branch_id**: ID de sucursal (opcional, si no se especifica incluye todas)
    
    Retorna productos que requieren atención por stock bajo o agotado.
    """
    productos_criticos = await use_cases.get_productos_stock_critico(branch_id)
    return [StockCriticoResponse(**producto) for producto in productos_criticos]


# ========================
# Actualización de configuraciones
# ========================

@router.patch("/{stock_id}",
    response_model=ProductoStockResponse,
    summary="Actualizar configuración de stock",
    description="Actualiza límites de stock mínimo y máximo (sin afectar cantidad actual)"
)
async def update_configuracion_stock(
    stock_update: ProductoStockUpdate,
    stock_id: int = Path(..., description="ID del registro de stock"),
    use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
) -> ProductoStockResponse:
    """
    Actualizar configuración de stock.
    
    - **stock_id**: ID del registro de stock
    - Permite actualizar límites mínimo y máximo sin modificar la cantidad actual
    
    Para cambiar la cantidad actual, use los endpoints de ajuste o movimientos.
    """
    # En una implementación completa, esto iría a través de un caso de uso específico
    # Por ahora, manejaremos la lógica aquí
    try:
        # Esta funcionalidad requiere implementar el método update en el caso de uso
        raise HTTPException(
            status_code=501,
            detail="Funcionalidad de actualización de configuración aún no implementada. Use los endpoints de ajuste para cambiar cantidades."
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Nota: Los exception handlers se manejan a nivel de aplicación en main.py