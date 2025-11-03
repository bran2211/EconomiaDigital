from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List

from app.schemas.carrito import (
    CarritoResponse,
    CarritoResumenResponse,
    AgregarProductoRequest,
    ActualizarCantidadRequest,
    SincronizarCarritoRequest,
    ValidacionCarritoResponse,
    EstadisticasCarritosResponse,
    ProductoMasAgregadoResponse,
    OperacionExitosaResponse,
    ErrorResponse
)
from app.use_cases.carrito_use_cases import CarritoUseCases
from app.use_cases.stock_validation_service import StockValidationService
from app.core.dependencies import get_carrito_use_cases, get_stock_validation_service
from app.presentation.api.cliente_auth import verify_token

router = APIRouter(prefix="/carrito", tags=["Carrito"])
security = HTTPBearer()


async def get_current_cliente_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> int:
    """
    Dependency para obtener el ID del cliente actual desde el JWT token.
    """
    try:
        payload = verify_token(credentials.credentials)
        cliente_id = payload.get("sub")  # El JWT usa "sub" como estándar
        if not cliente_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido: cliente_id no encontrado"
            )
        return int(cliente_id)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token inválido: {str(e)}"
        )


# ========================
# Endpoints de gestión básica
# ========================

@router.get("/", response_model=CarritoResumenResponse)
async def obtener_carrito(
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Obtiene el resumen completo del carrito del cliente autenticado.
    """
    try:
        resumen = await carrito_use_cases.obtener_resumen_carrito(cliente_id)
        return resumen
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener carrito: {str(e)}"
        )


@router.post("/crear", response_model=CarritoResponse)
async def crear_carrito(
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Crea un nuevo carrito para el cliente autenticado.
    Si ya tiene uno activo, lo retorna.
    """
    try:
        carrito = await carrito_use_cases.crear_carrito_cliente(cliente_id)
        return carrito
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear carrito: {str(e)}"
        )


# ========================
# Endpoints de gestión de items
# ========================

