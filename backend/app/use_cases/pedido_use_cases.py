from typing import Optional, List, Dict, Any
from datetime import datetime, date
import secrets
import os
from pathlib import Path

from app.domain.entities.pedido import (
    Pedido,
    PedidoItem,
    ComprobanteTransferencia,
    DatosEntrega,
    EstadoPedido,
    MetodoPago,
    EstadoComprobante
)
from app.domain.repositories.pedido_repository import (
    PedidoRepository,
    PedidoItemRepository,
    ComprobanteRepository
)
from app.domain.repositories.carrito_repository import CarritoRepository
from app.domain.repositories.producto_repository import ProductoRepository
from app.domain.repositories.venta_repository import VentaRepository
from app.schemas.checkout import CheckoutCreate, MetodoPagoEnum
from app.domain.entities.carrito import Carrito
from app.domain.entities.venta import Venta, DetalleVenta

class PedidoUseCase:
    """Casos de uso para operaciones con Pedidos"""

    def __init__(
        self,
        pedido_repository: PedidoRepository,
        item_repository: PedidoItemRepository,
        carrito_repository: CarritoRepository
    ):
        self.pedido_repository = pedido_repository
        self.item_repository = item_repository
        self.carrito_repository = carrito_repository

    async def crear_pedido_desde_carrito(
        self,
        cliente_id: int,
        checkout_data: CheckoutCreate
    ) -> Pedido:
        """
        Crear un pedido a partir del carrito del cliente

        Args:
            cliente_id: ID del cliente autenticado
            checkout_data: Datos del checkout (entrega, método pago, etc.)

        Returns:
            Pedido creado con sus items

        Raises:
            ValueError: Si el carrito está vacío o datos inválidos
        """
        # Obtener carrito del cliente
        carrito = await self.carrito_repository.get_by_cliente_id(cliente_id)
        if not carrito or not carrito.items:
            raise ValueError("El carrito está vacío")

        # Generar número único de pedido
        numero_pedido = await self.pedido_repository.generar_numero_pedido()

        # Calcular totales (convertir de Decimal a centavos)
        subtotal = int(sum(item.subtotal * 100 for item in carrito.items))

        # Envío gratuito para pedidos mayores a Q150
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

        # Determinar estado inicial según método de pago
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
        pedido_creado = await self.pedido_repository.crear_pedido(pedido)

        # Crear items del pedido a partir del carrito
        for carrito_item in carrito.items:
            precio_centavos = int(carrito_item.precio_unitario * 100)
            subtotal_centavos = int(carrito_item.subtotal * 100)

            pedido_item = PedidoItem(
                pedido_id=pedido_creado.id,
                producto_id=carrito_item.producto_id,
                nombre_producto=carrito_item.nombre_producto,
                codigo_producto=carrito_item.codigo_producto,
                imagen_url=carrito_item.imagen_url,
                precio_unitario=precio_centavos,
                cantidad=carrito_item.cantidad,
                subtotal=subtotal_centavos,
                total=subtotal_centavos  # Por ahora, sin descuentos ni impuestos
            )
            await self.item_repository.crear_item(pedido_item)
            pedido_creado.items.append(pedido_item)

        # Limpiar carrito después de crear el pedido
        await self.carrito_repository.limpiar_carrito(carrito.id)

        return pedido_creado

    async def obtener_pedido(self, pedido_id: int, cliente_id: Optional[int] = None) -> Optional[Pedido]:
        """
        Obtener un pedido por ID

        Args:
            pedido_id: ID del pedido
            cliente_id: ID del cliente (para validar pertenencia)

        Returns:
            Pedido con sus items y comprobantes, o None si no existe

        Raises:
            PermissionError: Si el pedido no pertenece al cliente
        """
        pedido = await self.pedido_repository.obtener_por_id(pedido_id)

        if not pedido:
            return None

        # Si se especifica cliente_id, validar que el pedido le pertenezca
        if cliente_id is not None and pedido.cliente_id != cliente_id:
            raise PermissionError("No tienes permisos para ver este pedido")

        # Cargar items y comprobantes
        pedido.items = await self.item_repository.obtener_items_pedido(pedido_id)

        return pedido

    async def obtener_pedidos_cliente(
        self,
        cliente_id: int,
        page: int = 1,
        limit: int = 10,
        estado: Optional[EstadoPedido] = None
    ) -> List[Pedido]:
        """
        Obtener historial de pedidos de un cliente

        Args:
            cliente_id: ID del cliente
            page: Número de página
            limit: Pedidos por página
            estado: Filtrar por estado específico

        Returns:
            Lista de pedidos del cliente
        """
        pedidos = await self.pedido_repository.obtener_pedidos_cliente(
            cliente_id, page, limit, estado
        )

        # Cargar items para cada pedido
        for pedido in pedidos:
            pedido.items = await self.item_repository.obtener_items_pedido(pedido.id)

        return pedidos

    async def cambiar_estado_pedido(
        self,
        pedido_id: int,
        nuevo_estado: EstadoPedido,
        usuario_id: Optional[int] = None
    ) -> bool:
        """
        Cambiar el estado de un pedido

        Args:
            pedido_id: ID del pedido
            nuevo_estado: Nuevo estado del pedido
            usuario_id: ID del usuario que hace el cambio (admin)

        Returns:
            True si el cambio fue exitoso, False si no

        Raises:
            ValueError: Si la transición de estado no es válida
        """
        pedido = await self.pedido_repository.obtener_por_id(pedido_id)
        if not pedido:
            raise ValueError("Pedido no encontrado")

        # Validar transición de estado
        if not pedido.puede_cambiar_estado(nuevo_estado):
            raise ValueError(
                f"No se puede cambiar de {pedido.estado} a {nuevo_estado}"
            )

        # Actualizar estado
        resultado = await self.pedido_repository.cambiar_estado(pedido_id, nuevo_estado)

        # Si se confirma un pedido, actualizar fecha de confirmación
        if resultado and nuevo_estado == EstadoPedido.CONFIRMADO:
            pedido.fecha_confirmacion = datetime.now()
            pedido.procesado_por = usuario_id
            await self.pedido_repository.actualizar_pedido(pedido)

        # Hacer commit cuando se llama desde el use case directamente (fuera de transacción)
        from app.core.database import get_database
        if hasattr(self.pedido_repository, 'session'):
            await self.pedido_repository.session.commit()

        return resultado

    async def obtener_estadisticas_pedidos(
        self,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """
        Obtener estadísticas de pedidos para un período

        Args:
            fecha_desde: Fecha de inicio
            fecha_hasta: Fecha de fin

        Returns:
            Diccionario con estadísticas
        """
        # TODO: Implementar estadísticas cuando se necesiten
        return {
            "total_pedidos": 0,
            "pedidos_por_estado": {},
            "pedidos_por_metodo_pago": {},
            "total_ventas": 0,
            "promedio_por_pedido": 0
        }

class ComprobanteUseCase:
    """Casos de uso para operaciones con Comprobantes de Transferencia"""

    def __init__(
        self,
        comprobante_repository: ComprobanteRepository,
        pedido_repository: PedidoRepository,
        storage_path: str = "storage/comprobantes"
    ):
        self.comprobante_repository = comprobante_repository
        self.pedido_repository = pedido_repository
        self.storage_path = storage_path

        # Crear directorio de almacenamiento si no existe
        Path(self.storage_path).mkdir(parents=True, exist_ok=True)

    async def subir_comprobante(
        self,
        pedido_id: int,
        cliente_id: int,
        archivo_bytes: bytes,
        nombre_archivo: str,
        tipo_archivo: str,
        numero_transferencia: str,
        fecha_transferencia: date,
        monto_transferido: int,  # En centavos
        comentarios: Optional[str] = None
    ) -> ComprobanteTransferencia:
        """
        Subir comprobante de transferencia para un pedido

        Args:
            pedido_id: ID del pedido
            cliente_id: ID del cliente (para validar pertenencia)
            archivo_bytes: Bytes del archivo
            nombre_archivo: Nombre original del archivo
            tipo_archivo: Tipo MIME del archivo
            numero_transferencia: Número de referencia de la transferencia
            fecha_transferencia: Fecha de la transferencia
            monto_transferido: Monto en centavos
            comentarios: Comentarios opcionales del cliente

        Returns:
            ComprobanteTransferencia creado

        Raises:
            PermissionError: Si el pedido no pertenece al cliente
            ValueError: Si el pedido no requiere comprobante o datos inválidos
        """
        # Validar que el pedido existe y pertenece al cliente
        pedido = await self.pedido_repository.obtener_por_id(pedido_id)
        if not pedido:
            raise ValueError("Pedido no encontrado")

        if pedido.cliente_id != cliente_id:
            raise PermissionError("No tienes permisos para subir comprobante a este pedido")

        if not pedido.requiere_comprobante():
            raise ValueError("Este pedido no requiere comprobante de transferencia")

        # Generar nombre único para el archivo
        extension = nombre_archivo.split('.')[-1] if '.' in nombre_archivo else 'jpg'
        nombre_unico = f"comprobante_{pedido_id}_{secrets.token_hex(8)}.{extension}"
        ruta_archivo = os.path.join(self.storage_path, nombre_unico)

        # Guardar archivo en disco
        with open(ruta_archivo, 'wb') as f:
            f.write(archivo_bytes)

        # Crear registro de comprobante
        comprobante = ComprobanteTransferencia(
            pedido_id=pedido_id,
            numero_transferencia=numero_transferencia,
            fecha_transferencia=fecha_transferencia,
            monto_transferido=monto_transferido,
            nombre_archivo=nombre_unico,
            ruta_archivo=ruta_archivo,
            tipo_archivo=tipo_archivo,
            tamaño_archivo=len(archivo_bytes),
            estado_validacion=EstadoComprobante.PENDIENTE,
            comentarios_cliente=comentarios,
            fecha_subida=datetime.now()
        )

        comprobante_creado = await self.comprobante_repository.crear_comprobante(comprobante)

        # Cambiar estado del pedido a PENDIENTE_VALIDACION
        await self.pedido_repository.cambiar_estado(pedido_id, EstadoPedido.PENDIENTE_VALIDACION)

        return comprobante_creado

    async def validar_comprobante(
        self,
        comprobante_id: int,
        aprobado: bool,
        validado_por: int,
        comentarios: Optional[str] = None,
        motivo_rechazo: Optional[str] = None
    ) -> bool:
        """
        Validar (aprobar o rechazar) un comprobante de transferencia

        Args:
            comprobante_id: ID del comprobante
            aprobado: True para aprobar, False para rechazar
            validado_por: ID del usuario que valida
            comentarios: Comentarios de la validación
            motivo_rechazo: Motivo del rechazo (solo si aprobado=False)

        Returns:
            True si la validación fue exitosa

        Raises:
            ValueError: Si el comprobante no existe o no está pendiente
        """
        comprobante = await self.comprobante_repository.obtener_por_id(comprobante_id)
        if not comprobante:
            raise ValueError("Comprobante no encontrado")

        if comprobante.estado_validacion != EstadoComprobante.PENDIENTE:
            raise ValueError("El comprobante ya ha sido validado")

        # Validar comprobante
        resultado = await self.comprobante_repository.validar_comprobante(
            comprobante_id, aprobado, validado_por, comentarios, motivo_rechazo
        )

        if resultado:
            # Si se aprueba, confirmar el pedido
            if aprobado:
                await self.pedido_repository.cambiar_estado(
                    comprobante.pedido_id, EstadoPedido.CONFIRMADO
                )
            else:
                # Si se rechaza, volver el pedido a PENDIENTE
                await self.pedido_repository.cambiar_estado(
                    comprobante.pedido_id, EstadoPedido.PENDIENTE
                )

        return resultado

    async def obtener_comprobantes_pendientes(
        self,
        page: int = 1,
        limit: int = 10,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[ComprobanteTransferencia]:
        """
        Obtener comprobantes pendientes de validación (para admin)

        Args:
            page: Número de página
            limit: Comprobantes por página
            fecha_desde: Filtrar desde fecha
            fecha_hasta: Filtrar hasta fecha

        Returns:
            Lista de comprobantes pendientes
        """
        return await self.comprobante_repository.obtener_comprobantes_pendientes(
            page, limit, fecha_desde, fecha_hasta
        )


class PedidoInventarioUseCase:
    """
    Casos de uso para procesamiento de pedidos con gestión automática de inventario.

    Esta clase maneja el flujo completo de:
    1. Validación de stock antes de crear pedido
    2. Descuento automático de inventario al confirmar pedido
    3. Registro de venta en el sistema administrativo
    4. Reversión de stock en caso de cancelación
    """

    def __init__(
        self,
        pedido_repository: PedidoRepository,
        item_repository: PedidoItemRepository,
        carrito_repository: CarritoRepository,
        producto_repository: ProductoRepository,
        venta_repository: VentaRepository
    ):
        self.pedido_repository = pedido_repository
        self.item_repository = item_repository
        self.carrito_repository = carrito_repository
        self.producto_repository = producto_repository
        self.venta_repository = venta_repository

    async def crear_pedido_con_inventario(
        self,
        cliente_id: int,
        checkout_data: CheckoutCreate
    ) -> Pedido:
        """
        Crear un pedido validando y descontando inventario automáticamente.

        Args:
            cliente_id: ID del cliente autenticado
            checkout_data: Datos del checkout

        Returns:
            Pedido creado con inventario ya descontado

        Raises:
            ValueError: Si no hay stock suficiente o carrito vacío
        """
        # 1. Obtener carrito del cliente
        carrito = await self.carrito_repository.get_by_cliente_id(cliente_id)
        if not carrito or not carrito.items:
            raise ValueError("El carrito está vacío")

        # 2. Validar stock para todos los productos del carrito
        productos_cantidades = []
        for item in carrito.items:
            productos_cantidades.append({
                'producto_id': item.producto_id,
                'cantidad': item.cantidad
            })

        stock_disponible = await self.producto_repository.verificar_multiples_stocks(productos_cantidades)

        productos_sin_stock = []
        for producto_id, tiene_stock in stock_disponible.items():
            if not tiene_stock:
                # Encontrar el item para obtener el nombre del producto
                item = next((i for i in carrito.items if i.producto_id == producto_id), None)
                producto_nombre = item.nombre_producto if item else f"Producto ID {producto_id}"
                productos_sin_stock.append(producto_nombre)

        if productos_sin_stock:
            raise ValueError(f"Stock insuficiente para: {', '.join(productos_sin_stock)}")

        # 3. Generar número único de pedido
        numero_pedido = await self.pedido_repository.generar_numero_pedido()

        # 4. Calcular totales
        subtotal = int(sum(item.subtotal * 100 for item in carrito.items))
        shipping_threshold = 15000  # Q150.00 en centavos
        costo_envio = 2500 if subtotal < shipping_threshold else 0  # Q25.00
        total = subtotal + costo_envio

        # 5. Crear datos de entrega
        datos_entrega = DatosEntrega(
            nombre=checkout_data.nombre,
            telefono=checkout_data.telefono,
            direccion=checkout_data.direccion,
            comentarios=checkout_data.comentarios
        )

        # 6. Determinar estado inicial
        estado_inicial = (
            EstadoPedido.CONFIRMADO
            if checkout_data.metodo_pago == MetodoPagoEnum.CONTRAENTREGA
            else EstadoPedido.PENDIENTE
        )

        # 7. Crear pedido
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

        # 8. Guardar pedido
        pedido_creado = await self.pedido_repository.crear_pedido(pedido)

        # 9. Crear items del pedido
        for carrito_item in carrito.items:
            precio_centavos = int(carrito_item.precio_unitario * 100)
            subtotal_centavos = int(carrito_item.subtotal * 100)

            pedido_item = PedidoItem(
                pedido_id=pedido_creado.id,
                producto_id=carrito_item.producto_id,
                nombre_producto=carrito_item.nombre_producto,
                codigo_producto=carrito_item.codigo_producto,
                imagen_url=carrito_item.imagen_url,
                precio_unitario=precio_centavos,
                cantidad=carrito_item.cantidad,
                subtotal=subtotal_centavos,
                total=subtotal_centavos
            )
            await self.item_repository.crear_item(pedido_item)
            pedido_creado.items.append(pedido_item)

        # 10. DESCONTAR INVENTARIO (operación atómica)
        inventario_descontado = await self.producto_repository.descontar_multiple_stock(productos_cantidades)
        if not inventario_descontado:
            # Si falla el descuento, eliminar el pedido creado
            await self.pedido_repository.eliminar_pedido(pedido_creado.id)
            raise ValueError("Error al descontar inventario - posible problema de concurrencia")

        # 11. Si el pedido está confirmado (contraentrega), registrar venta
        if estado_inicial == EstadoPedido.CONFIRMADO:
            await self._registrar_venta(pedido_creado)

        # 12. Limpiar carrito
        await self.carrito_repository.limpiar_carrito(carrito.id)

        return pedido_creado

    async def confirmar_pedido_con_venta(
        self,
        pedido_id: int,
        usuario_id: Optional[int] = None
    ) -> bool:
        """
        Confirma un pedido y registra la venta en el sistema administrativo.

        Args:
            pedido_id: ID del pedido a confirmar
            usuario_id: ID del usuario que confirma (admin)

        Returns:
            True si la confirmación fue exitosa

        Raises:
            ValueError: Si el pedido no existe o ya está confirmado
        """
        # 1. Obtener pedido
        pedido = await self.pedido_repository.obtener_por_id(pedido_id)
        if not pedido:
            raise ValueError("Pedido no encontrado")

        if pedido.estado == EstadoPedido.CONFIRMADO:
            return True  # Ya está confirmado

        if not pedido.puede_cambiar_estado(EstadoPedido.CONFIRMADO):
            raise ValueError(f"No se puede confirmar pedido en estado {pedido.estado}")

        # 2. Cambiar estado del pedido
        resultado = await self.pedido_repository.cambiar_estado(pedido_id, EstadoPedido.CONFIRMADO)
        if not resultado:
            return False

        # 3. Actualizar fecha de confirmación
        pedido.fecha_confirmacion = datetime.now()
        pedido.procesado_por = usuario_id
        await self.pedido_repository.actualizar_pedido(pedido)

        # 4. Registrar venta
        await self._registrar_venta(pedido)

        return True

    async def cancelar_pedido_con_reversion(
        self,
        pedido_id: int,
        motivo: Optional[str] = None,
        usuario_id: Optional[int] = None
    ) -> bool:
        """
        Cancela un pedido y revierte el inventario si es necesario.

        Args:
            pedido_id: ID del pedido a cancelar
            motivo: Motivo de la cancelación
            usuario_id: ID del usuario que cancela

        Returns:
            True si la cancelación fue exitosa
        """
        # 1. Obtener pedido con items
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
        productos_cantidades = []
        for item in items:
            productos_cantidades.append({
                'producto_id': item.producto_id,
                'cantidad': item.cantidad
            })

        # Revertir stock
        if productos_cantidades:
            for item_data in productos_cantidades:
                await self.producto_repository.revertir_stock(
                    item_data['producto_id'],
                    item_data['cantidad']
                )

        # 4. Cambiar estado del pedido
        resultado = await self.pedido_repository.cambiar_estado(pedido_id, EstadoPedido.CANCELADO)

        return resultado

    async def _registrar_venta(self, pedido: Pedido) -> None:
        """
        Registra una venta en el sistema administrativo basada en un pedido confirmado.

        Args:
            pedido: Pedido confirmado para registrar como venta
        """
        try:
            from app.domain.entities.venta import OrigenVentaEnum, EstadoVentaEnum, TipoVentaEnum
            from decimal import Decimal

            # Convertir totales de centavos a quetzales
            subtotal_quetzales = Decimal(str(pedido.subtotal / 100))
            total_quetzales = Decimal(str(pedido.total / 100))

            # Crear venta principal con origen ONLINE y vinculada al pedido
            venta = Venta(
                numero_venta=pedido.numero_pedido,  # Usar el mismo número
                cliente_id=pedido.cliente_id,
                vendedor_id=pedido.procesado_por or 1,  # Usuario por defecto si no hay procesado_por
                sucursal_id=1,  # Sucursal principal por defecto
                caja_id=1,      # Caja online por defecto
                fecha_venta=pedido.fecha_confirmacion or datetime.now(),
                estado=EstadoVentaEnum.CREADO,  # Estado inicial para pasar por flujo completo
                tipo_venta=TipoVentaEnum.CONTADO,
                origen_venta=OrigenVentaEnum.ONLINE,  # Marcar como venta online
                pedido_id=pedido.id,  # Relacionar con el pedido
                subtotal=subtotal_quetzales,
                total=total_quetzales,
                observaciones=f"Venta automática desde pedido #{pedido.numero_pedido}",
                created_by=pedido.procesado_por
            )

            venta_creada = await self.venta_repository.crear_venta(venta)

            # Crear detalles de venta para cada item del pedido
            for item in pedido.items:
                # Convertir de centavos a quetzales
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

        except Exception as e:
            print(f"Error registrando venta para pedido {pedido.id}: {e}")
            # No fallar el proceso principal, solo loggear el error

    async def obtener_pedidos_cliente(
        self,
        cliente_id: int,
        page: int = 1,
        limit: int = 10,
        estado: Optional[EstadoPedido] = None
    ) -> List[Pedido]:
        """
        Obtener historial de pedidos de un cliente con datos completos.

        Args:
            cliente_id: ID del cliente
            page: Número de página
            limit: Pedidos por página
            estado: Filtrar por estado específico

        Returns:
            Lista de pedidos del cliente con items cargados
        """
        pedidos = await self.pedido_repository.obtener_pedidos_cliente(
            cliente_id, page, limit, estado
        )

        # Cargar items para cada pedido
        for pedido in pedidos:
            pedido.items = await self.item_repository.obtener_items_pedido(pedido.id)

        return pedidos

    async def obtener_items_pedido(self, pedido_id: int) -> List[PedidoItem]:
        """
        Obtener los items de un pedido específico.

        Args:
            pedido_id: ID del pedido

        Returns:
            Lista de items del pedido
        """
        return await self.item_repository.obtener_items_pedido(pedido_id)

    async def obtener_pedidos_pendientes(
        self,
        page: int = 1,
        limit: int = 20,
        estado: Optional[EstadoPedido] = None
    ) -> List[Pedido]:
        """
        Obtener pedidos pendientes de confirmación para administradores.

        Args:
            page: Número de página
            limit: Pedidos por página
            estado: Estado específico (default: PENDIENTE)

        Returns:
            Lista de pedidos pendientes con items cargados
        """
        # Si no se especifica estado, buscar pedidos PENDIENTE
        estado_filtro = estado or EstadoPedido.PENDIENTE

        pedidos = await self.pedido_repository.obtener_pedidos_por_estado(
            estado_filtro, page, limit
        )

        # Cargar items para cada pedido
        for pedido in pedidos:
            pedido.items = await self.item_repository.obtener_items_pedido(pedido.id)

        return pedidos

    async def obtener_todos_pedidos(
        self,
        page: int = 1,
        limit: int = 20,
        estado: Optional[EstadoPedido] = None,
        search: Optional[str] = None
    ) -> List[Pedido]:
        """
        Obtener todos los pedidos para administradores (sin filtro predeterminado).

        Args:
            page: Número de página
            limit: Pedidos por página
            estado: Estado específico (opcional)
            search: Término de búsqueda para filtrar por número de pedido, nombre o teléfono (opcional)

        Returns:
            Lista de pedidos con items cargados
        """
        # Obtener más pedidos si hay búsqueda para compensar el filtrado
        fetch_limit = limit * 5 if search else limit

        if estado:
            pedidos = await self.pedido_repository.obtener_pedidos_por_estado(
                estado, 1, fetch_limit
            )
        else:
            # Obtener todos los pedidos sin filtro de estado
            pedidos = await self.pedido_repository.obtener_todos(1, fetch_limit)

        # Aplicar filtro de búsqueda si se proporciona
        if search and pedidos:
            search_lower = search.lower().strip()
            pedidos_filtrados = []

            for pedido in pedidos:
                # Buscar en número de pedido
                if search_lower in str(pedido.numero_pedido).lower():
                    pedidos_filtrados.append(pedido)
                    continue

                # Buscar en datos de entrega (nombre y teléfono)
                if pedido.datos_entrega:
                    if pedido.datos_entrega.nombre and search_lower in pedido.datos_entrega.nombre.lower():
                        pedidos_filtrados.append(pedido)
                        continue

                    if pedido.datos_entrega.telefono and search_lower in pedido.datos_entrega.telefono:
                        pedidos_filtrados.append(pedido)
                        continue

            pedidos = pedidos_filtrados

        # Aplicar paginación manual después del filtrado
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        pedidos = pedidos[start_idx:end_idx]

        # Cargar items para cada pedido
        for pedido in pedidos:
            pedido.items = await self.item_repository.obtener_items_pedido(pedido.id)

        return pedidos

    async def obtener_pedido_por_id(self, pedido_id: int) -> Optional[Pedido]:
        """
        Obtener un pedido específico por ID con todos sus datos cargados.

        Args:
            pedido_id: ID del pedido

        Returns:
            Pedido con items cargados, o None si no existe
        """
        pedido = await self.pedido_repository.obtener_por_id(pedido_id)

        if pedido:
            # Cargar items del pedido
            pedido.items = await self.item_repository.obtener_items_pedido(pedido_id)

        return pedido

    async def actualizar_comprobante_pedido(
        self,
        pedido_id: int,
        ruta_comprobante: str,
        nuevo_estado: EstadoPedido
    ) -> bool:
        """
        Actualizar un pedido con la ruta del comprobante y cambiar su estado.

        Args:
            pedido_id: ID del pedido
            ruta_comprobante: Ruta donde se guardó el comprobante
            nuevo_estado: Nuevo estado del pedido (generalmente PENDIENTE_VALIDACION)

        Returns:
            True si la actualización fue exitosa
        """
        try:
            # Obtener el pedido
            pedido = await self.pedido_repository.obtener_por_id(pedido_id)
            if not pedido:
                return False

            # Actualizar ruta del comprobante y estado
            pedido.ruta_comprobante = ruta_comprobante
            pedido.estado = nuevo_estado

            # Guardar cambios
            await self.pedido_repository.actualizar_pedido(pedido)

            return True

        except Exception as e:
            print(f"Error actualizando comprobante del pedido {pedido_id}: {e}")
            return False