from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date
from decimal import Decimal
import uuid

from app.domain.entities.transaccion import (
    Transaccion,
    TransaccionDetalle,
    TipoTransaccionEnum,
    EstadoTransaccionEnum,
    OrigenTransaccionEnum,
    ReferenciaEnum,
    MonedaEnum
)
from app.domain.repositories.transaccion_repository import TransaccionRepository


class TransaccionUseCases:
    def __init__(self, transaccion_repository: TransaccionRepository):
        self.transaccion_repository = transaccion_repository

    async def create_transaccion(
        self,
        tipo: TipoTransaccionEnum,
        sucursal_id: int,
        monto_total: Decimal,
        created_by: int,
        origen: OrigenTransaccionEnum = OrigenTransaccionEnum.CAJA,
        moneda: MonedaEnum = MonedaEnum.GTQ,
        subtipo: Optional[str] = None,
        descripcion: Optional[str] = None,
        caja_origen_id: Optional[int] = None,
        caja_destino_id: Optional[int] = None,
        cliente_id: Optional[int] = None,
        proveedor_id: Optional[int] = None,
        referencia_tipo: Optional[ReferenciaEnum] = None,
        referencia_id: Optional[str] = None,
        tipo_cambio: Optional[Decimal] = None,
        comprobante_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        detalles: Optional[List[TransaccionDetalle]] = None,
        idempotency_key: Optional[str] = None
    ) -> Transaccion:
        """
        Crear nueva transacción con validaciones de negocio
        """
        # Generar clave de idempotencia si no se proporciona
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())

        # Verificar idempotencia
        existing = await self.transaccion_repository.get_by_idempotency_key(idempotency_key)
        if existing:
            return existing

        # Validaciones específicas por tipo
        await self._validate_business_rules(
            tipo=tipo,
            sucursal_id=sucursal_id,
            caja_origen_id=caja_origen_id,
            caja_destino_id=caja_destino_id,
            cliente_id=cliente_id,
            proveedor_id=proveedor_id,
            monto_total=monto_total,
            subtipo=subtipo
        )

        # Crear entidad
        transaccion = Transaccion.create_new(
            tipo=tipo,
            sucursal_id=sucursal_id,
            monto_total=monto_total,
            origen=origen,
            moneda=moneda,
            descripcion=descripcion,
            caja_origen_id=caja_origen_id,
            cliente_id=cliente_id,
            proveedor_id=proveedor_id,
            created_by=created_by,
            idempotency_key=idempotency_key
        )

        # Asignar campos adicionales
        transaccion.subtipo = subtipo
        transaccion.caja_destino_id = caja_destino_id
        transaccion.referencia_tipo = referencia_tipo
        transaccion.referencia_id = referencia_id
        transaccion.tipo_cambio = tipo_cambio
        transaccion.comprobante_url = comprobante_url
        transaccion.metadata = metadata or {}

        # Asignar detalles si existen
        if detalles:
            transaccion.detalles = detalles
            # Validar consistencia de totales
            if not transaccion.validar_consistencia_totales():
                raise ValueError("La suma de detalles no coincide con el monto total")

        # Validar transferencia si aplica
        transaccion.validar_transferencia()

        return await self.transaccion_repository.create(transaccion)

    async def get_transaccion_by_id(self, transaccion_id: int) -> Optional[Transaccion]:
        """Obtener transacción por ID"""
        return await self.transaccion_repository.get_by_id(transaccion_id)

    async def get_transaccion_by_numero(self, numero_transaccion: str) -> Optional[Transaccion]:
        """Obtener transacción por número"""
        return await self.transaccion_repository.get_by_numero(numero_transaccion)

    async def update_transaccion(
        self,
        transaccion_id: int,
        updated_by: int,
        subtipo: Optional[str] = None,
        descripcion: Optional[str] = None,
        comprobante_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Transaccion:
        """
        Actualizar transacción (solo campos permitidos)
        """
        transaccion = await self.transaccion_repository.get_by_id(transaccion_id)
        if not transaccion:
            raise ValueError("Transacción no encontrada")

        if not transaccion.puede_ser_editada():
            raise ValueError("La transacción no puede ser editada en su estado actual")

        # Actualizar campos permitidos
        if subtipo is not None:
            transaccion.subtipo = subtipo
        if descripcion is not None:
            transaccion.descripcion = descripcion
        if comprobante_url is not None:
            transaccion.comprobante_url = comprobante_url
        if metadata is not None:
            transaccion.metadata = {**(transaccion.metadata or {}), **metadata}

        transaccion.updated_by = updated_by

        return await self.transaccion_repository.update(transaccion)

    async def confirmar_transaccion(self, transaccion_id: int, confirmed_by: int) -> Transaccion:
        """
        Confirmar/Postear transacción
        - Actualizar saldo de cajas
        - Generar movimientos de inventario
        - Todo en transacción atómica
        """
        transaccion = await self.transaccion_repository.get_by_id(transaccion_id)
        if not transaccion:
            raise ValueError("Transacción no encontrada")

        if not transaccion.puede_ser_confirmada():
            raise ValueError("La transacción no puede ser confirmada")

        # Validaciones adicionales antes de confirmar
        await self._validate_confirmation_rules(transaccion)

        return await self.transaccion_repository.confirmar(transaccion_id, confirmed_by)

    async def anular_transaccion(
        self,
        transaccion_id: int,
        cancelled_by: int,
        motivo: str
    ) -> Transaccion:
        """
        Anular transacción
        - Generar contramovimientos si estaba confirmada
        - Cambiar estado a anulado
        """
        if not motivo or len(motivo.strip()) == 0:
            raise ValueError("Motivo de anulación es requerido")

        transaccion = await self.transaccion_repository.get_by_id(transaccion_id)
        if not transaccion:
            raise ValueError("Transacción no encontrada")

        if not transaccion.puede_ser_anulada():
            raise ValueError("La transacción no puede ser anulada")

        return await self.transaccion_repository.anular(transaccion_id, cancelled_by, motivo)

    async def delete_transaccion(self, transaccion_id: int, deleted_by: int) -> bool:
        """Eliminar transacción (soft delete)"""
        transaccion = await self.transaccion_repository.get_by_id(transaccion_id)
        if not transaccion:
            raise ValueError("Transacción no encontrada")

        if transaccion.estado == EstadoTransaccionEnum.CONFIRMADO:
            raise ValueError("No se puede eliminar una transacción confirmada. Use anular en su lugar.")

        return await self.transaccion_repository.soft_delete(transaccion_id, deleted_by)

    async def restore_transaccion(self, transaccion_id: int, restored_by: int) -> bool:
        """Restaurar transacción eliminada"""
        return await self.transaccion_repository.restore(transaccion_id, restored_by)

    async def get_transacciones_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None,
        order_by: str = "fecha",
        order_direction: str = "desc",
        include_deleted: bool = False
    ) -> Tuple[List[Transaccion], Dict[str, Any]]:
        """Obtener transacciones paginadas con filtros"""
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 20

        return await self.transaccion_repository.get_paginated(
            page=page,
            page_size=page_size,
            filters=filters,
            order_by=order_by,
            order_direction=order_direction,
            include_deleted=include_deleted
        )

    async def search_transacciones(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipo: Optional[TipoTransaccionEnum] = None,
        estado: Optional[EstadoTransaccionEnum] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        cliente_id: Optional[int] = None,
        proveedor_id: Optional[int] = None,
        numero_transaccion: Optional[str] = None,
        referencia_tipo: Optional[ReferenciaEnum] = None,
        referencia_id: Optional[str] = None,
        moneda: Optional[MonedaEnum] = None,
        limit: int = 100
    ) -> List[Transaccion]:
        """Búsqueda avanzada con filtros múltiples"""
        if limit > 100:
            limit = 100

        return await self.transaccion_repository.get_by_filters(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipo=tipo,
            estado=estado,
            sucursal_id=sucursal_id,
            caja_id=caja_id,
            cliente_id=cliente_id,
            proveedor_id=proveedor_id,
            numero_transaccion=numero_transaccion,
            referencia_tipo=referencia_tipo,
            referencia_id=referencia_id,
            moneda=moneda,
            limit=limit
        )

    async def get_saldo_caja(self, caja_id: int) -> Decimal:
        """Obtener saldo actual de una caja"""
        return await self.transaccion_repository.get_saldo_caja(caja_id)

    async def get_stock_producto(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None
    ) -> int:
        """Obtener stock disponible de un producto"""
        return await self.transaccion_repository.get_stock_producto(producto_id, bodega_id)

    async def create_transferencia(
        self,
        sucursal_id: int,
        caja_origen_id: int,
        caja_destino_id: int,
        monto: Decimal,
        descripcion: str,
        created_by: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Transaccion:
        """
        Crear transferencia entre cajas con validaciones específicas
        """
        # Validar transferencia
        validacion = await self.transaccion_repository.validate_transferencia(
            caja_origen_id, caja_destino_id, monto
        )

        if not validacion["es_valida"]:
            raise ValueError(validacion["mensaje"])

        return await self.create_transaccion(
            tipo=TipoTransaccionEnum.TRANSFERENCIA,
            sucursal_id=sucursal_id,
            monto_total=monto,
            created_by=created_by,
            descripcion=descripcion,
            caja_origen_id=caja_origen_id,
            caja_destino_id=caja_destino_id,
            metadata=metadata
        )

    async def create_venta(
        self,
        sucursal_id: int,
        cliente_id: int,
        caja_id: int,
        monto_total: Decimal,
        detalles: List[TransaccionDetalle],
        created_by: int,
        descripcion: Optional[str] = None,
        referencia_id: Optional[str] = None,
        comprobante_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Transaccion:
        """
        Crear venta con validaciones específicas
        """
        # Validar que hay detalles
        if not detalles:
            raise ValueError("Una venta debe tener al menos un detalle")

        # Validar que la caja esté abierta
        if not await self.transaccion_repository.verificar_caja_abierta(caja_id):
            raise ValueError("La caja debe estar abierta para procesar ventas")

        # Validar stock para productos con egreso de inventario
        for detalle in detalles:
            if detalle.producto_id and detalle.movimiento_inventario.value == "egreso":
                stock_actual = await self.get_stock_producto(
                    detalle.producto_id, detalle.bodega_id
                )
                if stock_actual < detalle.cantidad:
                    raise ValueError(
                        f"Stock insuficiente para producto {detalle.producto_id}. "
                        f"Disponible: {stock_actual}, Requerido: {detalle.cantidad}"
                    )

        return await self.create_transaccion(
            tipo=TipoTransaccionEnum.VENTA,
            sucursal_id=sucursal_id,
            monto_total=monto_total,
            created_by=created_by,
            caja_origen_id=caja_id,
            cliente_id=cliente_id,
            descripcion=descripcion,
            referencia_tipo=ReferenciaEnum.FACTURA_VENTA,
            referencia_id=referencia_id,
            comprobante_url=comprobante_url,
            metadata=metadata,
            detalles=detalles
        )

    async def create_compra(
        self,
        sucursal_id: int,
        proveedor_id: int,
        monto_total: Decimal,
        detalles: List[TransaccionDetalle],
        created_by: int,
        descripcion: Optional[str] = None,
        referencia_id: Optional[str] = None,
        comprobante_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Transaccion:
        """
        Crear compra con validaciones específicas
        """
        if not detalles:
            raise ValueError("Una compra debe tener al menos un detalle")

        return await self.create_transaccion(
            tipo=TipoTransaccionEnum.COMPRA,
            sucursal_id=sucursal_id,
            monto_total=monto_total,
            created_by=created_by,
            proveedor_id=proveedor_id,
            descripcion=descripcion,
            referencia_tipo=ReferenciaEnum.FACTURA_COMPRA,
            referencia_id=referencia_id,
            comprobante_url=comprobante_url,
            metadata=metadata,
            detalles=detalles
        )

    async def create_ajuste_inventario(
        self,
        sucursal_id: int,
        producto_id: int,
        bodega_id: int,
        cantidad_ajuste: int,
        costo_unitario: Decimal,
        motivo: str,
        created_by: int,
        observaciones: Optional[str] = None
    ) -> Transaccion:
        """
        Crear ajuste de inventario
        """
        if cantidad_ajuste == 0:
            raise ValueError("La cantidad de ajuste no puede ser cero")

        # Determinar tipo de movimiento
        movimiento = "ingreso" if cantidad_ajuste > 0 else "egreso"
        cantidad_abs = abs(cantidad_ajuste)
        monto_total = Decimal(str(cantidad_abs)) * costo_unitario

        detalle = TransaccionDetalle(
            id=None,
            transaccion_id=None,
            concepto=f"Ajuste de inventario - {motivo}",
            producto_id=producto_id,
            bodega_id=bodega_id,
            movimiento_inventario=movimiento,
            cantidad=Decimal(str(cantidad_abs)),
            precio_unitario=costo_unitario,
            subtotal=monto_total,
            impuesto=Decimal('0.00'),
            total_linea=monto_total,
            notas=observaciones
        )

        return await self.create_transaccion(
            tipo=TipoTransaccionEnum.AJUSTE_INVENTARIO,
            sucursal_id=sucursal_id,
            monto_total=monto_total,
            created_by=created_by,
            origen=OrigenTransaccionEnum.SISTEMA,
            descripcion=f"Ajuste inventario: {motivo}",
            referencia_tipo=ReferenciaEnum.AJUSTE,
            metadata={"motivo": motivo, "cantidad_ajuste": cantidad_ajuste},
            detalles=[detalle]
        )

    async def get_reportes_totales(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        grupo_por: str = "tipo"
    ) -> List[Dict[str, Any]]:
        """Obtener totales para reportes"""
        if fecha_desde > fecha_hasta:
            raise ValueError("Fecha desde no puede ser mayor a fecha hasta")

        return await self.transaccion_repository.get_reportes_totales(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            sucursal_id=sucursal_id,
            grupo_por=grupo_por
        )

    async def get_flujo_caja(
        self,
        caja_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """Obtener flujo de caja por periodo"""
        if fecha_desde > fecha_hasta:
            raise ValueError("Fecha desde no puede ser mayor a fecha hasta")

        return await self.transaccion_repository.get_flujo_caja(
            caja_id=caja_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta
        )

    async def _validate_business_rules(
        self,
        tipo: TipoTransaccionEnum,
        sucursal_id: int,
        caja_origen_id: Optional[int],
        caja_destino_id: Optional[int],
        cliente_id: Optional[int],
        proveedor_id: Optional[int],
        monto_total: Decimal,
        subtipo: Optional[str] = None
    ):
        """Validar reglas de negocio específicas"""

        # Validar transferencias
        if tipo == TipoTransaccionEnum.TRANSFERENCIA:
            if not caja_origen_id or not caja_destino_id:
                raise ValueError("Transferencia requiere caja origen y destino")

            if caja_origen_id == caja_destino_id:
                raise ValueError("Caja origen y destino deben ser diferentes")

            # Validar que ambas cajas estén abiertas y saldo suficiente
            validacion = await self.transaccion_repository.validate_transferencia(
                caja_origen_id, caja_destino_id, monto_total
            )
            if not validacion["es_valida"]:
                raise ValueError(validacion["mensaje"])

        # Validar ventas
        if tipo == TipoTransaccionEnum.VENTA:
            if not cliente_id and subtipo != "venta_contado":
                raise ValueError("Venta requiere cliente_id")

            if not caja_origen_id:
                raise ValueError("Venta requiere caja_origen_id")

            if not await self.transaccion_repository.verificar_caja_abierta(caja_origen_id):
                raise ValueError("La caja debe estar abierta")

        # Validar compras
        if tipo == TipoTransaccionEnum.COMPRA:
            if not proveedor_id:
                raise ValueError("Compra requiere proveedor_id")

        # Validar que cajas estén abiertas para transacciones que las requieren
        if tipo in [TipoTransaccionEnum.INGRESO, TipoTransaccionEnum.EGRESO] and caja_origen_id:
            if not await self.transaccion_repository.verificar_caja_abierta(caja_origen_id):
                raise ValueError("La caja debe estar abierta")

    async def _validate_confirmation_rules(self, transaccion: Transaccion):
        """Validaciones adicionales antes de confirmar"""

        # Para transferencias, verificar saldos actualizados
        if transaccion.tipo == TipoTransaccionEnum.TRANSFERENCIA:
            validacion = await self.transaccion_repository.validate_transferencia(
                transaccion.caja_origen_id,
                transaccion.caja_destino_id,
                transaccion.monto_total
            )
            if not validacion["es_valida"]:
                raise ValueError(f"No se puede confirmar: {validacion['mensaje']}")

        # Para ventas, verificar stock actualizado
        if transaccion.tipo == TipoTransaccionEnum.VENTA:
            for detalle in transaccion.detalles:
                if detalle.producto_id and detalle.movimiento_inventario.value == "egreso":
                    stock_actual = await self.transaccion_repository.get_stock_producto(
                        detalle.producto_id, detalle.bodega_id
                    )
                    if stock_actual < detalle.cantidad:
                        raise ValueError(
                            f"Stock insuficiente para confirmar. "
                            f"Producto {detalle.producto_id}: disponible {stock_actual}, "
                            f"requerido {detalle.cantidad}"
                        )

        # Verificar que las cajas involucradas sigan abiertas
        if transaccion.caja_origen_id:
            if not await self.transaccion_repository.verificar_caja_abierta(transaccion.caja_origen_id):
                raise ValueError("La caja origen debe estar abierta para confirmar")

        if transaccion.caja_destino_id:
            if not await self.transaccion_repository.verificar_caja_abierta(transaccion.caja_destino_id):
                raise ValueError("La caja destino debe estar abierta para confirmar")