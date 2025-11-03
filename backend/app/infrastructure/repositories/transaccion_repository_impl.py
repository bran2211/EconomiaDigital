from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, asc, text, update, delete
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.exc import IntegrityError, NoResultFound

from app.domain.entities.transaccion import (
    Transaccion,
    TransaccionDetalle,
    TipoTransaccionEnum,
    EstadoTransaccionEnum,
    OrigenTransaccionEnum,
    ReferenciaEnum,
    MonedaEnum,
    MovimientoInventarioEnum
)
from app.domain.repositories.transaccion_repository import TransaccionRepository
from app.infrastructure.orm.models import (
    TransaccionModel,
    TransaccionDetalleModel,
    CajaModel,
    ProductoModel,
    MovimientoCajaModel,
    MovimientoInventarioModel,
    UserModel
)


class TransaccionRepositoryImpl(TransaccionRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    def _to_domain(self, model: TransaccionModel) -> Transaccion:
        """Convierte modelo ORM a entidad de dominio"""
        detalles = []
        if model.detalles:
            detalles = [
                TransaccionDetalle(
                    id=detalle.id,
                    transaccion_id=detalle.transaccion_id,
                    concepto=detalle.concepto,
                    producto_id=detalle.producto_id,
                    bodega_id=detalle.bodega_id,
                    movimiento_inventario=MovimientoInventarioEnum(detalle.movimiento_inventario),
                    cantidad=detalle.cantidad,
                    precio_unitario=detalle.precio_unitario,
                    subtotal=detalle.subtotal,
                    impuesto=detalle.impuesto,
                    total_linea=detalle.total_linea,
                    notas=detalle.notas,
                    created_at=detalle.created_at,
                    updated_at=detalle.updated_at
                )
                for detalle in model.detalles
            ]

        return Transaccion(
            id=model.id,
            numero_transaccion=model.numero_transaccion,
            tipo=TipoTransaccionEnum(model.tipo),
            subtipo=model.subtipo,
            estado=EstadoTransaccionEnum(model.estado),
            origen=OrigenTransaccionEnum(model.origen),
            sucursal_id=model.sucursal_id,
            caja_origen_id=model.caja_origen_id,
            caja_destino_id=model.caja_destino_id,
            cliente_id=model.cliente_id,
            proveedor_id=model.proveedor_id,
            referencia_tipo=ReferenciaEnum(model.referencia_tipo) if model.referencia_tipo else None,
            referencia_id=model.referencia_id,
            moneda=MonedaEnum(model.moneda),
            tipo_cambio=model.tipo_cambio,
            monto_total=model.monto_total,
            descripcion=model.descripcion,
            comprobante_url=model.comprobante_url,
            metadata=model.metadata_,
            fecha=model.fecha,
            is_reconciled=model.is_reconciled,
            version=model.version,
            idempotency_key=model.idempotency_key,
            detalles=detalles,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
            created_by=model.created_by,
            updated_by=model.updated_by,
            deleted_by=model.deleted_by
        )

    def _to_model(self, transaccion: Transaccion) -> TransaccionModel:
        """Convierte entidad de dominio a modelo ORM"""
        return TransaccionModel(
            id=transaccion.id,
            numero_transaccion=transaccion.numero_transaccion,
            tipo=transaccion.tipo.value,
            subtipo=transaccion.subtipo,
            estado=transaccion.estado.value,
            origen=transaccion.origen.value,
            sucursal_id=transaccion.sucursal_id,
            caja_origen_id=transaccion.caja_origen_id,
            caja_destino_id=transaccion.caja_destino_id,
            cliente_id=transaccion.cliente_id,
            proveedor_id=transaccion.proveedor_id,
            referencia_tipo=transaccion.referencia_tipo.value if transaccion.referencia_tipo else None,
            referencia_id=transaccion.referencia_id,
            moneda=transaccion.moneda.value,
            tipo_cambio=transaccion.tipo_cambio,
            monto_total=transaccion.monto_total,
            descripcion=transaccion.descripcion,
            comprobante_url=transaccion.comprobante_url,
            metadata_=transaccion.metadata,
            fecha=transaccion.fecha,
            is_reconciled=transaccion.is_reconciled,
            version=transaccion.version,
            idempotency_key=transaccion.idempotency_key,
            created_at=transaccion.created_at,
            updated_at=transaccion.updated_at,
            deleted_at=transaccion.deleted_at,
            created_by=transaccion.created_by,
            updated_by=transaccion.updated_by,
            deleted_by=transaccion.deleted_by
        )

    async def create(self, transaccion: Transaccion) -> Transaccion:
        """Crear nueva transacción"""
        try:
            # Generar número de transacción si no existe
            if not transaccion.numero_transaccion:
                transaccion.numero_transaccion = await self.generate_numero_transaccion(transaccion.sucursal_id)

            model = self._to_model(transaccion)
            model.created_at = datetime.utcnow()

            self.session.add(model)
            await self.session.flush()

            # Crear detalles si existen
            if transaccion.detalles:
                for detalle in transaccion.detalles:
                    detalle_model = TransaccionDetalleModel(
                        transaccion_id=model.id,
                        concepto=detalle.concepto,
                        producto_id=detalle.producto_id,
                        bodega_id=detalle.bodega_id,
                        movimiento_inventario=detalle.movimiento_inventario.value,
                        cantidad=detalle.cantidad,
                        precio_unitario=detalle.precio_unitario,
                        subtotal=detalle.subtotal,
                        impuesto=detalle.impuesto,
                        total_linea=detalle.total_linea,
                        notas=detalle.notas,
                        created_at=datetime.utcnow()
                    )
                    self.session.add(detalle_model)

            await self.session.commit()
            await self.session.refresh(model)

            # Cargar con detalles
            result = await self.session.execute(
                select(TransaccionModel)
                .options(selectinload(TransaccionModel.detalles))
                .where(TransaccionModel.id == model.id)
            )
            transaccion_model = result.scalar_one()

            return self._to_domain(transaccion_model)

        except IntegrityError as e:
            await self.session.rollback()
            raise ValueError(f"Error de integridad al crear transacción: {str(e)}")

    async def get_by_id(self, transaccion_id: int) -> Optional[Transaccion]:
        """Obtener transacción por ID con detalles"""
        result = await self.session.execute(
            select(TransaccionModel)
            .options(selectinload(TransaccionModel.detalles))
            .where(
                and_(
                    TransaccionModel.id == transaccion_id,
                    TransaccionModel.deleted_at.is_(None)
                )
            )
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def get_by_numero(self, numero_transaccion: str) -> Optional[Transaccion]:
        """Obtener transacción por número"""
        result = await self.session.execute(
            select(TransaccionModel)
            .options(selectinload(TransaccionModel.detalles))
            .where(
                and_(
                    TransaccionModel.numero_transaccion == numero_transaccion,
                    TransaccionModel.deleted_at.is_(None)
                )
            )
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def update(self, transaccion: Transaccion) -> Transaccion:
        """Actualizar transacción (solo campos permitidos)"""
        try:
            # Verificar que existe y puede ser editada
            current = await self.get_by_id(transaccion.id)
            if not current:
                raise ValueError("Transacción no encontrada")

            if not current.puede_ser_editada():
                raise ValueError("La transacción no puede ser editada en su estado actual")

            # Actualizar solo campos permitidos
            await self.session.execute(
                update(TransaccionModel)
                .where(TransaccionModel.id == transaccion.id)
                .values(
                    subtipo=transaccion.subtipo,
                    descripcion=transaccion.descripcion,
                    comprobante_url=transaccion.comprobante_url,
                    metadata_=transaccion.metadata,
                    updated_at=datetime.utcnow(),
                    updated_by=transaccion.updated_by,
                    version=TransaccionModel.version + 1
                )
            )

            await self.session.commit()
            return await self.get_by_id(transaccion.id)

        except Exception as e:
            await self.session.rollback()
            raise ValueError(f"Error al actualizar transacción: {str(e)}")

    async def soft_delete(self, transaccion_id: int, deleted_by: int) -> bool:
        """Eliminación suave"""
        try:
            result = await self.session.execute(
                update(TransaccionModel)
                .where(
                    and_(
                        TransaccionModel.id == transaccion_id,
                        TransaccionModel.deleted_at.is_(None)
                    )
                )
                .values(
                    deleted_at=datetime.utcnow(),
                    deleted_by=deleted_by
                )
            )
            await self.session.commit()
            return result.rowcount > 0

        except Exception:
            await self.session.rollback()
            return False

    async def restore(self, transaccion_id: int, restored_by: int) -> bool:
        """Restaurar transacción eliminada"""
        try:
            result = await self.session.execute(
                update(TransaccionModel)
                .where(TransaccionModel.id == transaccion_id)
                .values(
                    deleted_at=None,
                    deleted_by=None,
                    updated_at=datetime.utcnow(),
                    updated_by=restored_by
                )
            )
            await self.session.commit()
            return result.rowcount > 0

        except Exception:
            await self.session.rollback()
            return False

    async def exists_by_idempotency_key(self, idempotency_key: str) -> bool:
        """Verificar si existe transacción con la misma clave de idempotencia"""
        result = await self.session.execute(
            select(func.count(TransaccionModel.id))
            .where(TransaccionModel.idempotency_key == idempotency_key)
        )
        count = result.scalar()
        return count > 0

    async def get_by_idempotency_key(self, idempotency_key: str) -> Optional[Transaccion]:
        """Obtener transacción por clave de idempotencia"""
        result = await self.session.execute(
            select(TransaccionModel)
            .options(selectinload(TransaccionModel.detalles))
            .where(TransaccionModel.idempotency_key == idempotency_key)
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def get_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None,
        order_by: str = "fecha",
        order_direction: str = "desc",
        include_deleted: bool = False
    ) -> Tuple[List[Transaccion], Dict[str, Any]]:
        """Obtener transacciones paginadas con filtros"""

        query = select(TransaccionModel).options(selectinload(TransaccionModel.detalles))

        # Aplicar filtros
        conditions = []
        if not include_deleted:
            conditions.append(TransaccionModel.deleted_at.is_(None))

        if filters:
            if filters.get('tipo'):
                conditions.append(TransaccionModel.tipo == filters['tipo'])
            if filters.get('estado'):
                conditions.append(TransaccionModel.estado == filters['estado'])
            if filters.get('sucursal_id'):
                conditions.append(TransaccionModel.sucursal_id == filters['sucursal_id'])
            if filters.get('caja_id'):
                conditions.append(
                    or_(
                        TransaccionModel.caja_origen_id == filters['caja_id'],
                        TransaccionModel.caja_destino_id == filters['caja_id']
                    )
                )
            if filters.get('cliente_id'):
                conditions.append(TransaccionModel.cliente_id == filters['cliente_id'])
            if filters.get('proveedor_id'):
                conditions.append(TransaccionModel.proveedor_id == filters['proveedor_id'])
            if filters.get('fecha_desde'):
                conditions.append(TransaccionModel.fecha >= filters['fecha_desde'])
            if filters.get('fecha_hasta'):
                conditions.append(TransaccionModel.fecha <= filters['fecha_hasta'])

        if conditions:
            query = query.where(and_(*conditions))

        # Aplicar ordenamiento
        order_column = getattr(TransaccionModel, order_by, TransaccionModel.fecha)
        if order_direction.lower() == "desc":
            query = query.order_by(desc(order_column))
        else:
            query = query.order_by(asc(order_column))

        # Contar total
        count_query = select(func.count(TransaccionModel.id))
        if conditions:
            count_query = count_query.where(and_(*conditions))

        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Aplicar paginación
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await self.session.execute(query)
        models = result.scalars().all()

        transacciones = [self._to_domain(model) for model in models]

        pagination_info = {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }

        return transacciones, pagination_info

    async def confirmar(self, transaccion_id: int, confirmed_by: int) -> Transaccion:
        """Confirmar/Postear transacción con operaciones atómicas"""
        try:
            async with self.session.begin():
                # Obtener transacción
                transaccion = await self.get_by_id(transaccion_id)
                if not transaccion:
                    raise ValueError("Transacción no encontrada")

                if not transaccion.puede_ser_confirmada():
                    raise ValueError("La transacción no puede ser confirmada")

                # Actualizar estado
                await self.session.execute(
                    update(TransaccionModel)
                    .where(TransaccionModel.id == transaccion_id)
                    .values(
                        estado=EstadoTransaccionEnum.CONFIRMADO.value,
                        updated_at=datetime.utcnow(),
                        updated_by=confirmed_by,
                        version=TransaccionModel.version + 1
                    )
                )

                # Procesar movimientos de caja si aplica
                if transaccion.es_caja():
                    await self._procesar_movimientos_caja(transaccion, confirmed_by)

                # Procesar movimientos de inventario
                await self._procesar_movimientos_inventario(transaccion, confirmed_by)

                await self.session.commit()
                return await self.get_by_id(transaccion_id)

        except Exception as e:
            await self.session.rollback()
            raise ValueError(f"Error al confirmar transacción: {str(e)}")

    async def anular(self, transaccion_id: int, cancelled_by: int, motivo: str) -> Transaccion:
        """Anular transacción generando contramovimientos si es necesario"""
        try:
            async with self.session.begin():
                transaccion = await self.get_by_id(transaccion_id)
                if not transaccion:
                    raise ValueError("Transacción no encontrada")

                if not transaccion.puede_ser_anulada():
                    raise ValueError("La transacción no puede ser anulada")

                # Si estaba confirmada, generar contramovimientos
                if transaccion.estado == EstadoTransaccionEnum.CONFIRMADO:
                    await self._generar_contramovimientos(transaccion, cancelled_by, motivo)

                # Actualizar estado
                await self.session.execute(
                    update(TransaccionModel)
                    .where(TransaccionModel.id == transaccion_id)
                    .values(
                        estado=EstadoTransaccionEnum.ANULADO.value,
                        updated_at=datetime.utcnow(),
                        updated_by=cancelled_by,
                        version=TransaccionModel.version + 1,
                        metadata_=func.json_merge_patch(
                            TransaccionModel.metadata_,
                            func.json_object('motivo_anulacion', motivo)
                        )
                    )
                )

                await self.session.commit()
                return await self.get_by_id(transaccion_id)

        except Exception as e:
            await self.session.rollback()
            raise ValueError(f"Error al anular transacción: {str(e)}")

    async def get_saldo_caja(self, caja_id: int) -> Decimal:
        """Obtener saldo actual de una caja"""
        result = await self.session.execute(
            select(func.coalesce(func.sum(MovimientoCajaModel.monto), 0))
            .where(MovimientoCajaModel.caja_id == caja_id)
        )
        return result.scalar() or Decimal('0.00')

    async def verificar_caja_abierta(self, caja_id: int) -> bool:
        """Verificar si una caja está abierta"""
        result = await self.session.execute(
            select(CajaModel.estado)
            .where(CajaModel.id == caja_id)
        )
        estado = result.scalar_one_or_none()
        return estado == "ABIERTA" if estado else False

    async def get_stock_producto(self, producto_id: int, bodega_id: Optional[int] = None) -> int:
        """Obtener stock disponible de un producto"""
        conditions = [MovimientoInventarioModel.producto_id == producto_id]
        if bodega_id:
            conditions.append(
                or_(
                    MovimientoInventarioModel.bodega_origen_id == bodega_id,
                    MovimientoInventarioModel.bodega_destino_id == bodega_id
                )
            )

        result = await self.session.execute(
            select(func.coalesce(func.sum(MovimientoInventarioModel.cantidad), 0))
            .where(and_(*conditions))
        )
        return result.scalar() or 0

    async def generate_numero_transaccion(self, sucursal_id: int) -> str:
        """Generar número único de transacción: TRX-YYYYMMDD-####"""
        fecha_hoy = datetime.now().strftime("%Y%m%d")
        prefijo = f"TRX-{fecha_hoy}"

        # Obtener último número del día
        result = await self.session.execute(
            select(func.max(TransaccionModel.numero_transaccion))
            .where(TransaccionModel.numero_transaccion.like(f"{prefijo}%"))
        )
        ultimo_numero = result.scalar()

        if ultimo_numero:
            ultimo_consecutivo = int(ultimo_numero.split('-')[-1])
            nuevo_consecutivo = ultimo_consecutivo + 1
        else:
            nuevo_consecutivo = 1

        return f"{prefijo}-{nuevo_consecutivo:04d}"

    async def get_by_filters(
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

        query = select(TransaccionModel).options(selectinload(TransaccionModel.detalles))
        conditions = [TransaccionModel.deleted_at.is_(None)]

        if fecha_desde:
            conditions.append(TransaccionModel.fecha >= fecha_desde)
        if fecha_hasta:
            conditions.append(TransaccionModel.fecha <= fecha_hasta)
        if tipo:
            conditions.append(TransaccionModel.tipo == tipo.value)
        if estado:
            conditions.append(TransaccionModel.estado == estado.value)
        if sucursal_id:
            conditions.append(TransaccionModel.sucursal_id == sucursal_id)
        if caja_id:
            conditions.append(
                or_(
                    TransaccionModel.caja_origen_id == caja_id,
                    TransaccionModel.caja_destino_id == caja_id
                )
            )
        if cliente_id:
            conditions.append(TransaccionModel.cliente_id == cliente_id)
        if proveedor_id:
            conditions.append(TransaccionModel.proveedor_id == proveedor_id)
        if numero_transaccion:
            conditions.append(TransaccionModel.numero_transaccion.like(f"%{numero_transaccion}%"))
        if referencia_tipo:
            conditions.append(TransaccionModel.referencia_tipo == referencia_tipo.value)
        if referencia_id:
            conditions.append(TransaccionModel.referencia_id == referencia_id)
        if moneda:
            conditions.append(TransaccionModel.moneda == moneda.value)

        query = query.where(and_(*conditions)).order_by(desc(TransaccionModel.fecha)).limit(limit)

        result = await self.session.execute(query)
        models = result.scalars().all()

        return [self._to_domain(model) for model in models]

    async def get_reportes_totales(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        grupo_por: str = "tipo"
    ) -> List[Dict[str, Any]]:
        """Obtener totales para reportes"""
        # Esta implementación básica agrupa por tipo
        # Se puede extender para otros tipos de agrupación

        conditions = [
            TransaccionModel.deleted_at.is_(None),
            TransaccionModel.fecha >= fecha_desde,
            TransaccionModel.fecha <= fecha_hasta,
            TransaccionModel.estado == EstadoTransaccionEnum.CONFIRMADO.value
        ]

        if sucursal_id:
            conditions.append(TransaccionModel.sucursal_id == sucursal_id)

        result = await self.session.execute(
            select(
                TransaccionModel.tipo,
                func.sum(TransaccionModel.monto_total).label('total'),
                func.count(TransaccionModel.id).label('cantidad'),
                TransaccionModel.moneda
            )
            .where(and_(*conditions))
            .group_by(TransaccionModel.tipo, TransaccionModel.moneda)
        )

        return [
            {
                "grupo": row.tipo,
                "periodo": f"{fecha_desde} - {fecha_hasta}",
                "tipo_transaccion": row.tipo,
                "total_monto": row.total,
                "cantidad_transacciones": row.cantidad,
                "moneda": row.moneda
            }
            for row in result
        ]

    async def get_flujo_caja(
        self,
        caja_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """Obtener flujo de caja por periodo"""
        # Implementación básica del flujo de caja
        result = await self.session.execute(
            select(
                func.sum(
                    func.case(
                        (MovimientoCajaModel.tipo == "INGRESO", MovimientoCajaModel.monto),
                        else_=0
                    )
                ).label('ingresos'),
                func.sum(
                    func.case(
                        (MovimientoCajaModel.tipo == "EGRESO", MovimientoCajaModel.monto),
                        else_=0
                    )
                ).label('egresos')
            )
            .where(
                and_(
                    MovimientoCajaModel.caja_id == caja_id,
                    MovimientoCajaModel.fecha >= fecha_desde,
                    MovimientoCajaModel.fecha <= fecha_hasta
                )
            )
        )

        row = result.first()
        ingresos = row.ingresos or Decimal('0.00')
        egresos = row.egresos or Decimal('0.00')

        return {
            "caja_id": caja_id,
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
            "total_ingresos": ingresos,
            "total_egresos": egresos,
            "saldo_neto": ingresos - egresos
        }

    async def validate_transferencia(
        self,
        caja_origen_id: int,
        caja_destino_id: int,
        monto: Decimal
    ) -> Dict[str, Any]:
        """Validar transferencia entre cajas"""
        if caja_origen_id == caja_destino_id:
            return {
                "es_valida": False,
                "mensaje": "Caja origen y destino deben ser diferentes",
                "detalles": {}
            }

        # Verificar que ambas cajas estén abiertas
        origen_abierta = await self.verificar_caja_abierta(caja_origen_id)
        destino_abierta = await self.verificar_caja_abierta(caja_destino_id)

        if not origen_abierta:
            return {
                "es_valida": False,
                "mensaje": "Caja origen no está abierta",
                "detalles": {"caja_origen_id": caja_origen_id}
            }

        if not destino_abierta:
            return {
                "es_valida": False,
                "mensaje": "Caja destino no está abierta",
                "detalles": {"caja_destino_id": caja_destino_id}
            }

        # Verificar saldo suficiente
        saldo_origen = await self.get_saldo_caja(caja_origen_id)
        if saldo_origen < monto:
            return {
                "es_valida": False,
                "mensaje": f"Saldo insuficiente. Disponible: {saldo_origen}, Requerido: {monto}",
                "detalles": {
                    "saldo_disponible": saldo_origen,
                    "monto_requerido": monto
                }
            }

        return {
            "es_valida": True,
            "mensaje": "Transferencia válida",
            "detalles": {
                "saldo_origen": saldo_origen,
                "monto_transferencia": monto,
                "saldo_resultante": saldo_origen - monto
            }
        }

    async def create_movimiento_caja(
        self,
        caja_id: int,
        tipo: str,
        monto: Decimal,
        concepto: str,
        origen: str,
        referencia: str,
        usuario_id: int,
        recibo_num: Optional[int] = None
    ) -> int:
        """Crear movimiento en tabla movimientos_caja"""
        movimiento = MovimientoCajaModel(
            caja_id=caja_id,
            tipo=tipo,
            monto=monto,
            concepto=concepto,
            origen=origen,
            referencia=referencia,
            usuario_id=usuario_id,
            recibo_num=recibo_num,
            fecha=datetime.utcnow(),
            created_at=datetime.utcnow()
        )

        self.session.add(movimiento)
        await self.session.flush()
        return movimiento.id

    async def create_movimiento_inventario(
        self,
        producto_id: int,
        tipo: str,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        bodega_origen_id: Optional[int],
        bodega_destino_id: Optional[int],
        usuario_id: int,
        observaciones: Optional[str] = None
    ) -> int:
        """Crear movimiento en tabla movimientos_inventario"""
        movimiento = MovimientoInventarioModel(
            producto_id=producto_id,
            tipo=tipo,
            cantidad=cantidad,
            costo_unitario=costo_unitario,
            doc_tipo=doc_tipo,
            doc_ref=doc_ref,
            bodega_origen_id=bodega_origen_id,
            bodega_destino_id=bodega_destino_id,
            usuario_id=usuario_id,
            observaciones=observaciones,
            fecha=datetime.utcnow(),
            created_at=datetime.utcnow()
        )

        self.session.add(movimiento)
        await self.session.flush()
        return movimiento.id

    async def increment_version(self, transaccion_id: int, current_version: int) -> bool:
        """Optimistic locking: incrementar versión si coincide"""
        try:
            result = await self.session.execute(
                update(TransaccionModel)
                .where(
                    and_(
                        TransaccionModel.id == transaccion_id,
                        TransaccionModel.version == current_version
                    )
                )
                .values(version=current_version + 1)
            )
            await self.session.commit()
            return result.rowcount > 0

        except Exception:
            await self.session.rollback()
            return False

    async def _procesar_movimientos_caja(self, transaccion: Transaccion, usuario_id: int):
        """Procesar movimientos de caja según el tipo de transacción"""
        if transaccion.tipo == TipoTransaccionEnum.INGRESO:
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="INGRESO",
                monto=transaccion.monto_total,
                concepto=f"Ingreso - {transaccion.descripcion or transaccion.numero_transaccion}",
                origen="TRANSACCION",
                referencia=transaccion.numero_transaccion,
                usuario_id=usuario_id
            )

        elif transaccion.tipo == TipoTransaccionEnum.EGRESO:
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="EGRESO",
                monto=transaccion.monto_total,
                concepto=f"Egreso - {transaccion.descripcion or transaccion.numero_transaccion}",
                origen="TRANSACCION",
                referencia=transaccion.numero_transaccion,
                usuario_id=usuario_id
            )

        elif transaccion.tipo == TipoTransaccionEnum.TRANSFERENCIA:
            # Egreso de caja origen
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="EGRESO",
                monto=transaccion.monto_total,
                concepto=f"Transferencia enviada - {transaccion.numero_transaccion}",
                origen="TRANSFERENCIA",
                referencia=transaccion.numero_transaccion,
                usuario_id=usuario_id
            )

            # Ingreso a caja destino
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_destino_id,
                tipo="INGRESO",
                monto=transaccion.monto_total,
                concepto=f"Transferencia recibida - {transaccion.numero_transaccion}",
                origen="TRANSFERENCIA",
                referencia=transaccion.numero_transaccion,
                usuario_id=usuario_id
            )

        elif transaccion.tipo == TipoTransaccionEnum.VENTA:
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="INGRESO",
                monto=transaccion.monto_total,
                concepto=f"Venta - {transaccion.numero_transaccion}",
                origen="VENTA",
                referencia=transaccion.numero_transaccion,
                usuario_id=usuario_id
            )

    async def _procesar_movimientos_inventario(self, transaccion: Transaccion, usuario_id: int):
        """Procesar movimientos de inventario según los detalles"""
        for detalle in transaccion.detalles:
            if detalle.producto_id and detalle.movimiento_inventario != MovimientoInventarioEnum.NINGUNO:
                await self.create_movimiento_inventario(
                    producto_id=detalle.producto_id,
                    tipo=detalle.movimiento_inventario.value.upper(),
                    cantidad=int(detalle.cantidad),
                    costo_unitario=detalle.precio_unitario,
                    doc_tipo="TRANSACCION",
                    doc_ref=transaccion.numero_transaccion,
                    bodega_origen_id=detalle.bodega_id if detalle.movimiento_inventario == MovimientoInventarioEnum.EGRESO else None,
                    bodega_destino_id=detalle.bodega_id if detalle.movimiento_inventario == MovimientoInventarioEnum.INGRESO else None,
                    usuario_id=usuario_id,
                    observaciones=detalle.notas
                )

    async def _generar_contramovimientos(self, transaccion: Transaccion, usuario_id: int, motivo: str):
        """Generar contramovimientos para anular una transacción confirmada"""
        # Contramovimientos de caja
        if transaccion.es_caja():
            await self._generar_contramovimientos_caja(transaccion, usuario_id, motivo)

        # Contramovimientos de inventario
        await self._generar_contramovimientos_inventario(transaccion, usuario_id, motivo)

    async def _generar_contramovimientos_caja(self, transaccion: Transaccion, usuario_id: int, motivo: str):
        """Generar contramovimientos de caja"""
        concepto_base = f"Anulación {transaccion.numero_transaccion} - {motivo}"

        if transaccion.tipo == TipoTransaccionEnum.INGRESO:
            # Generar egreso compensatorio
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="EGRESO",
                monto=transaccion.monto_total,
                concepto=concepto_base,
                origen="ANULACION",
                referencia=f"ANUL-{transaccion.numero_transaccion}",
                usuario_id=usuario_id
            )

        elif transaccion.tipo == TipoTransaccionEnum.EGRESO:
            # Generar ingreso compensatorio
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="INGRESO",
                monto=transaccion.monto_total,
                concepto=concepto_base,
                origen="ANULACION",
                referencia=f"ANUL-{transaccion.numero_transaccion}",
                usuario_id=usuario_id
            )

        elif transaccion.tipo == TipoTransaccionEnum.TRANSFERENCIA:
            # Revertir transferencia
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="INGRESO",
                monto=transaccion.monto_total,
                concepto=f"Reverso transferencia enviada - {concepto_base}",
                origen="ANULACION",
                referencia=f"ANUL-{transaccion.numero_transaccion}",
                usuario_id=usuario_id
            )

            await self.create_movimiento_caja(
                caja_id=transaccion.caja_destino_id,
                tipo="EGRESO",
                monto=transaccion.monto_total,
                concepto=f"Reverso transferencia recibida - {concepto_base}",
                origen="ANULACION",
                referencia=f"ANUL-{transaccion.numero_transaccion}",
                usuario_id=usuario_id
            )

        elif transaccion.tipo == TipoTransaccionEnum.VENTA:
            # Generar egreso compensatorio
            await self.create_movimiento_caja(
                caja_id=transaccion.caja_origen_id,
                tipo="EGRESO",
                monto=transaccion.monto_total,
                concepto=concepto_base,
                origen="ANULACION",
                referencia=f"ANUL-{transaccion.numero_transaccion}",
                usuario_id=usuario_id
            )

    async def _generar_contramovimientos_inventario(self, transaccion: Transaccion, usuario_id: int, motivo: str):
        """Generar contramovimientos de inventario"""
        for detalle in transaccion.detalles:
            if detalle.producto_id and detalle.movimiento_inventario != MovimientoInventarioEnum.NINGUNO:
                # Invertir el tipo de movimiento
                tipo_reverso = "INGRESO" if detalle.movimiento_inventario == MovimientoInventarioEnum.EGRESO else "EGRESO"

                await self.create_movimiento_inventario(
                    producto_id=detalle.producto_id,
                    tipo=tipo_reverso,
                    cantidad=int(detalle.cantidad),
                    costo_unitario=detalle.precio_unitario,
                    doc_tipo="ANULACION",
                    doc_ref=f"ANUL-{transaccion.numero_transaccion}",
                    bodega_origen_id=detalle.bodega_id if tipo_reverso == "EGRESO" else None,
                    bodega_destino_id=detalle.bodega_id if tipo_reverso == "INGRESO" else None,
                    usuario_id=usuario_id,
                    observaciones=f"Anulación: {motivo} - {detalle.notas or ''}"
                )