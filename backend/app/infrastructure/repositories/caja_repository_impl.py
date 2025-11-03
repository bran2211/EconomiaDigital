from typing import Optional, Dict, Any, Tuple, List
from datetime import datetime, date
from decimal import Decimal
import math

from sqlalchemy import or_, select, and_, func, asc, desc, update, case, text
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.caja import Caja, EstadoCajaEnum, MonedaEnum, TipoCajaEnum
from app.domain.repositories.caja_repository import CajaRepository
from app.infrastructure.orm.models import (
    CajaModel, MovimientoCajaModel, AperturaCajaModel,
    TipoMovimientoCajaEnum, OrigenMovimientoEnum, UserModel
)
from app.schemas.caja import CajaListParams


class CajaRepositoryImpl(CajaRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    def _model_to_entity(self, model: CajaModel) -> Caja:
        """Convertir modelo ORM a entidad de dominio"""
        return Caja(
            id=model.id,
            codigo=model.codigo,
            nombre=model.nombre,
            sucursal_id=model.sucursal_id,
            usuario_id=model.usuario_id,
            moneda=MonedaEnum(model.moneda),
            tipo_caja=TipoCajaEnum(model.tipo_caja),
            saldo_inicial=model.saldo_inicial,
            saldo_actual=model.saldo_actual,
            limite_efectivo=model.limite_efectivo,
            estado=EstadoCajaEnum(model.estado),
            correlativo_recibo=model.correlativo_recibo,
            activa=model.activa,
            observaciones=model.observaciones,
            created_at=model.created_at,
            updated_at=model.updated_at,
            created_by=model.created_by,
            updated_by=model.updated_by,
            deleted_at=model.deleted_at,
            deleted_by=model.deleted_by,
        )

    def _entity_to_model(self, entity: Caja) -> CajaModel:
        """Convertir entidad de dominio a modelo ORM"""
        model_data = {
            "codigo": entity.codigo,
            "nombre": entity.nombre,
            "sucursal_id": entity.sucursal_id,
            "usuario_id": entity.usuario_id,
            "moneda": entity.moneda.value,
            "tipo_caja": entity.tipo_caja.value,
            "saldo_inicial": entity.saldo_inicial,
            "saldo_actual": entity.saldo_actual,
            "limite_efectivo": entity.limite_efectivo,
            "estado": entity.estado.value,
            "correlativo_recibo": entity.correlativo_recibo,
            "activa": entity.activa,
            "observaciones": entity.observaciones,
            "created_at": entity.created_at,
            "updated_at": entity.updated_at,
            "created_by": entity.created_by,
            "updated_by": entity.updated_by,
            "deleted_at": entity.deleted_at,
            "deleted_by": entity.deleted_by,
        }

        if entity.id:
            model_data["id"] = entity.id

        return CajaModel(**model_data)

    async def create(self, caja: Caja) -> Caja:
        """Crear una nueva caja"""
        model = self._entity_to_model(caja)
        self.session.add(model)
        await self.session.commit()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def get_by_id(self, caja_id: int) -> Optional[Caja]:
        """Obtener caja por ID"""
        query = select(CajaModel).where(CajaModel.id == caja_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            return self._model_to_entity(model)
        return None

    async def get_by_codigo_and_sucursal(self, codigo: str, sucursal_id: int) -> Optional[Caja]:
        """Obtener caja por código y sucursal"""
        query = select(CajaModel).where(
            and_(
                CajaModel.codigo == codigo,
                CajaModel.sucursal_id == sucursal_id,
                CajaModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            return self._model_to_entity(model)
        return None

    async def codigo_exists_in_sucursal(self, codigo: str, sucursal_id: int) -> bool:
        """Verificar si el código existe en la sucursal"""
        query = select(func.count(CajaModel.id)).where(
            and_(
                CajaModel.codigo == codigo,
                CajaModel.sucursal_id == sucursal_id,
                CajaModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        count = result.scalar()
        return count > 0

    async def update(self, caja_id: int, update_data: Dict[str, Any]) -> Caja:
        """Actualizar caja"""
        query = select(CajaModel).where(CajaModel.id == caja_id)
        result = await self.session.execute(query)
        model = result.scalar_one()
        
        for key, value in update_data.items():
            if hasattr(model, key):
                setattr(model, key, value)
        
        await self.session.commit()
        await self.session.refresh(model)
        return self._model_to_entity(model)

    async def soft_delete(self, caja_id: int, deleted_by: int) -> bool:
        """Eliminación suave de caja"""
        update_data = {
            'deleted_at': datetime.utcnow(),
            'deleted_by': deleted_by,
            'activa': False
        }
        await self.update(caja_id, update_data)
        return True

    async def get_cajas_paginated(self, params: CajaListParams) -> Tuple[List[Caja], Dict[str, Any]]:
        """Obtener lista paginada de cajas"""
        # Consulta base
        query = select(CajaModel)
        
        # Filtros
        conditions = []
        
        # Excluir eliminadas a menos que se soliciten
        if not params.include_deleted:
            conditions.append(CajaModel.deleted_at.is_(None))
        
        # Filtro de búsqueda
        if params.search:
            search_term = f"%{params.search}%"
            conditions.append(
                or_(
                    CajaModel.codigo.ilike(search_term),
                    CajaModel.nombre.ilike(search_term)
                )
            )
        
        # Filtro de sucursal
        if params.sucursal_id:
            conditions.append(CajaModel.sucursal_id == params.sucursal_id)
        
        # Filtro de estado
        if params.estado:
            conditions.append(CajaModel.estado == params.estado.value)
        
        # Filtro de moneda
        if params.moneda:
            conditions.append(CajaModel.moneda == params.moneda.value)

        # Filtro de tipo_caja
        if params.tipo_caja:
            conditions.append(CajaModel.tipo_caja == params.tipo_caja.value)

        # Filtro de activa
        if params.activa is not None:
            conditions.append(CajaModel.activa == params.activa)
        
        # Aplicar condiciones
        if conditions:
            query = query.where(and_(*conditions))
        
        # Contar registros totales
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        
        # Calcular paginación
        total_pages = math.ceil(total / params.limit) if total > 0 else 1
        offset = (params.page - 1) * params.limit
        
        # Ordenación
        order_column = getattr(CajaModel, params.order_by, CajaModel.created_at)
        if params.order_direction == "desc":
            query = query.order_by(desc(order_column))
        else:
            query = query.order_by(asc(order_column))
        
        # Aplicar paginación
        query = query.offset(offset).limit(params.limit)
        
        # Ejecutar consulta
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        # Convertir a entidades
        cajas = [self._model_to_entity(model) for model in models]
        
        # Información de paginación
        pagination = {
            "page": params.page,
            "limit": params.limit,
            "total": total,
            "total_pages": total_pages,
            "has_next": params.page < total_pages,
            "has_prev": params.page > 1,
        }
        
        return cajas, pagination

    async def get_cajas_by_sucursal(self, sucursal_id: int, activa_only: bool = True) -> List[Caja]:
        """Obtener todas las cajas de una sucursal"""
        conditions = [
            CajaModel.sucursal_id == sucursal_id,
            CajaModel.deleted_at.is_(None)
        ]
        
        if activa_only:
            conditions.append(CajaModel.activa == True)
        
        query = select(CajaModel).where(and_(*conditions)).order_by(CajaModel.nombre)
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        return [self._model_to_entity(model) for model in models]

    async def get_cajas_abiertas(self, sucursal_id: Optional[int] = None) -> List[Caja]:
        """Obtener todas las cajas abiertas"""
        conditions = [
            CajaModel.estado == EstadoCajaEnum.ABIERTA.value,
            CajaModel.activa == True,
            CajaModel.deleted_at.is_(None)
        ]

        if sucursal_id:
            conditions.append(CajaModel.sucursal_id == sucursal_id)

        query = select(CajaModel).where(and_(*conditions)).order_by(CajaModel.nombre)
        result = await self.session.execute(query)
        models = result.scalars().all()

        return [self._model_to_entity(model) for model in models]

    async def get_by_usuario_id(self, usuario_id: int) -> Optional[Caja]:
        """Obtener caja activa por usuario_id (para cuentas de usuario)"""
        query = select(CajaModel).where(
            and_(
                CajaModel.usuario_id == usuario_id,
                CajaModel.activa == True,
                CajaModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()

        if model:
            return self._model_to_entity(model)
        return None

    async def usuario_tiene_caja_activa(self, usuario_id: int, exclude_caja_id: Optional[int] = None) -> bool:
        """Verificar si un usuario tiene una caja activa (excluye opcionalmente una caja específica)"""
        conditions = [
            CajaModel.usuario_id == usuario_id,
            CajaModel.activa == True,
            CajaModel.deleted_at.is_(None)
        ]

        if exclude_caja_id:
            conditions.append(CajaModel.id != exclude_caja_id)

        query = select(func.count(CajaModel.id)).where(and_(*conditions))
        result = await self.session.execute(query)
        count = result.scalar()
        return count > 0

    async def get_all(self) -> List[Caja]:
        """Obtener todas las cajas activas"""
        query = select(CajaModel).where(
            and_(
                CajaModel.deleted_at.is_(None),
                CajaModel.activa == True
            )
        ).order_by(CajaModel.nombre)
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    async def delete(self, entity_id: int) -> bool:
        """Eliminación permanente de caja"""
        query = select(CajaModel).where(CajaModel.id == entity_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()

        if model:
            await self.session.delete(model)
            await self.session.commit()
            return True
        return False

    async def get_by_codigo(self, codigo: str, sucursal_id: int, include_deleted: bool = False) -> Optional[Caja]:
        """Obtener caja por código y sucursal_id"""
        conditions = [
            CajaModel.codigo == codigo,
            CajaModel.sucursal_id == sucursal_id
        ]

        if not include_deleted:
            conditions.append(CajaModel.deleted_at.is_(None))

        query = select(CajaModel).where(and_(*conditions))
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()

        if model:
            return self._model_to_entity(model)
        return None

    async def codigo_exists(self, codigo: str, sucursal_id: int, exclude_id: Optional[int] = None) -> bool:
        """Verificar si el código existe en la sucursal dada"""
        conditions = [
            CajaModel.codigo == codigo,
            CajaModel.sucursal_id == sucursal_id,
            CajaModel.deleted_at.is_(None)
        ]

        if exclude_id:
            conditions.append(CajaModel.id != exclude_id)

        query = select(func.count(CajaModel.id)).where(and_(*conditions))
        result = await self.session.execute(query)
        count = result.scalar()
        return count > 0

    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 10,
        search: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        estado: Optional[EstadoCajaEnum] = None,
        moneda: Optional[MonedaEnum] = None,
        activa: Optional[bool] = None,
        include_deleted: bool = False,
        order_by: str = "created_at",
        order_direction: str = "desc"
    ) -> Dict[str, Any]:
        """Obtener cajas paginadas con filtros"""
        query = select(CajaModel)
        conditions = []

        if not include_deleted:
            conditions.append(CajaModel.deleted_at.is_(None))

        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    CajaModel.codigo.ilike(search_term),
                    CajaModel.nombre.ilike(search_term)
                )
            )

        if sucursal_id:
            conditions.append(CajaModel.sucursal_id == sucursal_id)

        if estado:
            conditions.append(CajaModel.estado == estado.value)

        if moneda:
            conditions.append(CajaModel.moneda == moneda.value)

        if activa is not None:
            conditions.append(CajaModel.activa == activa)

        if conditions:
            query = query.where(and_(*conditions))

        # Contar registros totales
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Calcular paginación
        total_pages = math.ceil(total / limit) if total > 0 else 1
        offset = (page - 1) * limit

        # Ordenación
        order_column = getattr(CajaModel, order_by, CajaModel.created_at)
        if order_direction == "desc":
            query = query.order_by(desc(order_column))
        else:
            query = query.order_by(asc(order_column))

        # Aplicar paginación
        query = query.offset(offset).limit(limit)

        # Ejecutar consulta
        result = await self.session.execute(query)
        models = result.scalars().all()

        # Convertir a entidades
        cajas = [self._model_to_entity(model) for model in models]

        return {
            "items": cajas,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1,
            }
        }

    async def get_by_sucursal(self, sucursal_id: int, activa_only: bool = True) -> List[Caja]:
        """Obtener cajas por sucursal"""
        conditions = [
            CajaModel.sucursal_id == sucursal_id,
            CajaModel.deleted_at.is_(None)
        ]

        if activa_only:
            conditions.append(CajaModel.activa == True)

        query = select(CajaModel).where(and_(*conditions)).order_by(CajaModel.nombre)
        result = await self.session.execute(query)
        models = result.scalars().all()

        return [self._model_to_entity(model) for model in models]

    async def get_open_cajas(self, sucursal_id: Optional[int] = None) -> List[Caja]:
        """Obtener cajas con estado=abierta"""
        conditions = [
            CajaModel.estado == EstadoCajaEnum.ABIERTA.value,
            CajaModel.activa == True,
            CajaModel.deleted_at.is_(None)
        ]

        if sucursal_id:
            conditions.append(CajaModel.sucursal_id == sucursal_id)

        query = select(CajaModel).where(and_(*conditions)).order_by(CajaModel.nombre)
        result = await self.session.execute(query)
        models = result.scalars().all()

        return [self._model_to_entity(model) for model in models]

    async def get_cajas_by_estado(self, estado: EstadoCajaEnum) -> List[Caja]:
        """Obtener cajas por estado"""
        query = select(CajaModel).where(
            and_(
                CajaModel.estado == estado.value,
                CajaModel.deleted_at.is_(None)
            )
        ).order_by(CajaModel.nombre)
        result = await self.session.execute(query)
        models = result.scalars().all()

        return [self._model_to_entity(model) for model in models]

    async def update_estado(self, caja_id: int, estado: EstadoCajaEnum, updated_by: int) -> bool:
        """Actualizar estado de la caja"""
        stmt = update(CajaModel).where(CajaModel.id == caja_id).values(
            estado=estado.value,
            updated_by=updated_by,
            updated_at=datetime.utcnow()
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0

    async def update_saldo(self, caja_id: int, nuevo_saldo: Decimal, updated_by: int) -> bool:
        """Actualizar saldo_actual"""
        stmt = update(CajaModel).where(CajaModel.id == caja_id).values(
            saldo_actual=nuevo_saldo,
            updated_by=updated_by,
            updated_at=datetime.utcnow()
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0

    async def increment_correlativo(self, caja_id: int) -> int:
        """Incrementar y retornar correlativo_recibo"""
        query = select(CajaModel).where(CajaModel.id == caja_id)
        result = await self.session.execute(query)
        model = result.scalar_one()

        new_correlativo = model.correlativo_recibo + 1

        stmt = update(CajaModel).where(CajaModel.id == caja_id).values(
            correlativo_recibo=new_correlativo,
            updated_at=datetime.utcnow()
        )
        await self.session.execute(stmt)
        await self.session.commit()

        return new_correlativo

    async def restore(self, caja_id: int) -> bool:
        """Restaurar caja eliminada de forma suave"""
        stmt = update(CajaModel).where(CajaModel.id == caja_id).values(
            deleted_at=None,
            deleted_by=None,
            updated_at=datetime.utcnow()
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0

    async def activate_deactivate(self, caja_id: int, activa: bool, updated_by: int) -> bool:
        """Activar o desactivar caja"""
        stmt = update(CajaModel).where(CajaModel.id == caja_id).values(
            activa=activa,
            updated_by=updated_by,
            updated_at=datetime.utcnow()
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0

    async def get_resumen_by_sucursal(
        self,
        sucursal_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Obtener resumen de cajas por sucursal y rango de fechas"""
        conditions = [
            CajaModel.sucursal_id == sucursal_id,
            CajaModel.deleted_at.is_(None)
        ]

        if fecha_desde:
            conditions.append(CajaModel.created_at >= fecha_desde)

        if fecha_hasta:
            conditions.append(CajaModel.created_at <= fecha_hasta)

        query = select(
            func.count(CajaModel.id).label('total_cajas'),
            func.sum(CajaModel.saldo_actual).label('saldo_total'),
            func.count(CajaModel.id).filter(CajaModel.activa == True).label('cajas_activas'),
            func.count(CajaModel.id).filter(CajaModel.estado == EstadoCajaEnum.ABIERTA.value).label('cajas_abiertas')
        ).where(and_(*conditions))

        result = await self.session.execute(query)
        row = result.first()

        return {
            'sucursal_id': sucursal_id,
            'total_cajas': row.total_cajas or 0,
            'saldo_total': float(row.saldo_total or 0),
            'cajas_activas': row.cajas_activas or 0,
            'cajas_abiertas': row.cajas_abiertas or 0
        }

    async def get_resumen_general(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> Dict[str, Any]:
        """Obtener resumen general de cajas"""
        conditions = [CajaModel.deleted_at.is_(None)]

        if fecha_desde:
            conditions.append(CajaModel.created_at >= fecha_desde)

        if fecha_hasta:
            conditions.append(CajaModel.created_at <= fecha_hasta)

        query = select(
            func.count(CajaModel.id).label('total_cajas'),
            func.sum(CajaModel.saldo_actual).label('saldo_total'),
            func.count(CajaModel.id).filter(CajaModel.activa == True).label('cajas_activas'),
            func.count(CajaModel.id).filter(CajaModel.estado == EstadoCajaEnum.ABIERTA.value).label('cajas_abiertas'),
            func.count(func.distinct(CajaModel.sucursal_id)).label('sucursales_con_cajas')
        ).where(and_(*conditions))

        result = await self.session.execute(query)
        row = result.first()

        return {
            'total_cajas': row.total_cajas or 0,
            'saldo_total': float(row.saldo_total or 0),
            'cajas_activas': row.cajas_activas or 0,
            'cajas_abiertas': row.cajas_abiertas or 0,
            'sucursales_con_cajas': row.sucursales_con_cajas or 0
        }

    # =============================
    # Implementaciones de Kardex de Caja
    # =============================

    async def get_kardex_movimientos(
        self,
        caja_id: int,
        page: int = 1,
        page_size: int = 50,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipo_movimiento: Optional[str] = None,  # INGRESO/EGRESO
        origen: Optional[str] = None,  # VENTA/DEVOLUCION/AJUSTE/OTROS
        usuario_id: Optional[int] = None,
        buscar: Optional[str] = None,
        solo_efectivo: bool = False
    ) -> Dict[str, Any]:
        """Obtiene el kardex de movimientos de una caja con saldo acumulado"""

        # Obtener información de la caja
        caja_query = select(CajaModel).where(CajaModel.id == caja_id)
        caja_result = await self.session.execute(caja_query)
        caja_model = caja_result.scalar_one_or_none()

        if not caja_model:
            return {
                "movimientos": [],
                "totales": {"ingresos": 0, "egresos": 0, "saldo_inicial": 0, "saldo_final": 0},
                "pagination": {"page": page, "page_size": page_size, "total": 0, "pages": 0, "has_next": False, "has_prev": False}
            }

        # Construir consulta base con saldo acumulado usando window function
        base_query = select(
            MovimientoCajaModel.fecha_hora,
            MovimientoCajaModel.referencia,
            MovimientoCajaModel.tipo,
            MovimientoCajaModel.origen,
            MovimientoCajaModel.concepto,
            MovimientoCajaModel.monto,
            MovimientoCajaModel.recibo_num,
            func.concat(UserModel.first_name, ' ', UserModel.last_name).label('usuario_nombre'),
            # Calcular monto_mas y monto_menos
            case(
                (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, MovimientoCajaModel.monto),
                else_=0
            ).label('monto_mas'),
            case(
                (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, MovimientoCajaModel.monto),
                else_=0
            ).label('monto_menos'),
            # Saldo acumulado con window function
            (caja_model.saldo_inicial + func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, MovimientoCajaModel.monto),
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, -MovimientoCajaModel.monto),
                    else_=0
                )
            ).over(
                order_by=[MovimientoCajaModel.fecha_hora, MovimientoCajaModel.id]
            )).label('saldo')
        ).select_from(
            MovimientoCajaModel.__table__.join(UserModel, MovimientoCajaModel.usuario_id == UserModel.id)
        ).where(MovimientoCajaModel.caja_id == caja_id)

        # Aplicar filtros
        if fecha_desde:
            base_query = base_query.where(func.date(MovimientoCajaModel.fecha_hora) >= fecha_desde)
        if fecha_hasta:
            base_query = base_query.where(func.date(MovimientoCajaModel.fecha_hora) <= fecha_hasta)
        if tipo_movimiento:
            base_query = base_query.where(MovimientoCajaModel.tipo == TipoMovimientoCajaEnum(tipo_movimiento))
        if origen:
            base_query = base_query.where(MovimientoCajaModel.origen == OrigenMovimientoEnum(origen))
        if usuario_id:
            base_query = base_query.where(MovimientoCajaModel.usuario_id == usuario_id)
        if buscar:
            search_filter = or_(
                MovimientoCajaModel.concepto.ilike(f'%{buscar}%'),
                MovimientoCajaModel.referencia.ilike(f'%{buscar}%')
            )
            base_query = base_query.where(search_filter)

        # Ordenar por fecha y ID
        base_query = base_query.order_by(MovimientoCajaModel.fecha_hora, MovimientoCajaModel.id)

        # Contar total de registros
        count_query = select(func.count()).select_from(
            MovimientoCajaModel.__table__
        ).where(MovimientoCajaModel.caja_id == caja_id)

        # Aplicar los mismos filtros al conteo
        if fecha_desde:
            count_query = count_query.where(func.date(MovimientoCajaModel.fecha_hora) >= fecha_desde)
        if fecha_hasta:
            count_query = count_query.where(func.date(MovimientoCajaModel.fecha_hora) <= fecha_hasta)
        if tipo_movimiento:
            count_query = count_query.where(MovimientoCajaModel.tipo == TipoMovimientoCajaEnum(tipo_movimiento))
        if origen:
            count_query = count_query.where(MovimientoCajaModel.origen == OrigenMovimientoEnum(origen))
        if usuario_id:
            count_query = count_query.where(MovimientoCajaModel.usuario_id == usuario_id)
        if buscar:
            search_filter = or_(
                MovimientoCajaModel.concepto.ilike(f'%{buscar}%'),
                MovimientoCajaModel.referencia.ilike(f'%{buscar}%')
            )
            count_query = count_query.where(search_filter)

        count_result = await self.session.execute(count_query)
        total = count_result.scalar()

        # Paginación
        offset = (page - 1) * page_size
        paginated_query = base_query.offset(offset).limit(page_size)

        # Ejecutar consulta
        result = await self.session.execute(paginated_query)
        rows = result.fetchall()

        # Formatear movimientos
        movimientos = []
        for row in rows:
            movimientos.append({
                "fecha_hora": row.fecha_hora.isoformat(),
                "referencia": row.referencia or "",
                "tipo": row.tipo.value,
                "origen": row.origen.value,
                "concepto": row.concepto,
                "monto_mas": float(row.monto_mas),
                "monto_menos": float(row.monto_menos),
                "saldo": float(row.saldo),
                "usuario": row.usuario_nombre or "",
                "recibo_num": row.recibo_num
            })

        # Calcular totales
        totales_query = select(
            func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, MovimientoCajaModel.monto),
                    else_=0
                )
            ).label('total_ingresos'),
            func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, MovimientoCajaModel.monto),
                    else_=0
                )
            ).label('total_egresos')
        ).where(MovimientoCajaModel.caja_id == caja_id)

        # Aplicar mismos filtros a totales
        if fecha_desde:
            totales_query = totales_query.where(func.date(MovimientoCajaModel.fecha_hora) >= fecha_desde)
        if fecha_hasta:
            totales_query = totales_query.where(func.date(MovimientoCajaModel.fecha_hora) <= fecha_hasta)
        if tipo_movimiento:
            totales_query = totales_query.where(MovimientoCajaModel.tipo == TipoMovimientoCajaEnum(tipo_movimiento))
        if origen:
            totales_query = totales_query.where(MovimientoCajaModel.origen == OrigenMovimientoEnum(origen))
        if usuario_id:
            totales_query = totales_query.where(MovimientoCajaModel.usuario_id == usuario_id)
        if buscar:
            totales_query = totales_query.where(search_filter)

        totales_result = await self.session.execute(totales_query)
        totales_row = totales_result.first()

        total_ingresos = float(totales_row.total_ingresos or 0)
        total_egresos = float(totales_row.total_egresos or 0)
        saldo_inicial = float(caja_model.saldo_inicial)
        saldo_final = saldo_inicial + total_ingresos - total_egresos

        # Paginación
        total_pages = math.ceil(total / page_size) if total > 0 else 1

        return {
            "movimientos": movimientos,
            "totales": {
                "ingresos": total_ingresos,
                "egresos": total_egresos,
                "saldo_inicial": saldo_inicial,
                "saldo_final": saldo_final
            },
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            }
        }

    async def get_resumen_por_origen(
        self,
        caja_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """Obtiene resumen de movimientos agrupados por origen (método de pago)"""

        query = select(
            MovimientoCajaModel.origen,
            func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, MovimientoCajaModel.monto),
                    else_=0
                )
            ).label('total_ingresos'),
            func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, MovimientoCajaModel.monto),
                    else_=0
                )
            ).label('total_egresos'),
            func.count(MovimientoCajaModel.id).label('cantidad_movimientos')
        ).where(MovimientoCajaModel.caja_id == caja_id)

        if fecha_desde:
            query = query.where(func.date(MovimientoCajaModel.fecha_hora) >= fecha_desde)
        if fecha_hasta:
            query = query.where(func.date(MovimientoCajaModel.fecha_hora) <= fecha_hasta)

        query = query.group_by(MovimientoCajaModel.origen).order_by(MovimientoCajaModel.origen)

        result = await self.session.execute(query)
        rows = result.fetchall()

        return [
            {
                "origen": row.origen.value,
                "total_ingresos": Decimal(str(row.total_ingresos or 0)),
                "total_egresos": Decimal(str(row.total_egresos or 0)),
                "cantidad_movimientos": row.cantidad_movimientos or 0
            }
            for row in rows
        ]

    async def calcular_saldo_caja(
        self,
        caja_id: int,
        hasta_fecha: Optional[datetime] = None
    ) -> Decimal:
        """Calcula el saldo actual de una caja hasta una fecha específica"""

        # Obtener saldo inicial de la caja
        caja_query = select(CajaModel.saldo_inicial).where(CajaModel.id == caja_id)
        caja_result = await self.session.execute(caja_query)
        saldo_inicial = caja_result.scalar() or Decimal('0')

        # Calcular movimientos
        movimientos_query = select(
            func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, MovimientoCajaModel.monto),
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, -MovimientoCajaModel.monto),
                    else_=0
                )
            ).label('total_movimientos')
        ).where(MovimientoCajaModel.caja_id == caja_id)

        if hasta_fecha:
            movimientos_query = movimientos_query.where(MovimientoCajaModel.fecha_hora <= hasta_fecha)

        movimientos_result = await self.session.execute(movimientos_query)
        total_movimientos = movimientos_result.scalar() or Decimal('0')

        return saldo_inicial + total_movimientos

    async def get_apertura_actual(self, caja_id: int) -> Optional[Dict[str, Any]]:
        """Obtiene información de la apertura actual de la caja (si está abierta)"""

        query = select(
            AperturaCajaModel.id,
            AperturaCajaModel.fecha_hora,
            AperturaCajaModel.monto_apertura,
            func.concat(UserModel.first_name, ' ', UserModel.last_name).label('usuario_nombre')
        ).select_from(
            AperturaCajaModel.__table__.join(UserModel, AperturaCajaModel.usuario_id == UserModel.id)
        ).where(AperturaCajaModel.caja_id == caja_id).order_by(desc(AperturaCajaModel.fecha_hora)).limit(1)

        result = await self.session.execute(query)
        row = result.first()

        if not row:
            return None

        return {
            "apertura_id": row.id,
            "fecha_apertura": row.fecha_hora.isoformat(),
            "monto_apertura": float(row.monto_apertura),
            "usuario_apertura": row.usuario_nombre
        }

    async def get_movimientos_turno_actual(
        self,
        caja_id: int,
        fecha_apertura: datetime
    ) -> List[Dict[str, Any]]:
        """Obtiene todos los movimientos del turno actual (desde la apertura)"""

        query = select(
            MovimientoCajaModel.fecha_hora,
            MovimientoCajaModel.tipo,
            MovimientoCajaModel.origen,
            MovimientoCajaModel.monto,
            MovimientoCajaModel.concepto,
            MovimientoCajaModel.referencia,
            func.concat(UserModel.first_name, ' ', UserModel.last_name).label('usuario_nombre')
        ).select_from(
            MovimientoCajaModel.__table__.join(UserModel, MovimientoCajaModel.usuario_id == UserModel.id)
        ).where(
            and_(
                MovimientoCajaModel.caja_id == caja_id,
                MovimientoCajaModel.fecha_hora >= fecha_apertura
            )
        ).order_by(MovimientoCajaModel.fecha_hora)

        result = await self.session.execute(query)
        rows = result.fetchall()

        return [
            {
                "fecha_hora": row.fecha_hora.isoformat(),
                "tipo": row.tipo.value,
                "origen": row.origen.value,
                "monto": float(row.monto),
                "concepto": row.concepto,
                "referencia": row.referencia,
                "usuario": row.usuario_nombre
            }
            for row in rows
        ]

    async def generar_reporte_cajas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        tipo_movimiento: Optional[str] = None,
        origen: Optional[str] = None,
        incluir_movimientos: bool = True
    ) -> Dict[str, Any]:
        """
        Genera un reporte de cajas con movimientos y estadísticas.

        Returns:
        {
            "caja_info": {...},  # Info de la caja si caja_id está especificado
            "estadisticas": {
                "total_ingresos": Decimal,
                "total_egresos": Decimal,
                "cantidad_ingresos": int,
                "cantidad_egresos": int,
                "saldo_inicial_periodo": Decimal,
                "saldo_final_periodo": Decimal,
                "diferencia": Decimal,
                "resumen_por_origen": [...]
            },
            "movimientos": [...]  # Si incluir_movimientos=True
        }
        """
        from app.infrastructure.orm.models import BranchModel

        # Información de la caja si está especificada
        caja_info = None
        if caja_id:
            caja_query = select(
                CajaModel.id,
                CajaModel.codigo,
                CajaModel.nombre,
                BranchModel.name.label('sucursal_nombre'),
                CajaModel.estado,
                CajaModel.saldo_inicial,
                CajaModel.saldo_actual,
                CajaModel.moneda
            ).select_from(
                CajaModel.__table__.join(BranchModel, CajaModel.sucursal_id == BranchModel.id)
            ).where(CajaModel.id == caja_id)

            caja_result = await self.session.execute(caja_query)
            caja_row = caja_result.first()

            if caja_row:
                caja_info = {
                    "id": caja_row.id,
                    "codigo": caja_row.codigo,
                    "nombre": caja_row.nombre,
                    "sucursal_nombre": caja_row.sucursal_nombre,
                    "estado": caja_row.estado.value,
                    "saldo_inicial": caja_row.saldo_inicial,
                    "saldo_actual": caja_row.saldo_actual,
                    "moneda": caja_row.moneda.value
                }

        # Construir consulta base para movimientos
        base_conditions = [
            func.date(MovimientoCajaModel.fecha_hora) >= fecha_desde,
            func.date(MovimientoCajaModel.fecha_hora) <= fecha_hasta
        ]

        if caja_id:
            base_conditions.append(MovimientoCajaModel.caja_id == caja_id)
        elif sucursal_id:
            # Filtrar por todas las cajas de la sucursal
            base_conditions.append(CajaModel.sucursal_id == sucursal_id)

        if tipo_movimiento:
            base_conditions.append(MovimientoCajaModel.tipo == TipoMovimientoCajaEnum(tipo_movimiento))

        if origen:
            base_conditions.append(MovimientoCajaModel.origen == OrigenMovimientoEnum(origen))

        # Calcular estadísticas
        stats_query = select(
            func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, MovimientoCajaModel.monto),
                    else_=0
                )
            ).label('total_ingresos'),
            func.sum(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, MovimientoCajaModel.monto),
                    else_=0
                )
            ).label('total_egresos'),
            func.count(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, 1),
                    else_=None
                )
            ).label('cantidad_ingresos'),
            func.count(
                case(
                    (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, 1),
                    else_=None
                )
            ).label('cantidad_egresos')
        ).select_from(MovimientoCajaModel)

        if sucursal_id and not caja_id:
            stats_query = stats_query.join(CajaModel, MovimientoCajaModel.caja_id == CajaModel.id)

        stats_query = stats_query.where(and_(*base_conditions))

        stats_result = await self.session.execute(stats_query)
        stats_row = stats_result.first()

        total_ingresos = Decimal(str(stats_row.total_ingresos or 0))
        total_egresos = Decimal(str(stats_row.total_egresos or 0))
        cantidad_ingresos = stats_row.cantidad_ingresos or 0
        cantidad_egresos = stats_row.cantidad_egresos or 0

        # Calcular saldos del periodo
        if caja_id:
            saldo_inicial_periodo = await self.calcular_saldo_caja(
                caja_id,
                hasta_fecha=datetime.combine(fecha_desde, datetime.min.time())
            )
        else:
            # Para múltiples cajas, sumar saldos iniciales
            cajas_conditions = []
            if sucursal_id:
                cajas_conditions.append(CajaModel.sucursal_id == sucursal_id)
            cajas_conditions.append(CajaModel.deleted_at.is_(None))

            saldo_query = select(func.sum(CajaModel.saldo_inicial)).where(and_(*cajas_conditions))
            saldo_result = await self.session.execute(saldo_query)
            saldo_inicial_periodo = Decimal(str(saldo_result.scalar() or 0))

        saldo_final_periodo = saldo_inicial_periodo + total_ingresos - total_egresos
        diferencia = saldo_final_periodo - saldo_inicial_periodo

        # Obtener resumen por origen
        if caja_id:
            resumen_por_origen_data = await self.get_resumen_por_origen(
                caja_id=caja_id,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta
            )
        else:
            # Para múltiples cajas
            resumen_query = select(
                MovimientoCajaModel.origen,
                func.sum(
                    case(
                        (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.INGRESO, MovimientoCajaModel.monto),
                        else_=0
                    )
                ).label('total_ingresos'),
                func.sum(
                    case(
                        (MovimientoCajaModel.tipo == TipoMovimientoCajaEnum.EGRESO, MovimientoCajaModel.monto),
                        else_=0
                    )
                ).label('total_egresos'),
                func.count(MovimientoCajaModel.id).label('cantidad_movimientos')
            ).select_from(MovimientoCajaModel)

            if sucursal_id:
                resumen_query = resumen_query.join(CajaModel, MovimientoCajaModel.caja_id == CajaModel.id)

            resumen_conditions = [
                func.date(MovimientoCajaModel.fecha_hora) >= fecha_desde,
                func.date(MovimientoCajaModel.fecha_hora) <= fecha_hasta
            ]

            if sucursal_id:
                resumen_conditions.append(CajaModel.sucursal_id == sucursal_id)

            resumen_query = resumen_query.where(and_(*resumen_conditions))
            resumen_query = resumen_query.group_by(MovimientoCajaModel.origen)

            resumen_result = await self.session.execute(resumen_query)
            resumen_rows = resumen_result.fetchall()

            resumen_por_origen_data = [
                {
                    "origen": row.origen.value,
                    "total_ingresos": Decimal(str(row.total_ingresos or 0)),
                    "total_egresos": Decimal(str(row.total_egresos or 0)),
                    "cantidad_movimientos": row.cantidad_movimientos or 0
                }
                for row in resumen_rows
            ]

        # Movimientos detallados si se requieren
        movimientos_data = None
        if incluir_movimientos:
            movimientos_query = select(
                MovimientoCajaModel.fecha_hora,
                MovimientoCajaModel.tipo,
                MovimientoCajaModel.origen,
                MovimientoCajaModel.concepto,
                MovimientoCajaModel.referencia,
                MovimientoCajaModel.monto,
                MovimientoCajaModel.recibo_num,
                func.concat(UserModel.first_name, ' ', UserModel.last_name).label('usuario_nombre')
            ).select_from(
                MovimientoCajaModel.__table__.join(UserModel, MovimientoCajaModel.usuario_id == UserModel.id)
            )

            if sucursal_id and not caja_id:
                movimientos_query = movimientos_query.join(CajaModel, MovimientoCajaModel.caja_id == CajaModel.id)

            movimientos_query = movimientos_query.where(and_(*base_conditions))
            movimientos_query = movimientos_query.order_by(MovimientoCajaModel.fecha_hora)

            movimientos_result = await self.session.execute(movimientos_query)
            movimientos_rows = movimientos_result.fetchall()

            movimientos_data = [
                {
                    "fecha_hora": row.fecha_hora,
                    "tipo": row.tipo.value,
                    "origen": row.origen.value,
                    "concepto": row.concepto,
                    "referencia": row.referencia or "",
                    "monto": Decimal(str(row.monto)),
                    "usuario_nombre": row.usuario_nombre or "",
                    "recibo_num": row.recibo_num
                }
                for row in movimientos_rows
            ]

        return {
            "filtros_aplicados": {
                "fecha_desde": fecha_desde,
                "fecha_hasta": fecha_hasta,
                "sucursal_id": sucursal_id,
                "caja_id": caja_id,
                "tipo_movimiento": tipo_movimiento,
                "origen": origen,
                "incluir_movimientos": incluir_movimientos
            },
            "caja_info": caja_info,
            "estadisticas": {
                "total_ingresos": total_ingresos,
                "total_egresos": total_egresos,
                "cantidad_ingresos": cantidad_ingresos,
                "cantidad_egresos": cantidad_egresos,
                "saldo_inicial_periodo": saldo_inicial_periodo,
                "saldo_final_periodo": saldo_final_periodo,
                "diferencia": diferencia,
                "resumen_por_origen": resumen_por_origen_data,
                "fecha_generacion": datetime.now()
            },
            "movimientos": movimientos_data
        }