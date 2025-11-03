"""
Servicio centralizado para crear notificaciones en el sistema.

Este servicio proporciona métodos helper para crear notificaciones
desde cualquier parte de la aplicación de manera fácil y consistente.
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.notificacion import (
    Notificacion,
    TipoNotificacion,
    RolNotificacion
)
from app.infrastructure.repositories.notificacion_repository_impl import NotificacionRepositoryImpl

logger = logging.getLogger(__name__)


class NotificationService:
    """Servicio para crear notificaciones de manera centralizada"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = NotificacionRepositoryImpl(db)

    async def create_notification(
        self,
        tipo: TipoNotificacion,
        titulo: str,
        mensaje: str,
        usuario_id: Optional[int] = None,
        rol: Optional[RolNotificacion] = None,
        producto_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Notificacion:
        """
        Crear una notificación genérica.

        Args:
            tipo: Tipo de notificación (info, success, warning, error, stock_bajo, stock_critico)
            titulo: Título de la notificación
            mensaje: Mensaje detallado
            usuario_id: ID del usuario destinatario (opcional si se especifica rol)
            rol: Rol destinatario (opcional si se especifica usuario_id)
            producto_id: ID del producto relacionado (opcional)
            metadata: Información adicional en formato JSON (opcional)

        Returns:
            Notificación creada
        """
        try:
            notificacion = Notificacion(
                tipo=tipo,
                titulo=titulo,
                mensaje=mensaje,
                usuario_id=usuario_id,
                rol=rol,
                producto_id=producto_id,
                metadata=metadata
            )

            notificacion_creada = await self.repo.create(notificacion)
            await self.db.commit()

            logger.info(
                f"Notificación creada: {titulo} | "
                f"Tipo: {tipo.value} | "
                f"Usuario: {usuario_id or 'N/A'} | "
                f"Rol: {rol.value if rol else 'N/A'}"
            )

            return notificacion_creada

        except Exception as e:
            logger.error(f"Error al crear notificación: {e}")
            await self.db.rollback()
            raise

    # ====================================================================
    # MÉTODOS HELPER PARA VENTAS
    # ====================================================================

    async def notify_venta_created(
        self,
        venta_id: int,
        numero_venta: str,
        cliente_nombre: str,
        total: float,
        usuario_id: int
    ) -> Notificacion:
        """Notificar cuando se crea una nueva venta"""
        return await self.create_notification(
            tipo=TipoNotificacion.SUCCESS,
            titulo=f"✅ Nueva Venta Registrada: {numero_venta}",
            mensaje=f"Se ha registrado una nueva venta para {cliente_nombre}.\n"
                    f"Total: Q{total:,.2f}",
            usuario_id=usuario_id,
            metadata={
                "venta_id": venta_id,
                "numero_venta": numero_venta,
                "cliente": cliente_nombre,
                "total": total,
                "tipo_evento": "venta_creada"
            }
        )

    async def notify_venta_autorizada(
        self,
        venta_id: int,
        numero_venta: str,
        autorizada_por: str,
        usuario_vendedor_id: int
    ) -> Notificacion:
        """Notificar al vendedor cuando su venta es autorizada"""
        return await self.create_notification(
            tipo=TipoNotificacion.SUCCESS,
            titulo=f"✅ Venta Autorizada: {numero_venta}",
            mensaje=f"Tu venta {numero_venta} ha sido autorizada por {autorizada_por}.",
            usuario_id=usuario_vendedor_id,
            metadata={
                "venta_id": venta_id,
                "numero_venta": numero_venta,
                "autorizada_por": autorizada_por,
                "tipo_evento": "venta_autorizada"
            }
        )

    async def notify_venta_rechazada(
        self,
        venta_id: int,
        numero_venta: str,
        rechazada_por: str,
        motivo: Optional[str],
        usuario_vendedor_id: int
    ) -> Notificacion:
        """Notificar al vendedor cuando su venta es rechazada"""
        mensaje = f"Tu venta {numero_venta} ha sido rechazada por {rechazada_por}."
        if motivo:
            mensaje += f"\nMotivo: {motivo}"

        return await self.create_notification(
            tipo=TipoNotificacion.WARNING,
            titulo=f"⚠️ Venta Rechazada: {numero_venta}",
            mensaje=mensaje,
            usuario_id=usuario_vendedor_id,
            metadata={
                "venta_id": venta_id,
                "numero_venta": numero_venta,
                "rechazada_por": rechazada_por,
                "motivo": motivo,
                "tipo_evento": "venta_rechazada"
            }
        )

    async def notify_venta_pendiente_autorizacion(
        self,
        venta_id: int,
        numero_venta: str,
        vendedor_nombre: str,
        total: float
    ) -> Notificacion:
        """Notificar a managers cuando hay una venta pendiente de autorización"""
        return await self.create_notification(
            tipo=TipoNotificacion.INFO,
            titulo=f"📋 Venta Pendiente de Autorización: {numero_venta}",
            mensaje=f"Nueva venta de {vendedor_nombre} requiere autorización.\n"
                    f"Total: Q{total:,.2f}",
            rol=RolNotificacion.MANAGER,
            metadata={
                "venta_id": venta_id,
                "numero_venta": numero_venta,
                "vendedor": vendedor_nombre,
                "total": total,
                "tipo_evento": "venta_pendiente_autorizacion"
            }
        )

    # ====================================================================
    # MÉTODOS HELPER PARA COMPRAS
    # ====================================================================

    async def notify_compra_created(
        self,
        compra_id: int,
        numero_compra: str,
        proveedor_nombre: str,
        total: float,
        usuario_id: int
    ) -> Notificacion:
        """Notificar cuando se crea una nueva compra"""
        return await self.create_notification(
            tipo=TipoNotificacion.SUCCESS,
            titulo=f"✅ Nueva Compra Registrada: {numero_compra}",
            mensaje=f"Se ha registrado una nueva compra a {proveedor_nombre}.\n"
                    f"Total: Q{total:,.2f}",
            usuario_id=usuario_id,
            metadata={
                "compra_id": compra_id,
                "numero_compra": numero_compra,
                "proveedor": proveedor_nombre,
                "total": total,
                "tipo_evento": "compra_creada"
            }
        )

    async def notify_compra_validada(
        self,
        compra_id: int,
        numero_compra: str,
        validada_por: str,
        usuario_comprador_id: int
    ) -> Notificacion:
        """Notificar cuando una compra es validada"""
        return await self.create_notification(
            tipo=TipoNotificacion.SUCCESS,
            titulo=f"✅ Compra Validada: {numero_compra}",
            mensaje=f"La compra {numero_compra} ha sido validada por {validada_por}.",
            usuario_id=usuario_comprador_id,
            metadata={
                "compra_id": compra_id,
                "numero_compra": numero_compra,
                "validada_por": validada_por,
                "tipo_evento": "compra_validada"
            }
        )

    async def notify_compra_pendiente_validacion(
        self,
        compra_id: int,
        numero_compra: str,
        comprador_nombre: str,
        total: float
    ) -> Notificacion:
        """Notificar a managers cuando hay una compra pendiente de validación"""
        return await self.create_notification(
            tipo=TipoNotificacion.INFO,
            titulo=f"📋 Compra Pendiente de Validación: {numero_compra}",
            mensaje=f"Nueva compra de {comprador_nombre} requiere validación.\n"
                    f"Total: Q{total:,.2f}",
            rol=RolNotificacion.MANAGER,
            metadata={
                "compra_id": compra_id,
                "numero_compra": numero_compra,
                "comprador": comprador_nombre,
                "total": total,
                "tipo_evento": "compra_pendiente_validacion"
            }
        )

    # ====================================================================
    # MÉTODOS HELPER PARA PEDIDOS ONLINE
    # ====================================================================

    async def notify_pedido_recibido(
        self,
        pedido_id: int,
        numero_pedido: str,
        cliente_nombre: str,
        total: float
    ) -> Notificacion:
        """Notificar a managers cuando se recibe un nuevo pedido online"""
        return await self.create_notification(
            tipo=TipoNotificacion.INFO,
            titulo=f"🛒 Nuevo Pedido Online: {numero_pedido}",
            mensaje=f"Nuevo pedido de {cliente_nombre}.\n"
                    f"Total: Q{total:,.2f}\n"
                    f"Requiere procesamiento.",
            rol=RolNotificacion.MANAGER,
            metadata={
                "pedido_id": pedido_id,
                "numero_pedido": numero_pedido,
                "cliente": cliente_nombre,
                "total": total,
                "tipo_evento": "pedido_recibido"
            }
        )

    async def notify_pedido_confirmado(
        self,
        pedido_id: int,
        numero_pedido: str,
        cliente_email: str,
        cliente_id: Optional[int] = None
    ) -> Notificacion:
        """Notificar al cliente cuando su pedido es confirmado"""
        return await self.create_notification(
            tipo=TipoNotificacion.SUCCESS,
            titulo=f"✅ Pedido Confirmado: {numero_pedido}",
            mensaje=f"Tu pedido {numero_pedido} ha sido confirmado y está siendo procesado.\n"
                    f"Te notificaremos cuando esté listo para entrega.",
            usuario_id=cliente_id,
            metadata={
                "pedido_id": pedido_id,
                "numero_pedido": numero_pedido,
                "cliente_email": cliente_email,
                "tipo_evento": "pedido_confirmado"
            }
        )

    async def notify_pedido_en_preparacion(
        self,
        pedido_id: int,
        numero_pedido: str,
        cliente_id: Optional[int] = None
    ) -> Notificacion:
        """Notificar al cliente cuando su pedido está en preparación"""
        return await self.create_notification(
            tipo=TipoNotificacion.INFO,
            titulo=f"📦 Pedido en Preparación: {numero_pedido}",
            mensaje=f"Tu pedido {numero_pedido} está siendo preparado.\n"
                    f"Pronto estará listo para entrega.",
            usuario_id=cliente_id,
            metadata={
                "pedido_id": pedido_id,
                "numero_pedido": numero_pedido,
                "tipo_evento": "pedido_en_preparacion"
            }
        )

    async def notify_pedido_listo(
        self,
        pedido_id: int,
        numero_pedido: str,
        cliente_id: Optional[int] = None
    ) -> Notificacion:
        """Notificar al cliente cuando su pedido está listo"""
        return await self.create_notification(
            tipo=TipoNotificacion.SUCCESS,
            titulo=f"✅ Pedido Listo: {numero_pedido}",
            mensaje=f"¡Tu pedido {numero_pedido} está listo!\n"
                    f"Puedes pasar a recogerlo.",
            usuario_id=cliente_id,
            metadata={
                "pedido_id": pedido_id,
                "numero_pedido": numero_pedido,
                "tipo_evento": "pedido_listo"
            }
        )

    async def notify_pedido_entregado(
        self,
        pedido_id: int,
        numero_pedido: str,
        cliente_id: Optional[int] = None
    ) -> Notificacion:
        """Notificar al cliente cuando su pedido es entregado"""
        return await self.create_notification(
            tipo=TipoNotificacion.SUCCESS,
            titulo=f"✅ Pedido Entregado: {numero_pedido}",
            mensaje=f"Tu pedido {numero_pedido} ha sido entregado exitosamente.\n"
                    f"¡Gracias por tu compra!",
            usuario_id=cliente_id,
            metadata={
                "pedido_id": pedido_id,
                "numero_pedido": numero_pedido,
                "tipo_evento": "pedido_entregado"
            }
        )

    async def notify_pedido_cancelado(
        self,
        pedido_id: int,
        numero_pedido: str,
        motivo: Optional[str],
        cliente_id: Optional[int] = None
    ) -> Notificacion:
        """Notificar al cliente cuando su pedido es cancelado"""
        mensaje = f"Tu pedido {numero_pedido} ha sido cancelado."
        if motivo:
            mensaje += f"\nMotivo: {motivo}"

        return await self.create_notification(
            tipo=TipoNotificacion.WARNING,
            titulo=f"❌ Pedido Cancelado: {numero_pedido}",
            mensaje=mensaje,
            usuario_id=cliente_id,
            metadata={
                "pedido_id": pedido_id,
                "numero_pedido": numero_pedido,
                "motivo": motivo,
                "tipo_evento": "pedido_cancelado"
            }
        )

    # ====================================================================
    # MÉTODOS HELPER PARA STOCK
    # ====================================================================

    async def notify_stock_bajo(
        self,
        producto_id: int,
        producto_nombre: str,
        stock_actual: int,
        umbral_minimo: int
    ) -> Notificacion:
        """Notificar a admins y managers cuando el stock está bajo"""
        return await self.create_notification(
            tipo=TipoNotificacion.STOCK_BAJO,
            titulo=f"📊 Stock Bajo: {producto_nombre}",
            mensaje=f"El producto '{producto_nombre}' tiene stock bajo.\n"
                    f"Stock actual: {stock_actual} unidades\n"
                    f"Umbral mínimo: {umbral_minimo} unidades\n"
                    f"Se recomienda reabastecer pronto.",
            rol=RolNotificacion.MANAGER,  # Enviamos a MANAGER que incluye admin
            producto_id=producto_id,
            metadata={
                "producto_id": producto_id,
                "producto_nombre": producto_nombre,
                "stock_actual": stock_actual,
                "umbral_minimo": umbral_minimo,
                "tipo_evento": "stock_bajo"
            }
        )

    async def notify_stock_critico(
        self,
        producto_id: int,
        producto_nombre: str,
        stock_actual: int,
        umbral_critico: int
    ) -> Notificacion:
        """Notificar a admins y managers cuando el stock es crítico"""
        return await self.create_notification(
            tipo=TipoNotificacion.STOCK_CRITICO,
            titulo=f"⚠️ Stock CRÍTICO: {producto_nombre}",
            mensaje=f"El producto '{producto_nombre}' tiene stock CRÍTICO.\n"
                    f"Stock actual: {stock_actual} unidades\n"
                    f"Umbral crítico: {umbral_critico} unidades\n"
                    f"Se requiere abastecimiento URGENTE.",
            rol=RolNotificacion.MANAGER,  # Enviamos a MANAGER que incluye admin
            producto_id=producto_id,
            metadata={
                "producto_id": producto_id,
                "producto_nombre": producto_nombre,
                "stock_actual": stock_actual,
                "umbral_critico": umbral_critico,
                "tipo_evento": "stock_critico"
            }
        )

    async def notify_producto_sin_stock(
        self,
        producto_id: int,
        producto_nombre: str
    ) -> Notificacion:
        """Notificar a admins cuando un producto se queda sin stock"""
        return await self.create_notification(
            tipo=TipoNotificacion.ERROR,
            titulo=f"❌ Sin Stock: {producto_nombre}",
            mensaje=f"El producto '{producto_nombre}' se ha quedado SIN STOCK.\n"
                    f"Producto no disponible para venta.",
            rol=RolNotificacion.ADMIN,
            producto_id=producto_id,
            metadata={
                "producto_id": producto_id,
                "producto_nombre": producto_nombre,
                "stock_actual": 0,
                "tipo_evento": "producto_sin_stock"
            }
        )

    # ====================================================================
    # MÉTODOS HELPER PARA SISTEMA
    # ====================================================================

    async def notify_error_sistema(
        self,
        titulo: str,
        descripcion: str,
        detalles: Optional[Dict[str, Any]] = None
    ) -> Notificacion:
        """Notificar a admins sobre errores del sistema"""
        return await self.create_notification(
            tipo=TipoNotificacion.ERROR,
            titulo=f"❌ Error del Sistema: {titulo}",
            mensaje=descripcion,
            rol=RolNotificacion.ADMIN,
            metadata={
                "tipo_evento": "error_sistema",
                "timestamp": datetime.now().isoformat(),
                **(detalles or {})
            }
        )

    async def notify_info_general(
        self,
        titulo: str,
        mensaje: str,
        rol: RolNotificacion,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Notificacion:
        """Notificación informativa general para un rol"""
        return await self.create_notification(
            tipo=TipoNotificacion.INFO,
            titulo=titulo,
            mensaje=mensaje,
            rol=rol,
            metadata=metadata
        )


# ====================================================================
# FUNCIÓN HELPER GLOBAL
# ====================================================================

async def create_notification_helper(
    db: AsyncSession,
    tipo: str,
    titulo: str,
    mensaje: str,
    usuario_id: Optional[int] = None,
    rol: Optional[str] = None,
    producto_id: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Notificacion:
    """
    Helper global para crear notificaciones desde cualquier parte.

    Args:
        db: Sesión de base de datos
        tipo: Tipo de notificación como string ('info', 'success', 'warning', 'error', etc.)
        titulo: Título de la notificación
        mensaje: Mensaje detallado
        usuario_id: ID del usuario destinatario (opcional)
        rol: Rol destinatario como string ('admin', 'manager', 'sales') (opcional)
        producto_id: ID del producto relacionado (opcional)
        metadata: Información adicional (opcional)

    Returns:
        Notificación creada

    Ejemplo de uso:
        await create_notification_helper(
            db=session,
            tipo='success',
            titulo='Operación exitosa',
            mensaje='La operación se completó correctamente',
            usuario_id=123
        )
    """
    service = NotificationService(db)

    # Convertir strings a enums
    tipo_enum = TipoNotificacion[tipo.upper()] if isinstance(tipo, str) else tipo
    rol_enum = RolNotificacion[rol.upper()] if rol and isinstance(rol, str) else None

    return await service.create_notification(
        tipo=tipo_enum,
        titulo=titulo,
        mensaje=mensaje,
        usuario_id=usuario_id,
        rol=rol_enum,
        producto_id=producto_id,
        metadata=metadata
    )