@router.post("/agregar", response_model=OperacionExitosaResponse)
async def agregar_producto(
    request: AgregarProductoRequest,
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Agrega un producto al carrito del cliente autenticado.
    """
    try:
        carrito = await carrito_use_cases.agregar_producto(
            cliente_id=cliente_id,
            producto_id=request.producto_id,
            cantidad=request.cantidad
        )
        return OperacionExitosaResponse(
            message=f"Producto agregado al carrito exitosamente",
            carrito=carrito
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al agregar producto: {str(e)}"
        )


@router.put("/actualizar/{producto_id}", response_model=OperacionExitosaResponse)
async def actualizar_cantidad(
    producto_id: int,
    request: ActualizarCantidadRequest,
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Actualiza la cantidad de un producto en el carrito.
    Si la cantidad es 0, remueve el producto.
    """
    try:
        carrito = await carrito_use_cases.actualizar_cantidad_producto(
            cliente_id=cliente_id,
            producto_id=producto_id,
            nueva_cantidad=request.nueva_cantidad
        )

        message = "Producto actualizado en carrito" if request.nueva_cantidad > 0 else "Producto removido del carrito"

        return OperacionExitosaResponse(
            message=message,
            carrito=carrito
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al actualizar producto: {str(e)}"
        )


@router.delete("/remover/{producto_id}", response_model=OperacionExitosaResponse)
async def remover_producto(
    producto_id: int,
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Remueve un producto específico del carrito.
    """
    try:
        carrito = await carrito_use_cases.remover_producto(
            cliente_id=cliente_id,
            producto_id=producto_id
        )
        return OperacionExitosaResponse(
            message="Producto removido del carrito exitosamente",
            carrito=carrito
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al remover producto: {str(e)}"
        )


@router.delete("/limpiar", response_model=OperacionExitosaResponse)
async def limpiar_carrito(
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Limpia todos los productos del carrito del cliente.
    """
    try:
        success = await carrito_use_cases.limpiar_carrito(cliente_id)
        if success:
            return OperacionExitosaResponse(
                message="Carrito limpiado exitosamente"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo limpiar el carrito"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al limpiar carrito: {str(e)}"
        )


# ENDPOINT TEMPORAL PARA INSPECCIONAR EL CARRITO - REMOVER EN PRODUCCIÓN
@router.get("/admin/inspeccionar-carrito/{cliente_id}", response_model=dict)
async def inspeccionar_carrito_cliente(
    cliente_id: int,
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    ENDPOINT TEMPORAL - Inspecciona el carrito del cliente sin modificarlo.
    USAR SOLO EN DESARROLLO - REMOVER EN PRODUCCIÓN.
    """
    try:
        # Obtener carrito del cliente
        carrito = await carrito_use_cases.obtener_carrito_cliente(cliente_id)
        if not carrito:
            return {
                "cliente_id": cliente_id,
                "tiene_carrito": False,
                "message": f"Cliente {cliente_id} no tiene carrito"
            }

        # Obtener resumen completo
        resumen = await carrito_use_cases.obtener_resumen_carrito(cliente_id)

        return {
            "cliente_id": cliente_id,
            "tiene_carrito": True,
            "carrito_id": carrito.id,
            "total_items": len(resumen.get('items', [])),
            "items": resumen.get('items', []),
            "subtotal": resumen.get('subtotal', 0),
            "total": resumen.get('total', 0),
            "created_at": carrito.created_at.isoformat() if carrito.created_at else None,
            "expires_at": carrito.expires_at.isoformat() if carrito.expires_at else None
        }
    except Exception as e:
        return {
            "cliente_id": cliente_id,
            "error": str(e),
            "message": f"Error inspeccionando carrito para cliente {cliente_id}"
        }

# ENDPOINT TEMPORAL PARA ELIMINAR COMPLETAMENTE EL CARRITO - REMOVER EN PRODUCCIÓN
@router.delete("/admin/eliminar-carrito/{cliente_id}", response_model=dict)
async def eliminar_carrito_completo(
    cliente_id: int,
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    ENDPOINT TEMPORAL - Elimina completamente el carrito del cliente.
    USAR SOLO EN DESARROLLO - REMOVER EN PRODUCCIÓN.
    """
    try:
        # Obtener carrito del cliente
        carrito = await carrito_use_cases.obtener_carrito_cliente(cliente_id)
        if not carrito:
            return {"message": f"Cliente {cliente_id} no tiene carrito"}

        # Eliminar completamente el carrito (no solo limpiarlo)
        from app.core.dependencies import get_carrito_repository
        from app.core.database import get_db

        db = next(get_db())
        carrito_repo = get_carrito_repository(db)

        success = await carrito_repo.delete(carrito.id)

        return {
            "success": success,
            "message": f"Carrito eliminado completamente para cliente {cliente_id}",
            "carrito_id": carrito.id
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": f"Error eliminando carrito para cliente {cliente_id}"
        }


# ========================
# Endpoints de sincronización
# ========================

@router.post("/sincronizar", response_model=OperacionExitosaResponse)
async def sincronizar_carrito(
    request: SincronizarCarritoRequest,
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Sincroniza el carrito del frontend (localStorage) con el backend.
    Reemplaza todo el contenido del carrito actual.
    """
    try:
        carrito = await carrito_use_cases.sincronizar_carrito_frontend(
            cliente_id=cliente_id,
            items_frontend=request.items
        )
        return OperacionExitosaResponse(
            message="Carrito sincronizado exitosamente",
            carrito=carrito
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al sincronizar carrito: {str(e)}"
        )


# ========================
# Endpoints de validación
# ========================

@router.get("/validar", response_model=ValidacionCarritoResponse)
async def validar_carrito(
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    Valida que el carrito esté listo para proceder al checkout.
    """
    try:
        validacion = await carrito_use_cases.validar_carrito_para_checkout(cliente_id)
        return ValidacionCarritoResponse(**validacion)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al validar carrito: {str(e)}"
        )


# ========================
# Endpoints administrativos
# ========================

@router.get("/estadisticas", response_model=EstadisticasCarritosResponse)
async def obtener_estadisticas(
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
    # TODO: Agregar dependency para verificar permisos de admin
):
    """
    Obtiene estadísticas generales de carritos.
    Endpoint administrativo.
    """
    try:
        estadisticas = await carrito_use_cases.obtener_estadisticas_carritos()
        return EstadisticasCarritosResponse(**estadisticas)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener estadísticas: {str(e)}"
        )


@router.get("/productos-populares", response_model=List[ProductoMasAgregadoResponse])
async def obtener_productos_populares(
    limite: int = 10,
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
    # TODO: Agregar dependency para verificar permisos de admin
):
    """
    Obtiene los productos que más se agregan a carritos.
    Endpoint administrativo.
    """
    try:
        if limite <= 0 or limite > 50:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El límite debe estar entre 1 y 50"
            )

        productos = await carrito_use_cases.obtener_productos_mas_agregados(limite)
        return [ProductoMasAgregadoResponse(**producto) for producto in productos]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener productos populares: {str(e)}"
        )


# ========================
# Endpoints de mantenimiento
# ========================

@router.post("/limpiar-expirados", response_model=dict)
async def limpiar_carritos_expirados(
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
    # TODO: Agregar dependency para verificar permisos de admin o usar como tarea programada
):
    """
    Limpia carritos que han expirado.
    Endpoint administrativo o para tareas programadas.
    """
    try:
        carritos_eliminados = await carrito_use_cases.limpiar_carritos_expirados()
        return {
            "success": True,
            "message": f"Se eliminaron {carritos_eliminados} carritos expirados",
            "carritos_eliminados": carritos_eliminados
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al limpiar carritos expirados: {str(e)}"
        )


