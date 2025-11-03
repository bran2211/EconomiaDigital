from typing import Optional, List
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func, desc, asc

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
from app.infrastructure.orm.models import (
    PedidoModel,
    PedidoItemModel,
    ComprobanteTransferenciaModel
)

class PedidoRepositoryImpl(PedidoRepository):
    """Implementación del repositorio de Pedidos usando SQLAlchemy"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def crear_pedido(self, pedido: Pedido) -> Pedido:
        """Crear un nuevo pedido"""
        pedido_model = PedidoModel(
            numero_pedido=pedido.numero_pedido,
            cliente_id=pedido.cliente_id,
            estado=pedido.estado.value,
            metodo_pago=pedido.metodo_pago.value,
            datos_entrega={
                "nombre": pedido.datos_entrega.nombre,
                "telefono": pedido.datos_entrega.telefono,
                "direccion": pedido.datos_entrega.direccion,
                "comentarios": pedido.datos_entrega.comentarios or ""
            },
            subtotal=pedido.subtotal,
            costo_envio=pedido.costo_envio,
            descuentos=pedido.descuentos,
            impuestos=pedido.impuestos,
            total=pedido.total,
            comentarios_cliente=pedido.comentarios_cliente,
            comentarios_admin=pedido.comentarios_admin,
            notas_internas=pedido.notas_internas,
            fecha_pedido=pedido.fecha_pedido or datetime.now()
        )

        self.session.add(pedido_model)
        await self.session.commit()
        await self.session.refresh(pedido_model)

        return self._model_to_entity(pedido_model)

    async def obtener_por_id(self, pedido_id: int) -> Optional[Pedido]:
        """Obtener un pedido por su ID"""
        query = select(PedidoModel).where(PedidoModel.id == pedido_id)
        result = await self.session.execute(query)
        pedido_model = result.scalar_one_or_none()

        if not pedido_model:
            return None

        return self._model_to_entity(pedido_model)

    async def obtener_por_numero(self, numero_pedido: str) -> Optional[Pedido]:
        """Obtener un pedido por su número único"""
        query = select(PedidoModel).where(PedidoModel.numero_pedido == numero_pedido)
        result = await self.session.execute(query)
        pedido_model = result.scalar_one_or_none()

        if not pedido_model:
            return None

        return self._model_to_entity(pedido_model)

    async def obtener_pedidos_cliente(
        self,
        cliente_id: int,
        page: int = 1,
        limit: int = 10,
        estado: Optional[EstadoPedido] = None
    ) -> List[Pedido]:
        """Obtener pedidos de un cliente específico"""
        query = select(PedidoModel).where(PedidoModel.cliente_id == cliente_id)

        if estado:
            query = query.where(PedidoModel.estado == estado.value)

        query = query.order_by(desc(PedidoModel.fecha_pedido))
        query = query.offset((page - 1) * limit).limit(limit)

        result = await self.session.execute(query)
        pedidos_models = result.scalars().all()

        return [self._model_to_entity(model) for model in pedidos_models]

    async def obtener_pedidos_por_estado(
        self,
        estado: EstadoPedido,
        page: int = 1,
        limit: int = 10,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[Pedido]:
        """Obtener pedidos filtrados por estado"""
        query = select(PedidoModel).where(PedidoModel.estado == estado.value)

        if fecha_desde:
            query = query.where(PedidoModel.fecha_pedido >= fecha_desde)
        if fecha_hasta:
            query = query.where(PedidoModel.fecha_pedido <= fecha_hasta)

        query = query.order_by(desc(PedidoModel.fecha_pedido))
        query = query.offset((page - 1) * limit).limit(limit)

        result = await self.session.execute(query)
        pedidos_models = result.scalars().all()

        return [self._model_to_entity(model) for model in pedidos_models]

    async def obtener_todos(
        self,
        page: int = 1,
        limit: int = 20
    ) -> List[Pedido]:
        """Obtener todos los pedidos con paginación"""
        query = select(PedidoModel).order_by(desc(PedidoModel.fecha_pedido))
        query = query.offset((page - 1) * limit).limit(limit)

        result = await self.session.execute(query)
        pedidos_models = result.scalars().all()

        return [self._model_to_entity(model) for model in pedidos_models]

    async def actualizar_pedido(self, pedido: Pedido) -> Pedido:
        """Actualizar un pedido existente"""
        query = select(PedidoModel).where(PedidoModel.id == pedido.id)
        result = await self.session.execute(query)
        pedido_model = result.scalar_one_or_none()

        if not pedido_model:
            raise ValueError("Pedido no encontrado")

        # Actualizar campos
        pedido_model.estado = pedido.estado.value
        pedido_model.comentarios_admin = pedido.comentarios_admin
        pedido_model.notas_internas = pedido.notas_internas
        pedido_model.fecha_confirmacion = pedido.fecha_confirmacion
        pedido_model.fecha_entrega_estimada = pedido.fecha_entrega_estimada
        pedido_model.fecha_entrega_real = pedido.fecha_entrega_real
        pedido_model.procesado_por = pedido.procesado_por
        pedido_model.ruta_comprobante = pedido.ruta_comprobante
        pedido_model.updated_at = datetime.now()

        # No hacer commit aquí - dejar que el llamador maneje la transacción
        await self.session.flush()
        await self.session.refresh(pedido_model)

        return self._model_to_entity(pedido_model)

    async def cambiar_estado(self, pedido_id: int, nuevo_estado: EstadoPedido) -> bool:
        """Cambiar el estado de un pedido"""
        query = select(PedidoModel).where(PedidoModel.id == pedido_id)
        result = await self.session.execute(query)
        pedido_model = result.scalar_one_or_none()

        if not pedido_model:
            return False

        pedido_model.estado = nuevo_estado.value
        pedido_model.updated_at = datetime.now()

        # No hacer commit aquí - dejar que el llamador maneje la transacción
        await self.session.flush()
        return True

    async def eliminar_pedido(self, pedido_id: int) -> bool:
        """Eliminar un pedido (soft delete)"""
        # Por ahora, no implementamos soft delete
        # En el futuro se podría agregar un campo deleted_at
        return False

    async def contar_pedidos_cliente(self, cliente_id: int) -> int:
        """Contar total de pedidos de un cliente"""
        query = select(func.count(PedidoModel.id)).where(PedidoModel.cliente_id == cliente_id)
        result = await self.session.execute(query)
        return result.scalar_one()

    async def crear_pedido_transaccional(
        self,
        pedido: Pedido,
        items: List[PedidoItem],
        productos_cantidades: List[dict]
    ) -> Pedido:
        """
        Crear un pedido completo en una sola transacción atómica.

        Por ahora, implementación básica que usa los métodos existentes.
        """
        # Por simplicidad, usar el método existente
        # En una implementación más robusta, esto manejaría la transacción completa
        pedido_creado = await self.crear_pedido(pedido)
        return pedido_creado

    async def generar_numero_pedido(self) -> str:
        """Generar número único de pedido"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        import secrets
        random_suffix = secrets.token_hex(3)
        return f"PED{timestamp}{random_suffix.upper()}"

    def _model_to_entity(self, model: PedidoModel) -> Pedido:
        """Convertir modelo ORM a entidad de dominio"""
        # Manejar datos_entrega que puede ser None
        datos_entrega = None
        if model.datos_entrega:
            datos_entrega = DatosEntrega(
                nombre=model.datos_entrega.get("nombre", ""),
                telefono=model.datos_entrega.get("telefono", ""),
                direccion=model.datos_entrega.get("direccion", ""),
                comentarios=model.datos_entrega.get("comentarios")
            )

        return Pedido(
            id=model.id,
            numero_pedido=model.numero_pedido,
            cliente_id=model.cliente_id,
            estado=EstadoPedido(model.estado),
            metodo_pago=MetodoPago(model.metodo_pago),
            datos_entrega=datos_entrega,
            subtotal=model.subtotal,
            costo_envio=model.costo_envio,
            descuentos=model.descuentos,
            impuestos=model.impuestos,
            total=model.total,
            comentarios_cliente=model.comentarios_cliente,
            comentarios_admin=model.comentarios_admin,
            notas_internas=model.notas_internas,
            fecha_pedido=model.fecha_pedido,
            fecha_confirmacion=model.fecha_confirmacion,
            fecha_entrega_estimada=model.fecha_entrega_estimada,
            fecha_entrega_real=model.fecha_entrega_real,
            created_at=model.created_at,
            updated_at=model.updated_at,
            procesado_por=model.procesado_por,
            ruta_comprobante=model.ruta_comprobante
        )

