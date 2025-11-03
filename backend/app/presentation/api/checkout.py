"""
API endpoints para el proceso de checkout con gestión integrada de inventario.

Este módulo maneja el flujo completo de checkout incluyendo:
- Validación de stock en tiempo real
- Procesamiento de pedidos con descuento automático de inventario
- Registro de ventas en el sistema administrativo
- Manejo transaccional con rollback en caso de errores
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional

logger = logging.getLogger(__name__)

from app.schemas.checkout import CheckoutCreate, CheckoutResponse
from app.use_cases.transaccion_service import TransaccionService
from app.use_cases.stock_validation_service import StockValidationService
from app.use_cases.pedido_use_cases import PedidoInventarioUseCase
from app.core.dependencies import (
    get_transaccion_service,
    get_stock_validation_service,
    get_pedido_inventario_use_case
)
from app.presentation.api.cliente_auth import verify_token

router = APIRouter(prefix="/checkout", tags=["Checkout"])
security = HTTPBearer()


async def get_current_cliente_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> int:
    """
    Dependency para obtener el ID del cliente actual desde el JWT token.
    """
    try:
        payload = verify_token(credentials.credentials)
        cliente_id = payload.get("sub")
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
# Endpoints principales de checkout
# ========================

@router.post("/procesar", response_model=CheckoutResponse)
async def procesar_checkout_completo(
    checkout_data: CheckoutCreate,
    cliente_id: int = Depends(get_current_cliente_id),
    transaccion_service: TransaccionService = Depends(get_transaccion_service)
):
    """
    Procesa un checkout completo con gestión automática de inventario.

    Este endpoint maneja el flujo completo:
    1. Valida stock disponible para todos los productos del carrito
    2. Crea el pedido
    3. Descuenta inventario automáticamente
    4. Registra venta (si el pedido se confirma inmediatamente)
    5. Limpia el carrito

    Todo en una sola transacción atómica - si algo falla, se revierte todo.
    """
    try:
        # Procesar checkout completo usando el servicio transaccional
        pedido = await transaccion_service.procesar_checkout_completo(
            cliente_id,
            checkout_data
        )

        # Mapear a response usando el schema existente
        return CheckoutResponse(
            success=True,
            message="Checkout procesado exitosamente",
            data={
                "pedido_id": pedido.id,
                "numero_pedido": pedido.numero_pedido,
                "estado": pedido.estado.value,
                "total": pedido.total,
                "inventario_actualizado": True,
                "venta_registrada": (pedido.estado.value == "CONFIRMADO")
            }
        )

    except ValueError as e:
        # Errores de validación de negocio
        error_message = str(e)
        if "stock insuficiente" in error_message.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Stock insuficiente: {error_message}"
            )
        elif "carrito vacío" in error_message.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El carrito está vacío"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_message
            )
    except Exception as e:
        # Errores internos del servidor
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error procesando checkout: {str(e)}"
        )


@router.get("/validar-antes-procesar")
async def validar_antes_de_procesar(
    cliente_id: int = Depends(get_current_cliente_id),
    stock_service: StockValidationService = Depends(get_stock_validation_service)
):
    """
    Valida el carrito antes de procesar el checkout.

    Útil para verificar disponibilidad antes de mostrar el formulario de checkout
    al usuario, evitando sorpresas al momento de procesar.
    """
    try:
        validacion = await stock_service.validar_stock_carrito(
            cliente_id,
            incluir_detalles=True
        )

        return {
            "carrito_valido": validacion['valido'],
            "mensaje": validacion['mensaje'],
            "productos_validados": validacion['items_validados'],
            "productos_sin_stock": validacion['productos_sin_stock'],
            "detalles": validacion.get('detalles', []),
            "puede_proceder": validacion['valido'] and validacion['items_validados'] > 0
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error validando carrito: {str(e)}"
        )


@router.get("/mis-pedidos")
async def obtener_mis_pedidos(
    page: int = 1,
    limit: int = 20,
    cliente_id: int = Depends(get_current_cliente_id),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case)
):
    """
    Obtiene la lista de pedidos del cliente autenticado.

    Retorna los pedidos del cliente con paginación y detalles completos
    incluyendo productos, estado, fechas y información de entrega.
    """
    try:
        # Obtener pedidos del cliente
        pedidos = await pedido_use_case.obtener_pedidos_cliente(
            cliente_id=cliente_id,
            page=page,
            limit=limit
        )

        # Formatear respuesta para el frontend
        pedidos_formateados = []
        for pedido in pedidos:
            # Obtener items del pedido
            items = await pedido_use_case.obtener_items_pedido(pedido.id)

            pedido_data = {
                "id": pedido.id,
                "numero_pedido": pedido.numero_pedido,
                "estado": pedido.estado.value,
                "fecha_creacion": pedido.fecha_pedido.isoformat() if pedido.fecha_pedido else None,
                "fecha_confirmacion": pedido.fecha_confirmacion.isoformat() if pedido.fecha_confirmacion else None,
                "subtotal": pedido.subtotal,
                "costo_envio": pedido.costo_envio,
                "total": pedido.total,
                "metodo_pago": pedido.metodo_pago.value if pedido.metodo_pago else None,
                "datos_entrega": {
                    "nombre": pedido.datos_entrega.nombre if pedido.datos_entrega else None,
                    "telefono": pedido.datos_entrega.telefono if pedido.datos_entrega else None,
                    "direccion": pedido.datos_entrega.direccion if pedido.datos_entrega else None,
                    "comentarios": pedido.datos_entrega.comentarios if pedido.datos_entrega else None
                } if pedido.datos_entrega else None,
                "comentarios_cliente": pedido.comentarios_cliente,
                "productos": [
                    {
                        "id": item.producto_id,
                        "nombre": item.nombre_producto,
                        "codigo": item.codigo_producto,
                        "imagen": item.imagen_url,
                        "precio_unitario": item.precio_unitario,
                        "cantidad": item.cantidad,
                        "subtotal": item.subtotal,
                        "total": item.total
                    }
                    for item in items
                ]
            }
            pedidos_formateados.append(pedido_data)

        return pedidos_formateados

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo pedidos: {str(e)}"
        )

@router.get("/pedido/{pedido_id}/pdf")
async def descargar_comprobante_pedido(
    pedido_id: int,
    cliente_id: int = Depends(get_current_cliente_id),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case)
):
    """
    Descarga el comprobante PDF de un pedido del cliente autenticado.
    
    Args:
        pedido_id: ID del pedido
        cliente_id: ID del cliente autenticado (automático desde token)
        
    Returns:
        PDF del comprobante de pedido
    """
    try:
        logger.info(f"📄 Iniciando generación de PDF para pedido {pedido_id}, cliente {cliente_id}")

        from fastapi.responses import Response
        from app.infrastructure.services.pdf_service import PDFService
        from app.infrastructure.repositories.cliente_repository_impl import ClienteRepositoryImpl
        from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl
        from app.core.database import get_database

        # Obtener pedido
        logger.info(f"🔍 Obteniendo pedido {pedido_id}")
        pedido = await pedido_use_case.obtener_pedido_por_id(pedido_id)
        if not pedido:
            logger.warning(f"⚠️ Pedido {pedido_id} no encontrado")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pedido no encontrado"
            )

        logger.info(f"✅ Pedido encontrado: {pedido.numero_pedido}, estado: {pedido.estado}")

        # Verificar que el pedido pertenece al cliente autenticado
        if pedido.cliente_id != cliente_id:
            logger.warning(f"⚠️ Cliente {cliente_id} intentó acceder a pedido {pedido_id} de cliente {pedido.cliente_id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para acceder a este pedido"
            )

        # Obtener items del pedido
        logger.info(f"📦 Obteniendo items del pedido {pedido_id}")
        items = await pedido_use_case.obtener_items_pedido(pedido_id)
        logger.info(f"✅ {len(items)} items encontrados")

        # Obtener información del cliente
        logger.info(f"👤 Obteniendo información del cliente {pedido.cliente_id}")
        async for db_session in get_database():
            cliente_repo = ClienteRepositoryImpl(db_session)
            cliente = await cliente_repo.get_by_id(pedido.cliente_id)
            cliente_nombre = None
            cliente_email = None
            if cliente:
                # Cliente tiene 'nombres' (plural), 'apellidos' (plural), y 'email'
                cliente_nombre = cliente.nombre_completo or f"{cliente.nombres or ''} {cliente.apellidos or ''}".strip() or None
                cliente_email = cliente.email
                logger.info(f"✅ Cliente: {cliente_nombre}, Email: {cliente_email}")
            else:
                logger.warning(f"⚠️ No se encontró información del cliente {pedido.cliente_id}")

            # Obtener configuración del sistema
            logger.info("⚙️ Obteniendo configuración del sistema")
            config_repo = ConfiguracionRepositoryImpl(db_session)
            config = await config_repo.get_single()
            if config:
                logger.info(f"✅ Configuración obtenida: {config.nombre_empresa}")
            else:
                logger.warning("⚠️ No se encontró configuración del sistema")
            break

        # Generar PDF
        logger.info("🖨️ Generando PDF del comprobante")
        pdf_service = PDFService()
        pdf_bytes = await pdf_service.generate_pedido_pdf(
            pedido=pedido,
            items=items,
            cliente_nombre=cliente_nombre,
            cliente_email=cliente_email,
            config=config
        )

        logger.info(f"✅ PDF generado exitosamente ({len(pdf_bytes)} bytes)")

        # Retornar PDF
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=comprobante-pedido-{pedido.numero_pedido or pedido_id}.pdf"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error generando PDF para pedido {pedido_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando PDF: {str(e)}"
        )