@router.get("/por-expirar", response_model=List[CarritoResponse])
async def obtener_carritos_por_expirar(
    horas: int = 24,
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
    # TODO: Agregar dependency para verificar permisos de admin
):
    """
    Obtiene carritos que van a expirar en las próximas X horas.
    Útil para enviar notificaciones de recordatorio.
    """
    try:
        if horas <= 0 or horas > 168:  # Máximo 1 semana
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Las horas deben estar entre 1 y 168"
            )

        carritos = await carrito_use_cases.obtener_carritos_por_expirar(horas)
        return carritos
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener carritos por expirar: {str(e)}"
        )


# ENDPOINT TEMPORAL PARA LIMPIAR CARRITOS DE PRUEBA - REMOVER EN PRODUCCIÓN
@router.delete("/admin/limpiar-todos", response_model=dict)
async def limpiar_todos_carritos_admin(
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases)
):
    """
    ENDPOINT TEMPORAL - Limpia todos los carritos existentes.
    USAR SOLO EN DESARROLLO - REMOVER EN PRODUCCIÓN.
    """
    try:
        # Obtener todos los carritos
        carritos = await carrito_use_cases.obtener_estadisticas_carritos()

        # Este endpoint debería ser implementado en el repositorio
        from app.infrastructure.repositories.carrito_repository_impl import CarritoRepositoryImpl
        from app.core.database import get_db

        # Por ahora, retornamos información para que el usuario pueda limpiar manualmente
        return {
            "message": "Endpoint temporal creado. Usa el endpoint DELETE /api/carrito/limpiar con token de autenticación.",
            "carritos_activos": carritos.get("total_carritos_activos", 0),
            "instrucciones": "Inicia sesión en el frontend y visita un endpoint que llame a limpiar carrito"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error: {str(e)}"
        )


# ========================
# Endpoints de validación de stock
# ========================

@router.get("/validar-stock", response_model=dict)
async def validar_stock_carrito(
    incluir_detalles: bool = True,
    cliente_id: int = Depends(get_current_cliente_id),
    stock_service: StockValidationService = Depends(get_stock_validation_service)
):
    """
    Valida el stock disponible para todos los productos en el carrito del cliente.

    Args:
        incluir_detalles: Si incluir detalles por producto
        cliente_id: ID del cliente (obtenido del token)

    Returns:
        Resultado de validación con información de disponibilidad
    """
    try:
        validacion = await stock_service.validar_stock_carrito(
            cliente_id,
            incluir_detalles=incluir_detalles
        )
        return validacion
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error validando stock del carrito: {str(e)}"
        )


@router.get("/stock-productos", response_model=dict)
async def obtener_stock_productos_carrito(
    forzar_refresh: bool = False,
    cliente_id: int = Depends(get_current_cliente_id),
    carrito_use_cases: CarritoUseCases = Depends(get_carrito_use_cases),
    stock_service: StockValidationService = Depends(get_stock_validation_service)
):
    """
    Obtiene el stock actual para todos los productos en el carrito del cliente.

    Args:
        forzar_refresh: Si forzar actualización ignorando cache
        cliente_id: ID del cliente (obtenido del token)

    Returns:
        Dict con stock actualizado por producto
    """
    try:
        # Obtener carrito del cliente
        carrito = await carrito_use_cases.obtener_carrito_cliente(cliente_id)
        if not carrito or not carrito.items:
            return {
                "mensaje": "Carrito vacío",
                "productos_stock": {}
            }

        # Obtener IDs de productos en el carrito
        productos_ids = [item.producto_id for item in carrito.items]

        # Obtener stock actualizado
        stocks = await stock_service.obtener_stock_actualizado(
            productos_ids,
            forzar_refresh=forzar_refresh
        )

        return {
            "mensaje": f"Stock obtenido para {len(productos_ids)} productos",
            "productos_stock": stocks,
            "cache_actualizado": forzar_refresh
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo stock de productos: {str(e)}"
        )


@router.post("/verificar-disponibilidad", response_model=dict)
async def verificar_disponibilidad_inmediata(
    productos_cantidades: List[dict],
    stock_service: StockValidationService = Depends(get_stock_validation_service)
):
    """
    Verifica disponibilidad inmediata para una lista de productos y cantidades.

    Body ejemplo:
    [
        {"producto_id": 1, "cantidad": 2},
        {"producto_id": 5, "cantidad": 1}
    ]

    Returns:
        Resultado de validación para cada producto
    """
    try:
        # Validar formato de entrada
        for item in productos_cantidades:
            if 'producto_id' not in item or 'cantidad' not in item:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cada item debe tener 'producto_id' y 'cantidad'"
                )
            if not isinstance(item['producto_id'], int) or not isinstance(item['cantidad'], int):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="producto_id y cantidad deben ser enteros"
                )
            if item['cantidad'] <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La cantidad debe ser mayor a 0"
                )

        # Validar stock múltiple
        resultado = await stock_service.validar_stock_multiple(productos_cantidades)
        return resultado

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error verificando disponibilidad: {str(e)}"
        )