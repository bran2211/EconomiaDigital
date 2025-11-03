"""
Servicio de transacciones para operaciones atómicas complejas.

Este servicio coordina múltiples repositorios en transacciones que requieren
atomicidad, como la creación de pedidos con descuento de inventario y registro de ventas.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.pedido import Pedido, PedidoItem, EstadoPedido
from app.domain.entities.venta import Venta, DetalleVenta, EstadoVentaEnum, TipoVentaEnum
from app.domain.entities.carrito import Carrito
from app.domain.repositories.pedido_repository import PedidoRepository, PedidoItemRepository
from app.domain.repositories.producto_repository import ProductoRepository
from app.domain.repositories.venta_repository import VentaRepository
from app.domain.repositories.carrito_repository import CarritoRepository
from app.schemas.checkout import CheckoutCreate, MetodoPagoEnum


class TransaccionService:
    """
    Servicio para coordinar transacciones atómicas complejas.

    Maneja operaciones que involucran múltiples entidades y requieren
    consistencia transaccional.
    """

    def __init__(
        self,
        session: AsyncSession,
        pedido_repository: PedidoRepository,
        item_repository: PedidoItemRepository,
        producto_repository: ProductoRepository,
        venta_repository: VentaRepository,
        carrito_repository: CarritoRepository
    ):
        self.session = session
        self.pedido_repository = pedido_repository
        self.item_repository = item_repository
        self.producto_repository = producto_repository
        self.venta_repository = venta_repository
        self.carrito_repository = carrito_repository

    async def procesar_checkout_completo(
        self,
        cliente_id: int,
        checkout_data: CheckoutCreate
    ) -> Pedido:
        """
        Procesa un checkout completo en una sola transacción atómica.

        Esta operación incluye:
        1. Validación de stock
        2. Creación del pedido
        3. Descuento de inventario
        4. Registro de venta (si aplica)
        5. Limpieza del carrito

        Args:
            cliente_id: ID del cliente
            checkout_data: Datos del checkout

        Returns:
            Pedido creado y procesado

        Raises:
            ValueError: Si falla alguna validación o operación
        """
        try:
            # 1. Obtener y validar carrito
            carrito = await self.carrito_repository.get_by_cliente_id(cliente_id)
            if not carrito or not carrito.items:
                raise ValueError("El carrito está vacío")

            # 2. Preparar datos para validación de stock
            productos_cantidades = [
                {
                    'producto_id': item.producto_id,
                    'cantidad': item.cantidad
                }
                for item in carrito.items
            ]

            # 3. Validar stock disponible
            stock_validado = await self._validar_stock_multiple(productos_cantidades)
            if not stock_validado['valido']:
                productos_sin_stock = stock_validado['productos_sin_stock']
                raise ValueError(f"Stock insuficiente para: {', '.join(productos_sin_stock)}")

            # 4. Crear pedido base
            pedido = await self._crear_pedido_base(cliente_id, carrito, checkout_data)

            # 5. Crear items del pedido
            items_creados = await self._crear_items_pedido(pedido, carrito.items)

            # 6. Descontar inventario de forma atómica
            inventario_descontado = await self.producto_repository.descontar_multiple_stock(productos_cantidades)
            if not inventario_descontado:
                # Si falla el descuento, no reversar el pedido aquí ya que cada repo maneja sus transacciones
                raise ValueError("Error al descontar inventario - stock insuficiente o problema de concurrencia")

            # 7. Si el pedido está confirmado inmediatamente, registrar venta
            if pedido.estado == EstadoPedido.CONFIRMADO:
                await self._registrar_venta_desde_pedido(pedido, items_creados)

            # 8. Limpiar carrito
            await self.carrito_repository.limpiar_carrito(carrito.id)

            # 9. Commit final para asegurar que todos los cambios se persistan
            await self.session.commit()

            # 10. Preparar pedido completo para retorno
            pedido.items = items_creados

            return pedido

        except Exception as e:
            # Rollback en caso de error
            await self.session.rollback()
            raise ValueError(f"Error procesando checkout: {str(e)}")

    async def confirmar_pedido_completo(
        self,
        pedido_id: int,
        usuario_id: Optional[int] = None
    ) -> bool:
        """
        Confirma un pedido y registra la venta en una transacción atómica.

        Args:
            pedido_id: ID del pedido a confirmar
            usuario_id: ID del usuario que confirma

        Returns:
            True si la confirmación fue exitosa

        Raises:
            ValueError: Si el pedido no puede ser confirmado
        """
        try:
            # 1. Obtener pedido
            pedido = await self.pedido_repository.obtener_por_id(pedido_id)
            if not pedido:
                raise ValueError("Pedido no encontrado")

            if pedido.estado == EstadoPedido.CONFIRMADO:
                # Si ya está confirmado, verificar si tiene venta asociada
                from sqlalchemy import text
                result = await self.session.execute(
                    text("SELECT COUNT(*) FROM ventas WHERE pedido_id = :pedido_id"),
                    {"pedido_id": pedido_id}
                )
                tiene_venta = result.scalar() > 0
                if tiene_venta:
                    return True
                # Si no tiene venta, continuar para crearla

            if pedido.estado != EstadoPedido.CONFIRMADO and not pedido.puede_cambiar_estado(EstadoPedido.CONFIRMADO):
                raise ValueError(f"No se puede confirmar pedido en estado {pedido.estado}")

            # 2. Obtener items del pedido
            items = await self.item_repository.obtener_items_pedido(pedido_id)
            if not items:
                raise ValueError(f"El pedido {pedido_id} no tiene items")

            # 3. Actualizar pedido con metadata ANTES de cambiar estado
            pedido.fecha_confirmacion = datetime.now()
            pedido.procesado_por = usuario_id
            pedido.items = items  # Asegurar que tenga los items cargados

            # 4. Cambiar estado del pedido si no está confirmado
            if pedido.estado != EstadoPedido.CONFIRMADO:
                resultado = await self.pedido_repository.cambiar_estado(pedido_id, EstadoPedido.CONFIRMADO)
                if not resultado:
                    raise ValueError("Error cambiando estado del pedido")
                pedido.estado = EstadoPedido.CONFIRMADO

            # 5. Actualizar metadata del pedido
            await self.pedido_repository.actualizar_pedido(pedido)

            # 6. Registrar venta
            await self._registrar_venta_desde_pedido(pedido, items)

            # 7. Commit de la transacción
            await self.session.commit()

            return True

        except Exception as e:
            await self.session.rollback()
            import traceback
            error_details = traceback.format_exc()
            print(f"Error en confirmar_pedido_completo:")
            print(f"  Error: {e}")
            print(f"  Traceback:\n{error_details}")
            raise ValueError(f"Error confirmando pedido: {str(e)}")

    async def cancelar_pedido_completo(
        self,
        pedido_id: int,
        motivo: Optional[str] = None,
        usuario_id: Optional[int] = None
    ) -> bool:
        """
        Cancela un pedido y revierte el inventario en una transacción atómica.

        Args:
            pedido_id: ID del pedido a cancelar
            motivo: Motivo de la cancelación
            usuario_id: ID del usuario que cancela

        Returns:
            True si la cancelación fue exitosa
        """
        try:
            # 1. Obtener pedido
            pedido = await self.pedido_repository.obtener_por_id(pedido_id)
            if not pedido:
                raise ValueError("Pedido no encontrado")

            if pedido.estado == EstadoPedido.CANCELADO:
                return True  # Ya está cancelado

            if not pedido.puede_cambiar_estado(EstadoPedido.CANCELADO):
                raise ValueError(f"No se puede cancelar pedido en estado {pedido.estado}")

            # 2. Obtener items del pedido
            items = await self.item_repository.obtener_items_pedido(pedido_id)

            # 3. Revertir inventario
            for item in items:
                await self.producto_repository.revertir_stock(item.producto_id, item.cantidad)

            # 4. Cambiar estado del pedido
            resultado = await self.pedido_repository.cambiar_estado(pedido_id, EstadoPedido.CANCELADO)
            if not resultado:
                raise ValueError("Error cambiando estado del pedido")

            return True

        except Exception as e:
            raise ValueError(f"Error cancelando pedido: {str(e)}")

    # =============================
    # Métodos privados de ayuda
    # =============================

    async def _validar_stock_multiple(self, productos_cantidades: List[Dict[str, int]]) -> Dict[str, Any]:
        """Valida stock para múltiples productos y retorna resultado detallado."""
        stock_disponible = await self.producto_repository.verificar_multiples_stocks(productos_cantidades)

        productos_sin_stock = []
        for item_data in productos_cantidades:
            producto_id = item_data['producto_id']
            if not stock_disponible.get(producto_id, False):
                # Obtener nombre del producto para error más descriptivo
                # Por ahora usamos el ID, se podría mejorar obteniendo el nombre
                productos_sin_stock.append(f"Producto ID {producto_id}")

        return {
            'valido': len(productos_sin_stock) == 0,
            'productos_sin_stock': productos_sin_stock,
            'stock_detalle': stock_disponible
        }

    async def _crear_pedido_base(
        self,
        cliente_id: int,
        carrito: Carrito,
        checkout_data: CheckoutCreate
    ) -> Pedido:
        """Crea el pedido base con todos los datos necesarios."""
        from app.domain.entities.pedido import DatosEntrega, MetodoPago

        # Generar número único de pedido
        numero_pedido = await self.pedido_repository.generar_numero_pedido()

        # Calcular totales
        subtotal = int(sum(item.subtotal * 100 for item in carrito.items))
        shipping_threshold = 15000  # Q150.00 en centavos
        costo_envio = 2500 if subtotal < shipping_threshold else 0  # Q25.00
        total = subtotal + costo_envio

        # Crear datos de entrega
        datos_entrega = DatosEntrega(
            nombre=checkout_data.nombre,
            telefono=checkout_data.telefono,
            direccion=checkout_data.direccion,
            comentarios=checkout_data.comentarios
        )

        # Determinar estado inicial
        estado_inicial = (
            EstadoPedido.CONFIRMADO
            if checkout_data.metodo_pago == MetodoPagoEnum.CONTRAENTREGA
            else EstadoPedido.PENDIENTE
        )

        # Crear pedido
        pedido = Pedido(
            numero_pedido=numero_pedido,
            cliente_id=cliente_id,
            estado=estado_inicial,
            metodo_pago=MetodoPago(checkout_data.metodo_pago.value),
            datos_entrega=datos_entrega,
            subtotal=subtotal,
            costo_envio=costo_envio,
            total=total,
            comentarios_cliente=checkout_data.comentarios,
            fecha_pedido=datetime.now()
        )

        # Guardar pedido
        return await self.pedido_repository.crear_pedido(pedido)

    async def _crear_items_pedido(self, pedido: Pedido, carrito_items: List) -> List[PedidoItem]:
        """Crea todos los items del pedido."""
        items_creados = []

        for carrito_item in carrito_items:
            precio_centavos = int(carrito_item.precio_unitario * 100)
            subtotal_centavos = int(carrito_item.subtotal * 100)

            pedido_item = PedidoItem(
                pedido_id=pedido.id,
                producto_id=carrito_item.producto_id,
                nombre_producto=carrito_item.nombre_producto,
                codigo_producto=carrito_item.codigo_producto,
                imagen_url=carrito_item.imagen_url,
                precio_unitario=precio_centavos,
                cantidad=carrito_item.cantidad,
                subtotal=subtotal_centavos,
                total=subtotal_centavos
            )

            item_creado = await self.item_repository.crear_item(pedido_item)
            items_creados.append(item_creado)

        return items_creados

    async def _registrar_venta_desde_pedido(self, pedido: Pedido, items: List[PedidoItem]) -> None:
        """Registra una venta en el sistema administrativo basada en un pedido."""
        try:
            # Generar número de venta en formato correcto YYYYMM0000000001
            fecha_venta = pedido.fecha_confirmacion or datetime.now()
            numero_venta = await self._generar_numero_venta(fecha_venta)

            # Obtener ID del usuario sistema_online si no hay procesado_por
            vendedor_id = pedido.procesado_por
            if not vendedor_id:
                vendedor_id = await self._get_sistema_online_user_id()

            # Obtener caja online abierta o crearla/abrirla si no existe
            caja_id = await self._get_or_create_caja_online()

            # Calcular totales del pedido en quetzales (convertir de centavos)
            from decimal import Decimal
            from app.domain.entities.venta import OrigenVentaEnum

            subtotal_pedido = Decimal(str(pedido.subtotal / 100))
            total_pedido = Decimal(str(pedido.total / 100))

            # Crear venta principal con estado VALIDADO (para ventas online confirmadas)
            venta = Venta(
                numero_venta=numero_venta,
                cliente_id=pedido.cliente_id,
                vendedor_id=vendedor_id,  # Usuario sistema_online para tienda online
                sucursal_id=1,  # Sucursal principal por defecto
                caja_id=caja_id,  # Caja online abierta
                fecha_venta=fecha_venta,
                estado=EstadoVentaEnum.VALIDADO,  # Ventas online ya validadas por el pago
                tipo_venta=TipoVentaEnum.CONTADO,   # Ventas online son contado/transferencia
                origen_venta=OrigenVentaEnum.ONLINE,  # Marcar como venta online
                pedido_id=pedido.id,  # Relacionar con el pedido
                subtotal=subtotal_pedido,  # Establecer subtotal correctamente
                total=total_pedido,        # Establecer total correctamente
                observaciones=f"Venta automática desde pedido #{pedido.numero_pedido}",
                created_by=pedido.procesado_por
            )

            venta_creada = await self.venta_repository.crear_venta(venta)

            # Crear detalles de venta
            for item in items:
                # Convertir de centavos a quetzales para los cálculos
                precio_unitario_decimal = Decimal(str(item.precio_unitario / 100))
                cantidad_decimal = Decimal(str(item.cantidad))

                detalle = DetalleVenta(
                    venta_id=venta_creada.id,
                    producto_id=item.producto_id,
                    descripcion_producto=item.nombre_producto,
                    cantidad=cantidad_decimal,
                    precio_unitario=precio_unitario_decimal
                )
                await self.venta_repository.crear_detalle_venta(detalle)

            # IMPORTANTE: Registrar movimientos en kardex para ventas online
            # NOTA: El stock ya fue descontado en el checkout, así que solo registramos en kardex
            try:
                await self._registrar_movimientos_kardex_sin_modificar_stock(
                    venta_id=venta_creada.id,
                    numero_venta=venta_creada.numero_venta,
                    sucursal_id=venta_creada.sucursal_id,
                    vendedor_id=vendedor_id,
                    items=items
                )
                print(f"✓ Movimientos de kardex registrados para venta {venta_creada.numero_venta}")
            except Exception as e:
                print(f"⚠ Error registrando movimientos en kardex para venta {venta_creada.id}: {e}")
                # No fallar la transacción, solo logear el error

            try:
                await self.venta_repository.marcar_caja_procesada(venta_creada.id)
                print(f"✓ Caja procesada automáticamente para venta {venta_creada.numero_venta}")
            except Exception as e:
                print(f"⚠ Error procesando caja para venta {venta_creada.id}: {e}")
                # No fallar la transacción, solo logear

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error registrando venta para pedido {pedido.id}:")
            print(f"  Error: {e}")
            print(f"  Traceback:\n{error_details}")
            # Importante: en este contexto transaccional, el error debe propagarse
            raise ValueError(f"Error registrando venta: {str(e)}")

    async def _generar_numero_venta(self, fecha_venta: datetime) -> str:
        """Genera un número de venta único en formato YYYYMM0000000001."""
        # Obtener año y mes de la fecha
        año_mes = fecha_venta.strftime("%Y%m")

        # Buscar el último número de venta del mismo mes
        from sqlalchemy import text
        query = text("""
            SELECT numero_venta
            FROM ventas
            WHERE numero_venta LIKE :patron
            ORDER BY numero_venta DESC
            LIMIT 1
        """)

        patron = f"{año_mes}%"
        result = await self.session.execute(query, {"patron": patron})
        ultimo_numero = result.scalar()

        if ultimo_numero:
            # Extraer el número secuencial y incrementar
            secuencial_actual = int(ultimo_numero[-10:])  # Últimos 10 dígitos
            nuevo_secuencial = secuencial_actual + 1
        else:
            # Primer número del mes
            nuevo_secuencial = 1

        # Formatear el nuevo número con 10 dígitos
        numero_secuencial = f"{nuevo_secuencial:010d}"
        numero_venta = f"{año_mes}{numero_secuencial}"

        return numero_venta

    async def _get_sistema_online_user_id(self) -> int:
        """Obtiene el ID del usuario sistema_online para ventas de tienda online."""
        from sqlalchemy import text

        # Buscar usuario sistema_online activo
        query = text("""
            SELECT id
            FROM users
            WHERE username = 'sistema_online'
            AND is_active = 1
            AND deleted_at IS NULL
            LIMIT 1
        """)

        result = await self.session.execute(query)
        user_id = result.scalar()

        if user_id:
            return user_id

        # Si no existe, buscar cualquier usuario activo como fallback
        query_fallback = text("""
            SELECT id
            FROM users
            WHERE is_active = 1
            AND deleted_at IS NULL
            ORDER BY id ASC
            LIMIT 1
        """)

        result_fallback = await self.session.execute(query_fallback)
        fallback_id = result_fallback.scalar()

        if fallback_id:
            return fallback_id

        # Si no hay usuarios activos, crear uno
        raise ValueError("No hay usuarios activos disponibles para procesar la venta")

    async def _registrar_movimientos_kardex_sin_modificar_stock(
        self,
        venta_id: int,
        numero_venta: str,
        sucursal_id: int,
        vendedor_id: int,
        items: List[PedidoItem]
    ) -> None:
        """
        Registra movimientos en kardex (movimientos_inventario) sin modificar el stock.

        Se usa cuando el stock ya fue descontado previamente (ej: en el checkout)
        pero necesitamos registrar los movimientos para trazabilidad.
        """
        from sqlalchemy import text
        from decimal import Decimal

        for item in items:
            # Obtener stock actual del producto para registrar saldo_anterior
            query_stock = text("""
                SELECT saldo FROM productos
                WHERE id = :producto_id AND deleted_at IS NULL
            """)
            result = await self.session.execute(query_stock, {"producto_id": item.producto_id})
            stock_actual = result.scalar() or 0

            # Calcular nuevo saldo (aunque no lo vamos a aplicar, lo registramos para historial)
            cantidad_salida = int(item.cantidad)
            # El saldo_anterior debería ser stock_actual + cantidad_salida
            # porque el stock YA fue descontado en el checkout
            saldo_anterior = stock_actual + cantidad_salida
            saldo_nuevo = stock_actual

            # Convertir precio de centavos a quetzales
            costo_unitario = Decimal(str(item.precio_unitario / 100))

            # Insertar movimiento en kardex
            insert_kardex = text("""
                INSERT INTO movimientos_inventario (
                    producto_id, fecha, tipo, doc_tipo, doc_ref,
                    bodega_origen_id, bodega_destino_id,
                    cantidad_in, cantidad_out,
                    costo_unitario, saldo_anterior, saldo_nuevo,
                    usuario_id, observaciones,
                    created_at, created_by
                ) VALUES (
                    :producto_id, NOW(), 'SALIDA', 'VENTA', :doc_ref,
                    :bodega_origen_id, NULL,
                    0, :cantidad_out,
                    :costo_unitario, :saldo_anterior, :saldo_nuevo,
                    :usuario_id, :observaciones,
                    NOW(), :created_by
                )
            """)

            await self.session.execute(insert_kardex, {
                "producto_id": item.producto_id,
                "doc_ref": numero_venta,
                "bodega_origen_id": sucursal_id,
                "cantidad_out": cantidad_salida,
                "costo_unitario": float(costo_unitario),
                "saldo_anterior": saldo_anterior,
                "saldo_nuevo": saldo_nuevo,
                "usuario_id": vendedor_id,
                "observaciones": f"Salida por venta online #{numero_venta}",
                "created_by": vendedor_id
            })

        # Marcar la venta como inventario procesado
        update_venta = text("""
            UPDATE ventas
            SET procesado_inventario = TRUE, updated_at = NOW()
            WHERE id = :venta_id
        """)
        await self.session.execute(update_venta, {"venta_id": venta_id})

    async def _get_or_create_caja_online(self) -> int:
        """Obtiene o crea una caja online para ventas de tienda virtual."""
        from sqlalchemy import text

        # 1. Buscar caja online existente y abierta
        query = text("""
            SELECT id
            FROM cajas
            WHERE (nombre LIKE '%online%' OR codigo = 'ONLINE')
            AND estado = 'ABIERTA'
            AND deleted_at IS NULL
            LIMIT 1
        """)

        result = await self.session.execute(query)
        caja_id = result.scalar()

        if caja_id:
            return caja_id

        # 2. Buscar caja online cerrada para abrirla
        query_cerrada = text("""
            SELECT id
            FROM cajas
            WHERE (nombre LIKE '%online%' OR codigo = 'ONLINE')
            AND estado = 'CERRADA'
            AND deleted_at IS NULL
            LIMIT 1
        """)

        result = await self.session.execute(query_cerrada)
        caja_cerrada_id = result.scalar()

        if caja_cerrada_id:
            # Abrir la caja existente
            update_query = text("""
                UPDATE cajas
                SET estado = 'ABIERTA',
                    updated_at = NOW()
                WHERE id = :caja_id
            """)
            await self.session.execute(update_query, {"caja_id": caja_cerrada_id})
            return caja_cerrada_id

        # 3. Si no existe, crear una nueva caja online
        from decimal import Decimal

        usuario_id = await self._get_sistema_online_user_id()

        insert_query = text("""
            INSERT INTO cajas (codigo, nombre, sucursal_id, moneda, saldo_inicial, saldo_actual, correlativo_recibo, estado, activa, created_by, created_at, updated_at)
            VALUES ('ONLINE', 'Caja Online', 1, 'GTQ', :saldo, :saldo, 1, 'ABIERTA', 1, :usuario_id, NOW(), NOW())
        """)

        await self.session.execute(insert_query, {
            "saldo": Decimal('0.00'),
            "usuario_id": usuario_id
        })

        # Obtener el ID de la caja recién creada
        result = await self.session.execute(text("SELECT LAST_INSERT_ID()"))
        nueva_caja_id = result.scalar()

        return nueva_caja_id

    async def sincronizar_estado_pedido_venta(
        self,
        pedido_id: int,
        nuevo_estado_pedido: EstadoPedido
    ) -> bool:
        """
        Sincroniza el estado entre un pedido y su venta asociada.

        Args:
            pedido_id: ID del pedido
            nuevo_estado_pedido: Nuevo estado del pedido

        Returns:
            True si la sincronización fue exitosa

        Raises:
            ValueError: Si no se puede sincronizar
        """
        try:
            from sqlalchemy import text

            # Obtener la venta asociada al pedido
            query = text("""
                SELECT id, estado, origen_venta
                FROM ventas
                WHERE pedido_id = :pedido_id
                AND deleted_at IS NULL
                LIMIT 1
            """)

            result = await self.session.execute(query, {"pedido_id": pedido_id})
            venta_data = result.fetchone()

            if not venta_data:
                # No hay venta asociada, no hay nada que sincronizar
                return True

            venta_id = venta_data[0]
            estado_venta_actual = venta_data[1]
            origen_venta = venta_data[2]

            # Solo sincronizar ventas online
            if origen_venta != "ONLINE":
                return True

            # Mapeo de estados de pedido a venta
            estado_mapping = {
                EstadoPedido.EN_CAMINO: EstadoVentaEnum.EN_CAMINO,
                EstadoPedido.ENTREGADO: EstadoVentaEnum.ENTREGADO,
            }

            nuevo_estado_venta = estado_mapping.get(nuevo_estado_pedido)

            if nuevo_estado_venta:
                # Actualizar estado de la venta
                update_query = text("""
                    UPDATE ventas
                    SET estado = :nuevo_estado,
                        updated_at = NOW()
                    WHERE id = :venta_id
                """)

                await self.session.execute(update_query, {
                    "nuevo_estado": nuevo_estado_venta.value,
                    "venta_id": venta_id
                })

                await self.session.commit()

            return True

        except Exception as e:
            await self.session.rollback()
            raise ValueError(f"Error sincronizando estados: {str(e)}")