"""
API endpoints para gestión de pedidos administrativos.

Este módulo maneja:
- Listado de pedidos pendientes para administradores
- Confirmación de pedidos (que registra ventas automáticamente)
- Cambio de estados de pedidos
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from typing import Optional, List
from datetime import datetime

from app.use_cases.transaccion_service import TransaccionService
from app.use_cases.pedido_use_cases import PedidoInventarioUseCase
from app.core.dependencies import (
    get_transaccion_service,
    get_pedido_inventario_use_case,
    get_current_user,
    get_database
)
from app.infrastructure.s3_storage import get_s3_storage
from app.services.notification_service import NotificationService
from app.domain.entities.user import User
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])


@router.post("/{pedido_id}/cambiar-estado", response_model=dict)
async def cambiar_estado_pedido(
    pedido_id: int,
    nuevo_estado: str,
    usuario_id: Optional[int] = Query(None, description="ID del usuario que cambia el estado"),
    transaccion_service: TransaccionService = Depends(get_transaccion_service),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case),
    db: AsyncSession = Depends(get_database)
):
    """
    Cambiar el estado de un pedido y sincronizar con la venta asociada.

    Estados válidos: EN_PREPARACION, EN_CAMINO, ENTREGADO
    """
    try:
        from app.domain.entities.pedido import EstadoPedido

        # Validar que el nuevo estado sea válido
        try:
            nuevo_estado_enum = EstadoPedido(nuevo_estado)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Estado '{nuevo_estado}' no válido"
            )

        # Obtener pedido antes del cambio
        pedido = await pedido_use_case.obtener_pedido_por_id(pedido_id)

        # Cambiar estado del pedido
        resultado = await pedido_use_case.cambiar_estado_pedido(
            pedido_id=pedido_id,
            nuevo_estado=nuevo_estado_enum,
            usuario_id=usuario_id
        )

        if not resultado:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo cambiar el estado del pedido"
            )

        # Sincronizar con la venta asociada
        await transaccion_service.sincronizar_estado_pedido_venta(
            pedido_id=pedido_id,
            nuevo_estado_pedido=nuevo_estado_enum
        )

        # Crear notificación según el nuevo estado
        try:
            notification_service = NotificationService(db)

            if nuevo_estado_enum == EstadoPedido.EN_PREPARACION:
                await notification_service.notify_pedido_en_preparacion(
                    pedido_id=pedido_id,
                    numero_pedido=pedido.numero_pedido,
                    cliente_id=pedido.cliente_id if hasattr(pedido, 'cliente_id') else None
                )
            elif nuevo_estado_enum == EstadoPedido.LISTO:
                await notification_service.notify_pedido_listo(
                    pedido_id=pedido_id,
                    numero_pedido=pedido.numero_pedido,
                    cliente_id=pedido.cliente_id if hasattr(pedido, 'cliente_id') else None
                )
            elif nuevo_estado_enum == EstadoPedido.ENTREGADO:
                await notification_service.notify_pedido_entregado(
                    pedido_id=pedido_id,
                    numero_pedido=pedido.numero_pedido,
                    cliente_id=pedido.cliente_id if hasattr(pedido, 'cliente_id') else None
                )
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error creando notificación de cambio de estado: {e}")

        return {
            "success": True,
            "message": f"Estado del pedido cambiado a {nuevo_estado} exitosamente",
            "pedido_id": pedido_id,
            "nuevo_estado": nuevo_estado
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error cambiando estado del pedido: {str(e)}"
        )


@router.get("/pendientes-validacion", response_model=List[dict])
async def obtener_pedidos_pendientes_validacion(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case)
):
    """
    Obtiene lista de pedidos pendientes de validación.

    Estos son pedidos con transferencia bancaria que ya tienen comprobante
    subido y están esperando que un administrador valide el comprobante.
    """
    try:
        from app.domain.entities.pedido import EstadoPedido

        # Obtener pedidos en estado PENDIENTE_VALIDACION
        pedidos = await pedido_use_case.obtener_pedidos_pendientes(
            page=page,
            limit=limit,
            estado=EstadoPedido.PENDIENTE_VALIDACION
        )

        # Formatear respuesta para el frontend
        pedidos_formateados = []
        for pedido in pedidos:
            # Obtener items del pedido
            items = await pedido_use_case.obtener_items_pedido(pedido.id)

            pedido_data = {
                "id": pedido.id,
                "numero_pedido": pedido.numero_pedido,
                "cliente_id": pedido.cliente_id,
                "estado": pedido.estado.value,
                "metodo_pago": pedido.metodo_pago.value if pedido.metodo_pago else None,
                "fecha_pedido": pedido.fecha_pedido.isoformat() if pedido.fecha_pedido else None,
                "subtotal": pedido.subtotal,
                "costo_envio": pedido.costo_envio,
                "total": pedido.total,
                "ruta_comprobante": pedido.ruta_comprobante,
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
                        "precio_unitario": item.precio_unitario,
                        "cantidad": item.cantidad,
                        "subtotal": item.subtotal,
                        "total": item.total
                    }
                    for item in items
                ],
                "total_productos": len(items)
            }
            pedidos_formateados.append(pedido_data)

        return pedidos_formateados

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo pedidos pendientes de validación: {str(e)}"
        )


@router.get("/", response_model=dict)
async def obtener_todos_pedidos(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    estado: Optional[str] = Query(None, description="Filtrar por estado"),
    search: Optional[str] = Query(None, description="Buscar por número de pedido, nombre o teléfono"),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case)
):
    """
    Obtiene lista de todos los pedidos con paginación (para administradores).

    Permite filtrar por estado y buscar por número de pedido, nombre o teléfono.
    """
    try:
        from app.domain.entities.pedido import EstadoPedido

        # Convertir estado si se proporciona
        estado_filtro = None
        if estado:
            try:
                estado_filtro = EstadoPedido(estado)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Estado '{estado}' no válido"
                )

        # Obtener pedidos
        pedidos = await pedido_use_case.obtener_todos_pedidos(
            page=page,
            limit=limit,
            estado=estado_filtro,
            search=search
        )

        # Formatear respuesta para el frontend
        pedidos_formateados = []
        for pedido in pedidos:
            # Obtener items del pedido
            items = await pedido_use_case.obtener_items_pedido(pedido.id)

            pedido_data = {
                "id": pedido.id,
                "numero_pedido": pedido.numero_pedido,
                "cliente_id": pedido.cliente_id,
                "estado": pedido.estado.value,
                "metodo_pago": pedido.metodo_pago.value if pedido.metodo_pago else None,
                "fecha_pedido": pedido.fecha_pedido.isoformat() if pedido.fecha_pedido else None,
                "fecha_confirmacion": pedido.fecha_confirmacion.isoformat() if pedido.fecha_confirmacion else None,
                "subtotal": pedido.subtotal,
                "costo_envio": pedido.costo_envio,
                "total": pedido.total,
                "ruta_comprobante": pedido.ruta_comprobante,
                "datos_entrega": {
                    "nombre": pedido.datos_entrega.nombre if pedido.datos_entrega else None,
                    "telefono": pedido.datos_entrega.telefono if pedido.datos_entrega else None,
                    "direccion": pedido.datos_entrega.direccion if pedido.datos_entrega else None,
                    "comentarios": pedido.datos_entrega.comentarios if pedido.datos_entrega else None
                } if pedido.datos_entrega else None,
                "comentarios_cliente": pedido.comentarios_cliente,
                "procesado_por": pedido.procesado_por,
                "productos": [
                    {
                        "id": item.producto_id,
                        "nombre": item.nombre_producto,
                        "codigo": item.codigo_producto,
                        "precio_unitario": item.precio_unitario,
                        "cantidad": item.cantidad,
                        "subtotal": item.subtotal,
                        "total": item.total
                    }
                    for item in items
                ],
                "total_productos": len(items)
            }
            pedidos_formateados.append(pedido_data)

        return {
            "pedidos": pedidos_formateados,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": len(pedidos_formateados)  # TODO: Agregar conteo total real
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo pedidos: {str(e)}"
        )


@router.get("/pendientes", response_model=List[dict])
async def obtener_pedidos_pendientes(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case)
):
    """
    Obtiene lista de pedidos pendientes de confirmación.

    Estos son pedidos que están esperando validación de comprobante
    de transferencia bancaria para ser confirmados y convertidos en ventas.
    """
    try:
        # Obtener pedidos en estado PENDIENTE
        pedidos = await pedido_use_case.obtener_pedidos_pendientes(page=page, limit=limit)

        # Formatear respuesta para el frontend
        pedidos_formateados = []
        for pedido in pedidos:
            # Obtener items del pedido
            items = await pedido_use_case.obtener_items_pedido(pedido.id)

            pedido_data = {
                "id": pedido.id,
                "numero_pedido": pedido.numero_pedido,
                "cliente_id": pedido.cliente_id,
                "estado": pedido.estado.value,
                "metodo_pago": pedido.metodo_pago.value if pedido.metodo_pago else None,
                "fecha_pedido": pedido.fecha_pedido.isoformat() if pedido.fecha_pedido else None,
                "subtotal": pedido.subtotal,
                "costo_envio": pedido.costo_envio,
                "total": pedido.total,
                "ruta_comprobante": pedido.ruta_comprobante,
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
                        "precio_unitario": item.precio_unitario,
                        "cantidad": item.cantidad,
                        "subtotal": item.subtotal,
                        "total": item.total
                    }
                    for item in items
                ],
                "total_productos": len(items)
            }
            pedidos_formateados.append(pedido_data)

        return pedidos_formateados

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo pedidos pendientes: {str(e)}"
        )


@router.post("/{pedido_id}/confirmar", response_model=dict)
async def confirmar_pedido(
    pedido_id: int,
    usuario_id: Optional[int] = Query(None, description="ID del usuario que confirma"),
    transaccion_service: TransaccionService = Depends(get_transaccion_service),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case),
    db: AsyncSession = Depends(get_database)
):
    """
    Confirma un pedido pendiente y registra la venta automáticamente.

    Este endpoint:
    1. Cambia el estado del pedido de PENDIENTE a CONFIRMADO
    2. Registra la venta en el sistema administrativo
    3. Actualiza metadata (fecha de confirmación, usuario que procesó)

    Args:
        pedido_id: ID del pedido a confirmar
        usuario_id: ID del usuario administrador que confirma

    Returns:
        Resultado de la operación
    """
    try:
        # Obtener pedido antes de confirmar
        pedido = await pedido_use_case.obtener_pedido_por_id(pedido_id)

        # Confirmar pedido usando el servicio transaccional
        resultado = await transaccion_service.confirmar_pedido_completo(
            pedido_id=pedido_id,
            usuario_id=usuario_id
        )

        if resultado:
            # Notificar al cliente que su pedido fue confirmado
            try:
                notification_service = NotificationService(db)
                await notification_service.notify_pedido_confirmado(
                    pedido_id=pedido_id,
                    numero_pedido=pedido.numero_pedido,
                    cliente_email=pedido.datos_entrega.email if hasattr(pedido.datos_entrega, 'email') else None,
                    cliente_id=pedido.cliente_id if hasattr(pedido, 'cliente_id') else None
                )

                # También notificar a managers que hay un nuevo pedido online
                await notification_service.notify_pedido_recibido(
                    pedido_id=pedido_id,
                    numero_pedido=pedido.numero_pedido,
                    cliente_nombre=pedido.datos_entrega.nombre if hasattr(pedido.datos_entrega, 'nombre') else 'Cliente',
                    total=float(pedido.total) if hasattr(pedido, 'total') else 0.0
                )
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error creando notificación de confirmación: {e}")

            return {
                "success": True,
                "message": "Pedido confirmado exitosamente y venta registrada",
                "pedido_id": pedido_id,
                "venta_registrada": True
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo confirmar el pedido"
            )

    except ValueError as e:
        # Errores de validación de negocio
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        # Errores internos del servidor
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error confirmando pedido: {str(e)}"
        )


@router.post("/{pedido_id}/comprobante", response_model=dict)
async def subir_comprobante(
    pedido_id: int,
    archivo: UploadFile = File(...),
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case)
):
    """
    Sube un comprobante de transferencia para un pedido a MinIO/S3 y cambia su estado a PENDIENTE_VALIDACION.
    """
    try:
        # Verificar que el pedido existe y está en estado PENDIENTE
        pedido = await pedido_use_case.obtener_pedido_por_id(pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pedido no encontrado"
            )

        from app.domain.entities.pedido import EstadoPedido
        if pedido.estado != EstadoPedido.PENDIENTE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El pedido debe estar en estado PENDIENTE para subir comprobante. Estado actual: {pedido.estado.value}"
            )

        # Subir comprobante a MinIO/S3
        s3_service = get_s3_storage()
        comprobante_url = await s3_service.upload_comprobante(
            file=archivo,
            pedido_id=pedido_id
        )

        # Actualizar pedido con la URL del comprobante y cambiar estado
        await pedido_use_case.actualizar_comprobante_pedido(
            pedido_id=pedido_id,
            ruta_comprobante=comprobante_url,
            nuevo_estado=EstadoPedido.PENDIENTE_VALIDACION
        )

        return {
            "success": True,
            "message": "Comprobante subido exitosamente a MinIO. El pedido ahora está pendiente de validación",
            "pedido_id": pedido_id,
            "comprobante_url": comprobante_url,
            "estado": EstadoPedido.PENDIENTE_VALIDACION.value
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error subiendo comprobante: {str(e)}"
        )


@router.get("/{pedido_id}", response_model=dict)
async def obtener_pedido(
    pedido_id: int,
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case)
):
    """
    Obtiene los detalles completos de un pedido específico.
    """
    try:
        pedido = await pedido_use_case.obtener_pedido_por_id(pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pedido no encontrado"
            )

        # Obtener items del pedido
        items = await pedido_use_case.obtener_items_pedido(pedido_id)

        return {
            "id": pedido.id,
            "numero_pedido": pedido.numero_pedido,
            "cliente_id": pedido.cliente_id,
            "estado": pedido.estado.value,
            "metodo_pago": pedido.metodo_pago.value if pedido.metodo_pago else None,
            "fecha_pedido": pedido.fecha_pedido.isoformat() if pedido.fecha_pedido else None,
            "fecha_confirmacion": pedido.fecha_confirmacion.isoformat() if pedido.fecha_confirmacion else None,
            "subtotal": pedido.subtotal,
            "costo_envio": pedido.costo_envio,
            "total": pedido.total,
            "ruta_comprobante": pedido.ruta_comprobante,
            "datos_entrega": {
                "nombre": pedido.datos_entrega.nombre if pedido.datos_entrega else None,
                "telefono": pedido.datos_entrega.telefono if pedido.datos_entrega else None,
                "direccion": pedido.datos_entrega.direccion if pedido.datos_entrega else None,
                "comentarios": pedido.datos_entrega.comentarios if pedido.datos_entrega else None
            } if pedido.datos_entrega else None,
            "comentarios_cliente": pedido.comentarios_cliente,
            "procesado_por": pedido.procesado_por,
            "productos": [
                {
                    "id": item.producto_id,
                    "nombre": item.nombre_producto,
                    "codigo": item.codigo_producto,
                    "precio_unitario": item.precio_unitario,
                    "cantidad": item.cantidad,
                    "subtotal": item.subtotal,
                    "total": item.total
                }
                for item in items
            ]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo pedido: {str(e)}"
        )

@router.get("/{pedido_id}/pdf")
async def generar_pdf_pedido(
    pedido_id: int,
    pedido_use_case: PedidoInventarioUseCase = Depends(get_pedido_inventario_use_case),
    db: AsyncSession = Depends(get_database)
):
    """
    Genera el PDF del comprobante de pedido para el cliente.
    
    Args:
        pedido_id: ID del pedido
        
    Returns:
        PDF del comprobante de pedido
    """
    try:
        from fastapi.responses import Response
        from app.infrastructure.services.pdf_service import PDFService
        from app.infrastructure.repositories.cliente_repository import ClienteRepository
        from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl
        
        # Obtener pedido
        pedido = await pedido_use_case.obtener_pedido_por_id(pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pedido no encontrado"
            )
        
        # Obtener items del pedido
        items = await pedido_use_case.obtener_items_pedido(pedido_id)
        
        # Obtener información del cliente
        cliente_repo = ClienteRepository(db)
        cliente = await cliente_repo.get_by_id(pedido.cliente_id)
        cliente_nombre = None
        cliente_email = None
        if cliente:
            cliente_nombre = f"{cliente.nombre} {cliente.apellido}" if cliente.nombre and cliente.apellido else cliente.nombre
            cliente_email = cliente.correo
        
        # Obtener configuración del sistema
        config_repo = ConfiguracionRepositoryImpl(db)
        config = await config_repo.get_single()
        
        # Generar PDF
        pdf_service = PDFService()
        pdf_bytes = await pdf_service.generate_pedido_pdf(
            pedido=pedido,
            items=items,
            cliente_nombre=cliente_nombre,
            cliente_email=cliente_email,
            config=config
        )
        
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
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando PDF: {str(e)}"
        )