class PedidoItemRepositoryImpl(PedidoItemRepository):
    """Implementación del repositorio de Items de Pedido usando SQLAlchemy"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def crear_item(self, item: PedidoItem) -> PedidoItem:
        """Crear un nuevo item de pedido"""
        item_model = PedidoItemModel(
            pedido_id=item.pedido_id,
            producto_id=item.producto_id,
            nombre_producto=item.nombre_producto,
            codigo_producto=item.codigo_producto,
            imagen_url=item.imagen_url,
            descripcion_producto=item.descripcion_producto,
            precio_unitario=item.precio_unitario,
            cantidad=item.cantidad,
            subtotal=item.subtotal,
            descuento_unitario=item.descuento_unitario,
            impuesto_unitario=item.impuesto_unitario,
            total=item.total
        )

        self.session.add(item_model)
        await self.session.commit()
        await self.session.refresh(item_model)

        return self._model_to_entity(item_model)

    async def obtener_items_pedido(self, pedido_id: int) -> List[PedidoItem]:
        """Obtener todos los items de un pedido"""
        query = select(PedidoItemModel).where(PedidoItemModel.pedido_id == pedido_id)
        result = await self.session.execute(query)
        items_models = result.scalars().all()

        return [self._model_to_entity(model) for model in items_models]

    async def obtener_item_por_id(self, item_id: int) -> Optional[PedidoItem]:
        """Obtener un item específico por ID"""
        query = select(PedidoItemModel).where(PedidoItemModel.id == item_id)
        result = await self.session.execute(query)
        item_model = result.scalar_one_or_none()

        if not item_model:
            return None

        return self._model_to_entity(item_model)

    async def actualizar_item(self, item: PedidoItem) -> PedidoItem:
        """Actualizar un item de pedido"""
        query = select(PedidoItemModel).where(PedidoItemModel.id == item.id)
        result = await self.session.execute(query)
        item_model = result.scalar_one_or_none()

        if not item_model:
            raise ValueError("Item no encontrado")

        # Actualizar campos
        item_model.cantidad = item.cantidad
        item_model.precio_unitario = item.precio_unitario
        item_model.subtotal = item.subtotal
        item_model.total = item.total

        await self.session.commit()
        await self.session.refresh(item_model)

        return self._model_to_entity(item_model)

    async def eliminar_item(self, item_id: int) -> bool:
        """Eliminar un item de pedido"""
        query = select(PedidoItemModel).where(PedidoItemModel.id == item_id)
        result = await self.session.execute(query)
        item_model = result.scalar_one_or_none()

        if not item_model:
            return False

        await self.session.delete(item_model)
        await self.session.commit()
        return True

    def _model_to_entity(self, model: PedidoItemModel) -> PedidoItem:
        """Convertir modelo ORM a entidad de dominio"""
        return PedidoItem(
            id=model.id,
            pedido_id=model.pedido_id,
            producto_id=model.producto_id,
            nombre_producto=model.nombre_producto,
            codigo_producto=model.codigo_producto,
            imagen_url=model.imagen_url,
            descripcion_producto=model.descripcion_producto,
            precio_unitario=model.precio_unitario,
            cantidad=model.cantidad,
            subtotal=model.subtotal,
            descuento_unitario=model.descuento_unitario,
            impuesto_unitario=model.impuesto_unitario,
            total=model.total,
            created_at=model.created_at
        )

class ComprobanteRepositoryImpl(ComprobanteRepository):
    """Implementación del repositorio de Comprobantes de Transferencia usando SQLAlchemy"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def crear_comprobante(self, comprobante: ComprobanteTransferencia) -> ComprobanteTransferencia:
        """Crear un nuevo comprobante"""
        comprobante_model = ComprobanteTransferenciaModel(
            pedido_id=comprobante.pedido_id,
            numero_transferencia=comprobante.numero_transferencia,
            fecha_transferencia=comprobante.fecha_transferencia,
            monto_transferido=comprobante.monto_transferido,
            nombre_archivo=comprobante.nombre_archivo,
            ruta_archivo=comprobante.ruta_archivo,
            tipo_archivo=comprobante.tipo_archivo,
            tamaño_archivo=comprobante.tamaño_archivo,
            estado_validacion=comprobante.estado_validacion.value,
            comentarios_cliente=comprobante.comentarios_cliente,
            fecha_subida=comprobante.fecha_subida or datetime.now()
        )

        self.session.add(comprobante_model)
        await self.session.commit()
        await self.session.refresh(comprobante_model)

        return self._model_to_entity(comprobante_model)

    async def obtener_por_id(self, comprobante_id: int) -> Optional[ComprobanteTransferencia]:
        """Obtener un comprobante por su ID"""
        query = select(ComprobanteTransferenciaModel).where(ComprobanteTransferenciaModel.id == comprobante_id)
        result = await self.session.execute(query)
        comprobante_model = result.scalar_one_or_none()

        if not comprobante_model:
            return None

        return self._model_to_entity(comprobante_model)

    async def obtener_comprobantes_pedido(self, pedido_id: int) -> List[ComprobanteTransferencia]:
        """Obtener todos los comprobantes de un pedido"""
        query = select(ComprobanteTransferenciaModel).where(ComprobanteTransferenciaModel.pedido_id == pedido_id)
        result = await self.session.execute(query)
        comprobantes_models = result.scalars().all()

        return [self._model_to_entity(model) for model in comprobantes_models]

    async def obtener_comprobantes_pendientes(
        self,
        page: int = 1,
        limit: int = 10,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[ComprobanteTransferencia]:
        """Obtener comprobantes pendientes de validación"""
        query = select(ComprobanteTransferenciaModel).where(
            ComprobanteTransferenciaModel.estado_validacion == EstadoComprobante.PENDIENTE.value
        )

        if fecha_desde:
            query = query.where(ComprobanteTransferenciaModel.fecha_subida >= fecha_desde)
        if fecha_hasta:
            query = query.where(ComprobanteTransferenciaModel.fecha_subida <= fecha_hasta)

        query = query.order_by(desc(ComprobanteTransferenciaModel.fecha_subida))
        query = query.offset((page - 1) * limit).limit(limit)

        result = await self.session.execute(query)
        comprobantes_models = result.scalars().all()

        return [self._model_to_entity(model) for model in comprobantes_models]

    async def actualizar_comprobante(self, comprobante: ComprobanteTransferencia) -> ComprobanteTransferencia:
        """Actualizar un comprobante existente"""
        query = select(ComprobanteTransferenciaModel).where(ComprobanteTransferenciaModel.id == comprobante.id)
        result = await self.session.execute(query)
        comprobante_model = result.scalar_one_or_none()

        if not comprobante_model:
            raise ValueError("Comprobante no encontrado")

        # Actualizar campos
        comprobante_model.estado_validacion = comprobante.estado_validacion.value
        comprobante_model.validado_por = comprobante.validado_por
        comprobante_model.fecha_validacion = comprobante.fecha_validacion
        comprobante_model.comentarios_validacion = comprobante.comentarios_validacion
        comprobante_model.motivo_rechazo = comprobante.motivo_rechazo
        comprobante_model.updated_at = datetime.now()

        await self.session.commit()
        await self.session.refresh(comprobante_model)

        return self._model_to_entity(comprobante_model)

    async def validar_comprobante(
        self,
        comprobante_id: int,
        aprobado: bool,
        validado_por: int,
        comentarios: Optional[str] = None,
        motivo_rechazo: Optional[str] = None
    ) -> bool:
        """Validar (aprobar o rechazar) un comprobante"""
        query = select(ComprobanteTransferenciaModel).where(ComprobanteTransferenciaModel.id == comprobante_id)
        result = await self.session.execute(query)
        comprobante_model = result.scalar_one_or_none()

        if not comprobante_model:
            return False

        # Actualizar estado de validación
        comprobante_model.estado_validacion = EstadoComprobante.APROBADO.value if aprobado else EstadoComprobante.RECHAZADO.value
        comprobante_model.validado_por = validado_por
        comprobante_model.fecha_validacion = datetime.now()
        comprobante_model.comentarios_validacion = comentarios
        comprobante_model.motivo_rechazo = motivo_rechazo if not aprobado else None
        comprobante_model.updated_at = datetime.now()

        await self.session.commit()
        return True

    async def eliminar_comprobante(self, comprobante_id: int) -> bool:
        """Eliminar un comprobante"""
        query = select(ComprobanteTransferenciaModel).where(ComprobanteTransferenciaModel.id == comprobante_id)
        result = await self.session.execute(query)
        comprobante_model = result.scalar_one_or_none()

        if not comprobante_model:
            return False

        await self.session.delete(comprobante_model)
        await self.session.commit()
        return True

    async def contar_comprobantes_pendientes(self) -> int:
        """Contar comprobantes pendientes de validación"""
        query = select(func.count(ComprobanteTransferenciaModel.id)).where(
            ComprobanteTransferenciaModel.estado_validacion == EstadoComprobante.PENDIENTE.value
        )
        result = await self.session.execute(query)
        return result.scalar_one()

    def _model_to_entity(self, model: ComprobanteTransferenciaModel) -> ComprobanteTransferencia:
        """Convertir modelo ORM a entidad de dominio"""
        return ComprobanteTransferencia(
            id=model.id,
            pedido_id=model.pedido_id,
            numero_transferencia=model.numero_transferencia,
            fecha_transferencia=model.fecha_transferencia,
            monto_transferido=model.monto_transferido,
            nombre_archivo=model.nombre_archivo,
            ruta_archivo=model.ruta_archivo,
            tipo_archivo=model.tipo_archivo,
            tamaño_archivo=model.tamaño_archivo,
            estado_validacion=EstadoComprobante(model.estado_validacion),
            validado_por=model.validado_por,
            fecha_validacion=model.fecha_validacion,
            comentarios_validacion=model.comentarios_validacion,
            motivo_rechazo=model.motivo_rechazo,
            comentarios_cliente=model.comentarios_cliente,
            fecha_subida=model.fecha_subida,
            created_at=model.created_at,
            updated_at=model.updated_at
        )