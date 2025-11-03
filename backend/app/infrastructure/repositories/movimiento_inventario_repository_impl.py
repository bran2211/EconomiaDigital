from typing import Optional, Dict, Any, List
from datetime import datetime, date
from decimal import Decimal
import math

from sqlalchemy import select, and_, func, asc, desc, or_, text, case
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.movimiento_inventario import MovimientoInventario, TipoMovimientoInventario
from app.domain.repositories.movimiento_inventario_repository import MovimientoInventarioRepository
from app.infrastructure.orm.models import (
    MovimientoInventarioModel, TipoMovimientoInventarioEnum,
    MovimientoStockModel,
    ProductoModel, BranchModel, UserModel
)


class MovimientoInventarioRepositoryImpl(MovimientoInventarioRepository):
    """
    Implementación del repositorio de movimientos de inventario usando SQLAlchemy Async.

    Gestiona la persistencia de movimientos de inventario, cálculos de kardex
    y operaciones de consulta para reportes.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Métodos de mapeo
    # ========================

    def _model_to_entity(self, model: MovimientoInventarioModel) -> MovimientoInventario:
        """Convierte MovimientoInventarioModel a entidad MovimientoInventario"""
        return MovimientoInventario(
            id=model.id,
            producto_id=model.producto_id,
            fecha=model.fecha,
            tipo=TipoMovimientoInventario(model.tipo.value),
            doc_tipo=model.doc_tipo,
            doc_ref=model.doc_ref,
            bodega_origen_id=model.bodega_origen_id,
            bodega_destino_id=model.bodega_destino_id,
            cantidad_in=model.cantidad_in,
            cantidad_out=model.cantidad_out,
            costo_unitario=model.costo_unitario,
            saldo_anterior=model.saldo_anterior,
            saldo_nuevo=model.saldo_nuevo,
            usuario_id=model.usuario_id,
            observaciones=model.observaciones,
            created_at=model.created_at,
            updated_at=model.updated_at,
            created_by=model.created_by,
            updated_by=model.updated_by
        )

    def _entity_to_model(self, entity: MovimientoInventario) -> MovimientoInventarioModel:
        """Convierte entidad MovimientoInventario a MovimientoInventarioModel"""
        return MovimientoInventarioModel(
            id=entity.id,
            producto_id=entity.producto_id,
            fecha=entity.fecha,
            tipo=TipoMovimientoInventarioEnum(entity.tipo.value),
            doc_tipo=entity.doc_tipo,
            doc_ref=entity.doc_ref,
            bodega_origen_id=entity.bodega_origen_id,
            bodega_destino_id=entity.bodega_destino_id,
            cantidad_in=entity.cantidad_in,
            cantidad_out=entity.cantidad_out,
            costo_unitario=entity.costo_unitario,
            saldo_anterior=entity.saldo_anterior,
            saldo_nuevo=entity.saldo_nuevo,
            usuario_id=entity.usuario_id,
            observaciones=entity.observaciones,
            created_by=entity.created_by,
            updated_by=entity.updated_by
        )

    # ========================
    # Operaciones básicas CRUD
    # ========================

    async def create(self, entity: MovimientoInventario) -> MovimientoInventario:
        """Crea un nuevo movimiento de inventario"""
        model = self._entity_to_model(entity)
        model.created_at = datetime.utcnow()
        model.updated_at = datetime.utcnow()

        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)

        return self._model_to_entity(model)

    async def get_by_id(self, entity_id: int) -> Optional[MovimientoInventario]:
        """Obtiene un movimiento por ID"""
        stmt = select(MovimientoInventarioModel).where(
            MovimientoInventarioModel.id == entity_id
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        return self._model_to_entity(model) if model else None

    async def update(self, entity: MovimientoInventario) -> MovimientoInventario:
        """Actualiza un movimiento existente"""
        model = await self.session.get(MovimientoInventarioModel, entity.id)
        if not model:
            raise ValueError(f"MovimientoInventario con ID {entity.id} no encontrado")

        # Actualizar campos
        model.observaciones = entity.observaciones
        model.updated_at = datetime.utcnow()
        model.updated_by = entity.updated_by

        await self.session.flush()
        await self.session.refresh(model)

        return self._model_to_entity(model)

    async def delete(self, entity_id: int) -> bool:
        """Elimina un movimiento (hard delete)"""
        model = await self.session.get(MovimientoInventarioModel, entity_id)
        if not model:
            return False

        await self.session.delete(model)
        await self.session.flush()
        return True

    async def get_by_producto_id(
        self,
        producto_id: int,
        page: int = 1,
        limit: int = 50,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[TipoMovimientoInventario]] = None,
        order_by: str = "fecha",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Obtiene movimientos paginados para un producto específico"""

        # Construir query base
        stmt = select(MovimientoInventarioModel).where(
            MovimientoInventarioModel.producto_id == producto_id
        )

        # Aplicar filtros
        if bodega_id:
            stmt = stmt.where(
                or_(
                    MovimientoInventarioModel.bodega_origen_id == bodega_id,
                    MovimientoInventarioModel.bodega_destino_id == bodega_id
                )
            )

        if fecha_desde:
            stmt = stmt.where(MovimientoInventarioModel.fecha >= fecha_desde)

        if fecha_hasta:
            # Incluir todo el día hasta las 23:59:59
            fecha_hasta_completa = datetime.combine(fecha_hasta, datetime.max.time())
            stmt = stmt.where(MovimientoInventarioModel.fecha <= fecha_hasta_completa)

        if tipos:
            tipos_enum = [TipoMovimientoInventarioEnum(tipo.value) for tipo in tipos]
            stmt = stmt.where(MovimientoInventarioModel.tipo.in_(tipos_enum))

        # Aplicar ordenamiento
        order_column = getattr(MovimientoInventarioModel, order_by, MovimientoInventarioModel.fecha)
        if order_direction.lower() == "desc":
            stmt = stmt.order_by(desc(order_column))
        else:
            stmt = stmt.order_by(asc(order_column))

        # Contar total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar()

        # Aplicar paginación
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)

        # Ejecutar query con relaciones
        stmt = stmt.options(
            selectinload(MovimientoInventarioModel.producto),
            selectinload(MovimientoInventarioModel.bodega_origen),
            selectinload(MovimientoInventarioModel.bodega_destino),
            selectinload(MovimientoInventarioModel.usuario)
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        # Convertir a entidades
        items = [self._model_to_entity(model) for model in models]

        # Calcular metadatos de paginación
        pages = math.ceil(total / limit) if total > 0 else 1
        has_next = page < pages
        has_prev = page > 1

        return {
            "items": items,
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
            "has_next": has_next,
            "has_prev": has_prev
        }

    async def get_kardex_producto(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[TipoMovimientoInventario]] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """Obtiene el kardex completo de un producto con saldos calculados"""

        # Obtener movimientos paginados
        movimientos_data = await self.get_by_producto_id(
            producto_id=producto_id,
            page=page,
            limit=page_size,
            bodega_id=bodega_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipos=tipos,
            order_by="fecha",
            order_direction="asc"  # Orden ascendente para calcular saldos
        )

        # Calcular totales
        totales = await self.calcular_totales_movimientos(
            producto_id=producto_id,
            bodega_id=bodega_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipos=tipos
        )

        # Obtener saldo inicial
        saldo_inicial = await self.get_saldo_inicial(
            producto_id=producto_id,
            bodega_id=bodega_id,
            fecha_desde=fecha_desde
        )

        # Formatear items para el kardex
        items = []
        saldo_actual = saldo_inicial

        for movimiento in movimientos_data["items"]:
            # Determinar bodega a mostrar
            bodega_nombre = None
            if movimiento.bodega_origen_id:
                bodega_origen = await self._get_bodega_nombre(movimiento.bodega_origen_id)
                bodega_nombre = bodega_origen
            elif movimiento.bodega_destino_id:
                bodega_destino = await self._get_bodega_nombre(movimiento.bodega_destino_id)
                bodega_nombre = bodega_destino

            # Calcular nuevo saldo
            saldo_actual = saldo_actual + movimiento.cantidad_neta

            item = {
                "fecha": movimiento.fecha.strftime("%Y-%m-%d"),
                "tipo": movimiento.tipo.value,
                "doc_tipo": movimiento.doc_tipo,
                "doc_ref": movimiento.doc_ref,
                "bodega": bodega_nombre,
                "in": movimiento.cantidad_in,
                "out": movimiento.cantidad_out,
                "saldo": saldo_actual,
                "costo_unitario": float(movimiento.costo_unitario),
                "valor_total": float(movimiento.valor_total),
                "observaciones": movimiento.observaciones
            }
            items.append(item)

        return {
            "items": items,
            "totales": {
                "entradas": totales.get("entradas", 0),
                "salidas": totales.get("salidas", 0),
                "ajustes": totales.get("ajustes", 0),
                "saldo_inicial": saldo_inicial,
                "saldo_final": totales.get("saldo_final", saldo_inicial)
            },
            "pagination": {
                "page": movimientos_data["page"],
                "page_size": movimientos_data["limit"],
                "total": movimientos_data["total"],
                "pages": movimientos_data["pages"],
                "has_next": movimientos_data["has_next"],
                "has_prev": movimientos_data["has_prev"]
            }
        }

    async def _get_bodega_nombre(self, bodega_id: int) -> Optional[str]:
        """Obtiene el nombre de una bodega por ID"""
        stmt = select(BranchModel.name).where(BranchModel.id == bodega_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    # =============================
    # Operaciones de cálculo
    # =============================

    async def calcular_saldo_actual(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        hasta_fecha: Optional[datetime] = None
    ) -> int:
        """
        Obtiene el saldo actual de un producto.

        Si no se especifica bodega_id, obtiene el stock global desde productos.saldo
        Si se especifica bodega_id, obtiene el stock de producto_stock para esa bodega
        """

        # Si se especifica una fecha límite, calculamos desde kardex (histórico)
        if hasta_fecha:
            stmt = select(
                func.coalesce(func.sum(MovimientoInventarioModel.cantidad_in), 0) -
                func.coalesce(func.sum(MovimientoInventarioModel.cantidad_out), 0)
            ).where(MovimientoInventarioModel.producto_id == producto_id)

            if bodega_id:
                stmt = stmt.where(
                    or_(
                        MovimientoInventarioModel.bodega_origen_id == bodega_id,
                        MovimientoInventarioModel.bodega_destino_id == bodega_id
                    )
                )

            stmt = stmt.where(MovimientoInventarioModel.fecha <= hasta_fecha)

            result = await self.session.execute(stmt)
            saldo = result.scalar() or 0
            return max(0, saldo)

        # Si no hay fecha límite, obtener stock actual real
        try:
            if bodega_id:
                # Obtener stock de una bodega específica desde producto_stock
                from app.infrastructure.orm.models import ProductoStockModel

                stmt = select(ProductoStockModel.cantidad).where(
                    ProductoStockModel.producto_id == producto_id,
                    ProductoStockModel.branch_id == bodega_id
                )
                result = await self.session.execute(stmt)
                saldo = result.scalar()
                if saldo is None:
                    saldo = 0
            else:
                # Obtener stock global desde productos.saldo
                stmt = select(ProductoModel.saldo).where(
                    ProductoModel.id == producto_id,
                    ProductoModel.deleted_at.is_(None)
                )
                result = await self.session.execute(stmt)
                saldo = result.scalar()
                if saldo is None:
                    saldo = 0

            return max(0, int(saldo))  # No permitir saldos negativos
        except Exception as e:
            print(f"Error obteniendo saldo actual para producto {producto_id}: {e}")
            # Si hay error, intentar desde la tabla productos directamente
            try:
                stmt = select(ProductoModel.saldo).where(ProductoModel.id == producto_id)
                result = await self.session.execute(stmt)
                saldo = result.scalar()
                return max(0, int(saldo if saldo is not None else 0))
            except:
                return 0

    async def calcular_totales_movimientos(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[TipoMovimientoInventario]] = None
    ) -> Dict[str, Any]:
        """Calcula totales de entradas, salidas y ajustes para un producto"""

        stmt = select(
            func.coalesce(func.sum(MovimientoInventarioModel.cantidad_in), 0).label('total_entradas'),
            func.coalesce(func.sum(MovimientoInventarioModel.cantidad_out), 0).label('total_salidas'),
            func.coalesce(func.sum(
                case(
                    (MovimientoInventarioModel.tipo == TipoMovimientoInventarioEnum.AJUSTE,
                     MovimientoInventarioModel.cantidad_in - MovimientoInventarioModel.cantidad_out),
                    else_=0
                )
            ), 0).label('total_ajustes')
        ).where(MovimientoInventarioModel.producto_id == producto_id)

        # Aplicar filtros
        if bodega_id:
            stmt = stmt.where(
                or_(
                    MovimientoInventarioModel.bodega_origen_id == bodega_id,
                    MovimientoInventarioModel.bodega_destino_id == bodega_id
                )
            )

        if fecha_desde:
            stmt = stmt.where(MovimientoInventarioModel.fecha >= fecha_desde)

        if fecha_hasta:
            fecha_hasta_completa = datetime.combine(fecha_hasta, datetime.max.time())
            stmt = stmt.where(MovimientoInventarioModel.fecha <= fecha_hasta_completa)

        if tipos:
            tipos_enum = [TipoMovimientoInventarioEnum(tipo.value) for tipo in tipos]
            stmt = stmt.where(MovimientoInventarioModel.tipo.in_(tipos_enum))

        result = await self.session.execute(stmt)
        row = result.one()

        # Calcular saldos inicial y final
        saldo_inicial = await self.get_saldo_inicial(producto_id, bodega_id, fecha_desde)
        saldo_final = saldo_inicial + row.total_entradas - row.total_salidas

        return {
            "entradas": row.total_entradas,
            "salidas": row.total_salidas,
            "ajustes": row.total_ajustes,
            "saldo_inicial": saldo_inicial,
            "saldo_final": max(0, saldo_final)
        }

    async def get_saldo_inicial(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None
    ) -> int:
        """Obtiene el saldo inicial para el período especificado"""

        if not fecha_desde:
            return 0

        # Calcular saldo hasta el día anterior
        fecha_limite = datetime.combine(fecha_desde, datetime.min.time())

        return await self.calcular_saldo_actual(
            producto_id=producto_id,
            bodega_id=bodega_id,
            hasta_fecha=fecha_limite
        )

    # =============================
    # Operaciones de registro
    # =============================

    async def registrar_entrada(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        usuario_id: int,
        bodega_destino_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """Registra una entrada de inventario"""

        # Calcular saldo anterior
        saldo_anterior = await self.calcular_saldo_actual(producto_id, bodega_destino_id)

        movimiento = MovimientoInventario(
            producto_id=producto_id,
            fecha=datetime.utcnow(),
            tipo=TipoMovimientoInventario.ENTRADA,
            doc_tipo=doc_tipo,
            doc_ref=doc_ref,
            bodega_destino_id=bodega_destino_id,
            cantidad_in=cantidad,
            cantidad_out=0,
            costo_unitario=costo_unitario,
            saldo_anterior=saldo_anterior,
            saldo_nuevo=saldo_anterior + cantidad,
            usuario_id=usuario_id,
            observaciones=observaciones,
            created_by=usuario_id
        )

        return await self.create(movimiento)

    async def registrar_salida(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        usuario_id: int,
        bodega_origen_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """Registra una salida de inventario"""

        # Verificar stock disponible
        if not await self.verificar_stock_disponible(producto_id, cantidad, bodega_origen_id):
            raise ValueError(f"Stock insuficiente para el producto {producto_id}")

        # Calcular saldo anterior
        saldo_anterior = await self.calcular_saldo_actual(producto_id, bodega_origen_id)

        movimiento = MovimientoInventario(
            producto_id=producto_id,
            fecha=datetime.utcnow(),
            tipo=TipoMovimientoInventario.SALIDA,
            doc_tipo=doc_tipo,
            doc_ref=doc_ref,
            bodega_origen_id=bodega_origen_id,
            cantidad_in=0,
            cantidad_out=cantidad,
            costo_unitario=costo_unitario,
            saldo_anterior=saldo_anterior,
            saldo_nuevo=max(0, saldo_anterior - cantidad),
            usuario_id=usuario_id,
            observaciones=observaciones,
            created_by=usuario_id
        )

        return await self.create(movimiento)

    async def registrar_ajuste(
        self,
        producto_id: int,
        cantidad_ajuste: int,
        costo_unitario: Decimal,
        doc_ref: str,
        usuario_id: int,
        bodega_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """Registra un ajuste de inventario"""

        # Calcular saldo anterior
        saldo_anterior = await self.calcular_saldo_actual(producto_id, bodega_id)

        # Determinar cantidades según el tipo de ajuste
        cantidad_in = cantidad_ajuste if cantidad_ajuste > 0 else 0
        cantidad_out = abs(cantidad_ajuste) if cantidad_ajuste < 0 else 0

        movimiento = MovimientoInventario(
            producto_id=producto_id,
            fecha=datetime.utcnow(),
            tipo=TipoMovimientoInventario.AJUSTE,
            doc_tipo="AJUSTE",
            doc_ref=doc_ref,
            bodega_origen_id=bodega_id if cantidad_ajuste < 0 else None,
            bodega_destino_id=bodega_id if cantidad_ajuste > 0 else None,
            cantidad_in=cantidad_in,
            cantidad_out=cantidad_out,
            costo_unitario=costo_unitario,
            saldo_anterior=saldo_anterior,
            saldo_nuevo=max(0, saldo_anterior + cantidad_ajuste),
            usuario_id=usuario_id,
            observaciones=observaciones,
            created_by=usuario_id
        )

        return await self.create(movimiento)

    async def registrar_transferencia(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_ref: str,
        usuario_id: int,
        bodega_origen_id: int,
        bodega_destino_id: int,
        observaciones: Optional[str] = None
    ) -> List[MovimientoInventario]:
        """Registra una transferencia entre bodegas"""

        if bodega_origen_id == bodega_destino_id:
            raise ValueError("Las bodegas de origen y destino no pueden ser iguales")

        # Verificar stock en bodega origen
        if not await self.verificar_stock_disponible(producto_id, cantidad, bodega_origen_id):
            raise ValueError(f"Stock insuficiente en bodega origen para el producto {producto_id}")

        movimientos = []

        # Registrar salida de bodega origen
        salida = await self.registrar_salida(
            producto_id=producto_id,
            cantidad=cantidad,
            costo_unitario=costo_unitario,
            doc_tipo="TRANSFERENCIA",
            doc_ref=doc_ref,
            usuario_id=usuario_id,
            bodega_origen_id=bodega_origen_id,
            observaciones=observaciones
        )
        movimientos.append(salida)

        # Registrar entrada a bodega destino
        entrada = await self.registrar_entrada(
            producto_id=producto_id,
            cantidad=cantidad,
            costo_unitario=costo_unitario,
            doc_tipo="TRANSFERENCIA",
            doc_ref=doc_ref,
            usuario_id=usuario_id,
            bodega_destino_id=bodega_destino_id,
            observaciones=observaciones
        )
        movimientos.append(entrada)

        return movimientos

    # =============================
    # Consultas especializadas
    # =============================

    async def get_ultimos_movimientos(
        self,
        limite: int = 10,
        producto_id: Optional[int] = None,
        bodega_id: Optional[int] = None
    ) -> List[MovimientoInventario]:
        """Obtiene los últimos movimientos registrados"""

        stmt = select(MovimientoInventarioModel).order_by(
            desc(MovimientoInventarioModel.created_at)
        ).limit(limite)

        if producto_id:
            stmt = stmt.where(MovimientoInventarioModel.producto_id == producto_id)

        if bodega_id:
            stmt = stmt.where(
                or_(
                    MovimientoInventarioModel.bodega_origen_id == bodega_id,
                    MovimientoInventarioModel.bodega_destino_id == bodega_id
                )
            )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._model_to_entity(model) for model in models]

    async def get_movimientos_por_documento(
        self,
        doc_tipo: str,
        doc_ref: str
    ) -> List[MovimientoInventario]:
        """Obtiene todos los movimientos asociados a un documento específico"""

        stmt = select(MovimientoInventarioModel).where(
            and_(
                MovimientoInventarioModel.doc_tipo == doc_tipo,
                MovimientoInventarioModel.doc_ref == doc_ref
            )
        ).order_by(MovimientoInventarioModel.fecha)

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self._model_to_entity(model) for model in models]

    async def get_productos_con_movimientos(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        bodega_id: Optional[int] = None
    ) -> List[int]:
        """Obtiene IDs de productos que tuvieron movimientos en el período"""

        stmt = select(MovimientoInventarioModel.producto_id).distinct()

        if fecha_desde:
            stmt = stmt.where(MovimientoInventarioModel.fecha >= fecha_desde)

        if fecha_hasta:
            fecha_hasta_completa = datetime.combine(fecha_hasta, datetime.max.time())
            stmt = stmt.where(MovimientoInventarioModel.fecha <= fecha_hasta_completa)

        if bodega_id:
            stmt = stmt.where(
                or_(
                    MovimientoInventarioModel.bodega_origen_id == bodega_id,
                    MovimientoInventarioModel.bodega_destino_id == bodega_id
                )
            )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # =============================
    # Validaciones
    # =============================

    async def verificar_stock_disponible(
        self,
        producto_id: int,
        cantidad_requerida: int,
        bodega_id: Optional[int] = None
    ) -> bool:
        """Verifica si hay stock suficiente para una operación de salida"""

        saldo_actual = await self.calcular_saldo_actual(producto_id, bodega_id)
        return saldo_actual >= cantidad_requerida

    async def exists_producto(self, producto_id: int) -> bool:
        """Verifica si existe el producto"""
        stmt = select(func.count()).where(ProductoModel.id == producto_id)
        result = await self.session.execute(stmt)
        return result.scalar() > 0

    async def exists_bodega(self, bodega_id: int) -> bool:
        """Verifica si existe la bodega"""
        stmt = select(func.count()).where(BranchModel.id == bodega_id)
        result = await self.session.execute(stmt)
        return result.scalar() > 0

    # =============================
    # Implementación BaseRepository
    # =============================

    async def get_by_id(self, id: int) -> Optional[MovimientoInventario]:
        """Obtiene un movimiento por su ID"""
        stmt = select(MovimientoInventarioModel).where(MovimientoInventarioModel.id == id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def create(self, entity: MovimientoInventario) -> MovimientoInventario:
        """Crea un nuevo movimiento de inventario"""
        model = self._entity_to_model(entity)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def update(self, entity: MovimientoInventario) -> MovimientoInventario:
        """Actualiza un movimiento existente"""
        model = await self.session.get(MovimientoInventarioModel, entity.id)
        if not model:
            raise ValueError(f"MovimientoInventario with id {entity.id} not found")

        # Actualizar campos
        model.producto_id = entity.producto_id
        model.fecha = entity.fecha
        model.tipo = TipoMovimientoInventarioEnum(entity.tipo.value)
        model.doc_tipo = entity.doc_tipo
        model.doc_ref = entity.doc_ref
        model.bodega_origen_id = entity.bodega_origen_id
        model.bodega_destino_id = entity.bodega_destino_id
        model.cantidad_in = entity.cantidad_in
        model.cantidad_out = entity.cantidad_out
        model.costo_unitario = entity.costo_unitario
        model.usuario_id = entity.usuario_id
        model.observaciones = entity.observaciones

        await self.session.flush()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def delete(self, id: int) -> bool:
        """Elimina un movimiento por su ID"""
        model = await self.session.get(MovimientoInventarioModel, id)
        if not model:
            return False

        await self.session.delete(model)
        await self.session.flush()
        return True

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[MovimientoInventario]:
        """Obtiene todos los movimientos con paginación"""
        stmt = select(MovimientoInventarioModel).offset(skip).limit(limit).order_by(
            desc(MovimientoInventarioModel.fecha)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]