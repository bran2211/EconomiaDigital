"""
Servicio de monitoreo automático de stock.

Este servicio se ejecuta periódicamente para:
1. Revisar productos con umbrales configurados
2. Generar notificaciones cuando el stock baja del umbral
3. Evitar spam de notificaciones usando cooldown
"""

import logging
from datetime import datetime, timedelta
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.producto_umbral_stock import ProductoUmbralStock
from app.infrastructure.repositories.producto_umbral_stock_repository_impl import ProductoUmbralStockRepositoryImpl
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class StockMonitorService:
    """
    Servicio para monitorear automáticamente los niveles de stock
    y generar notificaciones cuando sea necesario.
    """

    def __init__(
        self,
        session: AsyncSession,
        cooldown_minutes: int = 60  # No notificar más de una vez por hora por defecto
    ):
        self.session = session
        self.cooldown_minutes = cooldown_minutes
        self.umbral_repo = ProductoUmbralStockRepositoryImpl(session)
        self.notif_service = NotificationService(session)

    async def check_and_notify(self) -> dict:
        """
        Ejecutar revisión de stock y generar notificaciones.

        Returns:
            dict: Estadísticas de la ejecución
                - productos_revisados: Total de productos revisados
                - notificaciones_creadas: Notificaciones generadas
                - productos_stock_bajo: Productos con stock bajo
                - productos_stock_critico: Productos con stock crítico
        """
        try:
            logger.info("=== INICIANDO MONITOREO DE STOCK ===")

            stats = {
                "productos_revisados": 0,
                "notificaciones_creadas": 0,
                "productos_stock_bajo": 0,
                "productos_stock_critico": 0
            }

            # Obtener productos con stock bajo y crítico
            logger.info("Consultando productos con stock bajo...")
            productos_bajo = await self.umbral_repo.get_productos_con_stock_bajo()
            logger.info(f"Productos con stock bajo encontrados: {len(productos_bajo)}")
            for p in productos_bajo:
                logger.info(f"  - Producto ID {p[0]}: {p[1]} | Stock: {p[2]} | Umbral mín: {p[3]} | Umbral crit: {p[4]}")

            logger.info("Consultando productos con stock crítico...")
            productos_critico = await self.umbral_repo.get_productos_con_stock_critico()
            logger.info(f"Productos con stock crítico encontrados: {len(productos_critico)}")
            for p in productos_critico:
                logger.info(f"  - Producto ID {p[0]}: {p[1]} | Stock: {p[2]} | Umbral crit: {p[4]}")

            stats["productos_revisados"] = len(set([p[0] for p in productos_bajo + productos_critico]))
            stats["productos_stock_bajo"] = len(productos_bajo) - len(productos_critico)
            stats["productos_stock_critico"] = len(productos_critico)

            # Procesar productos con stock crítico
            logger.info(f"Procesando {len(productos_critico)} productos con stock crítico...")
            for producto_data in productos_critico:
                logger.info(f"Intentando notificar stock crítico para producto {producto_data[0]}")
                notificacion_creada = await self._notificar_stock_critico(producto_data)
                if notificacion_creada:
                    stats["notificaciones_creadas"] += 1
                    logger.info(f"  ✓ Notificación crítica creada para producto {producto_data[0]}")
                else:
                    logger.info(f"  ⏭️  Notificación omitida (cooldown o config) para producto {producto_data[0]}")

            # Procesar productos con stock bajo (que no estén en crítico)
            productos_critico_ids = {p[0] for p in productos_critico}
            productos_solo_bajo = [p for p in productos_bajo if p[0] not in productos_critico_ids]
            logger.info(f"Procesando {len(productos_solo_bajo)} productos con stock bajo (no crítico)...")

            for producto_data in productos_solo_bajo:
                logger.info(f"Intentando notificar stock bajo para producto {producto_data[0]}")
                notificacion_creada = await self._notificar_stock_bajo(producto_data)
                if notificacion_creada:
                    stats["notificaciones_creadas"] += 1
                    logger.info(f"  ✓ Notificación de stock bajo creada para producto {producto_data[0]}")
                else:
                    logger.info(f"  ⏭️  Notificación omitida (cooldown o config) para producto {producto_data[0]}")

            # Commit de todas las operaciones
            await self.session.commit()

            logger.info("=== MONITOREO COMPLETADO ===")
            logger.info(
                f"Resumen: {stats['productos_revisados']} productos revisados, "
                f"{stats['notificaciones_creadas']} notificaciones creadas, "
                f"{stats['productos_stock_bajo']} stock bajo, "
                f"{stats['productos_stock_critico']} stock crítico"
            )

            return stats

        except Exception as e:
            logger.error(f"❌ ERROR en monitoreo de stock: {e}", exc_info=True)
            await self.session.rollback()
            raise

    async def _notificar_stock_critico(self, producto_data: tuple) -> bool:
        """
        Crear notificación de stock crítico para un producto.

        Args:
            producto_data: Tupla (producto_id, nombre, stock_actual, umbral_min, umbral_crit)

        Returns:
            True si se creó la notificación, False si no
        """
        producto_id, nombre, stock_actual, umbral_min, umbral_crit = producto_data

        # Obtener umbral para verificar cooldown
        umbral = await self.umbral_repo.get_by_producto(producto_id)

        if not umbral:
            logger.warning(f"⚠️  Umbral no encontrado para producto {producto_id}")
            return False

        # Verificar cooldown
        if not self._puede_notificar(umbral):
            logger.info(
                f"⏰ Cooldown activo para producto {producto_id}, "
                f"última notificación: {umbral.ultima_notificacion}"
            )
            return False

        logger.info(f"📧 Creando notificación de stock crítico para producto {producto_id}")

        # Crear notificación usando el servicio centralizado
        await self.notif_service.notify_stock_critico(
            producto_id=producto_id,
            producto_nombre=nombre,
            stock_actual=stock_actual,
            umbral_critico=umbral_crit
        )

        # Actualizar fecha de última notificación
        await self.umbral_repo.actualizar_fecha_notificacion(umbral.id)

        logger.info(f"✅ Notificación de stock crítico creada para producto {producto_id} ({nombre})")
        return True

    async def _notificar_stock_bajo(self, producto_data: tuple) -> bool:
        """
        Crear notificación de stock bajo para un producto.

        Args:
            producto_data: Tupla (producto_id, nombre, stock_actual, umbral_min, umbral_crit)

        Returns:
            True si se creó la notificación, False si no
        """
        producto_id, nombre, stock_actual, umbral_min, umbral_crit = producto_data

        # Obtener umbral para verificar cooldown
        umbral = await self.umbral_repo.get_by_producto(producto_id)

        if not umbral:
            logger.warning(f"⚠️  Umbral no encontrado para producto {producto_id}")
            return False

        # Verificar cooldown
        if not self._puede_notificar(umbral):
            logger.info(
                f"⏰ Cooldown activo para producto {producto_id}, "
                f"última notificación: {umbral.ultima_notificacion}"
            )
            return False

        logger.info(f"📧 Creando notificación de stock bajo para producto {producto_id}")

        # Crear notificación usando el servicio centralizado
        await self.notif_service.notify_stock_bajo(
            producto_id=producto_id,
            producto_nombre=nombre,
            stock_actual=stock_actual,
            umbral_minimo=umbral_min
        )

        # Actualizar fecha de última notificación
        await self.umbral_repo.actualizar_fecha_notificacion(umbral.id)

        logger.info(f"✅ Notificación de stock bajo creada para producto {producto_id} ({nombre})")
        return True

    def _puede_notificar(self, umbral: ProductoUmbralStock) -> bool:
        """
        Verificar si se puede notificar (cooldown).

        Args:
            umbral: Umbral del producto

        Returns:
            True si puede notificar, False si está en cooldown
        """
        if not umbral.notificar_al_llegar:
            return False

        if umbral.ultima_notificacion is None:
            return True

        tiempo_transcurrido = datetime.now() - umbral.ultima_notificacion
        cooldown = timedelta(minutes=self.cooldown_minutes)

        return tiempo_transcurrido >= cooldown


async def run_stock_monitor(session: AsyncSession, cooldown_minutes: int = 60) -> dict:
    """
    Función helper para ejecutar el monitoreo de stock.

    Args:
        session: Sesión de base de datos
        cooldown_minutes: Minutos de cooldown entre notificaciones

    Returns:
        dict: Estadísticas de la ejecución
    """
    monitor = StockMonitorService(session, cooldown_minutes)
    return await monitor.check_and_notify()
