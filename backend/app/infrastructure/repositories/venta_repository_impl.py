from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy import func, and_, or_, text, desc, asc, update
from sqlalchemy.exc import IntegrityError

from app.domain.entities.venta import Venta, DetalleVenta, EstadoVentaEnum, TipoVentaEnum
from app.domain.repositories.venta_repository import VentaRepository, DetalleVentaRepository
from app.infrastructure.orm.models import (
    VentaModel,
    DetalleVentaModel,
    EstadoVentaEnum as EstadoVentaModelEnum,
    TipoVentaEnum as TipoVentaModelEnum,
    ClienteModel,
    UserModel,
    BranchModel,
    CajaModel,
    ProductoModel,
    ProductoStockModel
)
from app.core.exceptions import (
    NotFoundException,
    ValidationException,
    ConflictException
)


class VentaRepositoryImpl(VentaRepository):
    """
    Implementación del repositorio de Venta.

    Maneja todas las operaciones de persistencia para ventas,
    incluyendo validaciones de stock, cambios de estado,
    procesamiento de inventario y caja.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Conversores Entity <-> Model
    # ========================

    def _model_to_entity(self, model: VentaModel) -> Venta:
        """Convierte un modelo ORM a entidad de dominio"""
        venta = Venta(
            id=model.id,
            numero_venta=model.numero_venta,
            cliente_id=model.cliente_id,
            vendedor_id=model.vendedor_id,
            sucursal_id=model.sucursal_id,
            caja_id=model.caja_id,
            fecha_venta=model.fecha_venta,
            estado=EstadoVentaEnum(model.estado.value),
            tipo_venta=TipoVentaEnum(model.tipo_venta.value),
            porcentaje_impuesto=Decimal(str(model.porcentaje_impuesto)),
            subtotal=Decimal(str(model.subtotal)),
            total_descuento=Decimal(str(model.total_descuento)),
            total_impuesto=Decimal(str(model.total_impuesto)),
            total=Decimal(str(model.total)),
            observaciones=model.observaciones,
            serie_factura=model.serie_factura,
            numero_factura=model.numero_factura,
            uuid_factura=model.uuid_factura,
            fecha_autorizacion_sat=model.fecha_autorizacion_sat,
            procesado_inventario=model.procesado_inventario,
            procesado_caja=model.procesado_caja,
            created_at=model.created_at,
            updated_at=model.updated_at,
            created_by=model.created_by,
            updated_by=model.updated_by,
            deleted_at=model.deleted_at,
            deleted_by=model.deleted_by
        )

        # Convertir detalles si están cargados (evitar lazy loading)
        try:
            # Verificar si los detalles están ya cargados (no hacer lazy load)
            if hasattr(model, '__dict__') and 'detalles' in model.__dict__ and model.__dict__['detalles']:
                detalle_repo = DetalleVentaRepositoryImpl(self.session)
                venta.detalles = [
                    detalle_repo._model_to_entity(detalle_model)
                    for detalle_model in model.__dict__['detalles']
                ]
        except Exception:
            # Si hay error cargando detalles, simplemente no los incluimos
            # Los detalles se pueden cargar por separado si es necesario
            pass

        return venta

    def _entity_to_model_data(self, entity: Venta) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        from app.infrastructure.orm.models import OrigenVentaEnum as OrigenVentaModelEnum

        data = {
            "numero_venta": entity.numero_venta,
            "cliente_id": entity.cliente_id,
            "vendedor_id": entity.vendedor_id,
            "sucursal_id": entity.sucursal_id,
            "caja_id": entity.caja_id,
            "fecha_venta": entity.fecha_venta,
            "estado": EstadoVentaModelEnum(entity.estado.value),
            "tipo_venta": TipoVentaModelEnum(entity.tipo_venta.value),
            "porcentaje_impuesto": float(entity.porcentaje_impuesto),
            "subtotal": float(entity.subtotal),
            "total_descuento": float(entity.total_descuento),
            "total_impuesto": float(entity.total_impuesto),
            "total": float(entity.total),
            "observaciones": entity.observaciones,
            "serie_factura": entity.serie_factura,
            "numero_factura": entity.numero_factura,
            "uuid_factura": entity.uuid_factura,
            "fecha_autorizacion_sat": entity.fecha_autorizacion_sat,
            "procesado_inventario": entity.procesado_inventario,
            "procesado_caja": entity.procesado_caja,
            "created_by": entity.created_by,
            "updated_by": entity.updated_by,
            "deleted_by": entity.deleted_by
        }

        # Agregar campos nuevos si existen en la entidad
        if hasattr(entity, 'origen_venta') and entity.origen_venta:
            data["origen_venta"] = OrigenVentaModelEnum(entity.origen_venta.value)

        if hasattr(entity, 'pedido_id') and entity.pedido_id:
            data["pedido_id"] = entity.pedido_id

        return data

    # ========================
    # Operaciones básicas (BaseRepository)
    # ========================

    async def get_by_id(self, venta_id: int) -> Optional[Venta]:
        """Obtiene una venta por ID"""
        try:
            stmt = select(VentaModel).where(
                and_(VentaModel.id == venta_id, VentaModel.deleted_at.is_(None))
            )
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener venta {venta_id}: {str(e)}")

    async def create(self, entity: Venta) -> Venta:
        """Crea una nueva venta"""
        try:
            # Validar relaciones antes de crear
            await self._validate_relationships(entity)

            # Generar número de venta si no existe
            if not entity.numero_venta:
                entity.numero_venta = await self.generate_numero_venta(entity.fecha_venta)

            # Crear modelo
            model_data = self._entity_to_model_data(entity)
            model = VentaModel(**model_data)

            self.session.add(model)
            await self.session.flush()

            # Actualizar la entidad con el ID generado
            entity.id = model.id

            return entity

        except IntegrityError as e:
            if "numero_venta" in str(e):
                raise ConflictException(f"El número de venta {entity.numero_venta} ya existe")
            raise ValidationException(f"Error de integridad al crear venta: {str(e)}")
        except Exception as e:
            raise ValidationException(f"Error al crear venta: {str(e)}")

    async def update(self, entity: Venta) -> Venta:
        """Actualiza una venta existente"""
        try:
            # Validar que la venta existe
            existing = await self.get_by_id(entity.id)
            if not existing:
                raise NotFoundException(f"Venta con ID {entity.id} no encontrada")

            # Validar relaciones
            await self._validate_relationships(entity)

            # Actualizar modelo
            model_data = self._entity_to_model_data(entity)
            model_data['updated_at'] = datetime.now()

            stmt = update(VentaModel).where(VentaModel.id == entity.id).values(**model_data)
            await self.session.execute(stmt)

            return entity

        except NotFoundException:
            raise
        except Exception as e:
            raise ValidationException(f"Error al actualizar venta {entity.id}: {str(e)}")

    async def delete(self, venta_id: int) -> bool:
        """Marca una venta como eliminada (soft delete)"""
        try:
            stmt = update(VentaModel).where(
                and_(VentaModel.id == venta_id, VentaModel.deleted_at.is_(None))
            ).values(deleted_at=datetime.now())

            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al eliminar venta {venta_id}: {str(e)}")

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Venta]:
        """Obtiene todas las ventas no eliminadas"""
        try:
            stmt = select(VentaModel).where(
                VentaModel.deleted_at.is_(None)
            ).offset(skip).limit(limit).order_by(desc(VentaModel.fecha_venta))

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener ventas: {str(e)}")

    # ========================
    # Métodos de conveniencia para compatibilidad
    # ========================

    async def crear_venta(self, entity: Venta) -> Venta:
        """Método de conveniencia que llama a create para mantener compatibilidad"""
        return await self.create(entity)

    async def crear_detalle_venta(self, entity: DetalleVenta) -> DetalleVenta:
        """Método de conveniencia para crear detalles de venta"""
        detalle_repo = DetalleVentaRepositoryImpl(self.session)
        return await detalle_repo.create(entity)

    # ========================
    # Búsquedas específicas
    # ========================

    async def get_by_numero_venta(self, numero_venta: str) -> Optional[Venta]:
        """Busca una venta por su número único"""
        try:
            stmt = select(VentaModel).where(
                and_(
                    VentaModel.numero_venta == numero_venta,
                    VentaModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al buscar venta por número {numero_venta}: {str(e)}")

    async def get_with_detalles(self, venta_id: int) -> Optional[Venta]:
        """Obtiene una venta con todos sus detalles cargados y nombres de relaciones"""
        try:
            stmt = select(
                VentaModel,
                func.concat(ClienteModel.nombres, ' ', ClienteModel.apellidos).label('cliente_nombre'),
                func.concat(UserModel.first_name, ' ', UserModel.last_name).label('vendedor_nombre'),
                BranchModel.name.label('sucursal_nombre'),
                CajaModel.nombre.label('caja_nombre')
            ).options(
                selectinload(VentaModel.detalles)
            ).outerjoin(
                ClienteModel, VentaModel.cliente_id == ClienteModel.id
            ).outerjoin(
                UserModel, VentaModel.vendedor_id == UserModel.id
            ).outerjoin(
                BranchModel, VentaModel.sucursal_id == BranchModel.id
            ).outerjoin(
                CajaModel, VentaModel.caja_id == CajaModel.id
            ).where(
                and_(VentaModel.id == venta_id, VentaModel.deleted_at.is_(None))
            )
            result = await self.session.execute(stmt)
            row = result.first()

            if row:
                venta_model = row[0]  # VentaModel
                cliente_nombre = row[1] or 'N/A'  # cliente_nombre
                vendedor_nombre = row[2] or 'N/A'  # vendedor_nombre
                sucursal_nombre = row[3] or 'N/A'  # sucursal_nombre
                caja_nombre = row[4] or 'N/A'  # caja_nombre

                # Convertir a entidad y agregar nombres
                venta_entity = self._model_to_entity(venta_model)
                venta_entity.cliente_nombre = cliente_nombre
                venta_entity.vendedor_nombre = vendedor_nombre
                venta_entity.sucursal_nombre = sucursal_nombre
                venta_entity.caja_nombre = caja_nombre

                return venta_entity

            return None

        except Exception as e:
            raise ValidationException(f"Error al obtener venta con detalles {venta_id}: {str(e)}")

    async def get_by_id_include_deleted(self, venta_id: int) -> Optional[Venta]:
        """Busca una venta por ID incluyendo las eliminadas (para restore)"""
        try:
            stmt = select(VentaModel).where(VentaModel.id == venta_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener venta (incluir eliminadas) {venta_id}: {str(e)}")

    # ========================
    # Generación de número único
    # ========================

    async def generate_numero_venta(self, fecha_venta: Optional[datetime] = None) -> str:
        """Genera un número único para la venta en formato YYYYMM0000000001"""
        try:
            if not fecha_venta:
                fecha_venta = datetime.now()

            year = fecha_venta.year
            month = fecha_venta.month

            # Obtener el siguiente correlativo para el año/mes
            correlativo = await self.get_next_correlativo(year, month)

            # Formatear el número de venta
            numero_venta = f"{year:04d}{month:02d}{correlativo:010d}"

            return numero_venta

        except Exception as e:
            raise ValidationException(f"Error al generar número de venta: {str(e)}")

    async def get_next_correlativo(self, year: int, month: int) -> int:
        """Obtiene el siguiente correlativo para el año/mes dado"""
        try:
            # Patrón para el año/mes específico
            pattern = f"{year:04d}{month:02d}%"

            # Buscar el último número de venta para el año/mes
            stmt = select(func.max(VentaModel.numero_venta)).where(
                VentaModel.numero_venta.like(pattern)
            )
            result = await self.session.execute(stmt)
            ultimo_numero = result.scalar()

            if ultimo_numero:
                # Extraer el correlativo (últimos 10 dígitos)
                correlativo_actual = int(ultimo_numero[-10:])
                return correlativo_actual + 1
            else:
                # Primer venta del mes
                return 1

        except Exception as e:
            raise ValidationException(f"Error al obtener correlativo para {year:04d}{month:02d}: {str(e)}")

    # ========================
    # Validaciones de existencia
    # ========================

    async def exists_by_numero_venta(self, numero_venta: str) -> bool:
        """Verifica si existe una venta con el número dado"""
        try:
            stmt = select(func.count(VentaModel.id)).where(
                VentaModel.numero_venta == numero_venta
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al verificar existencia de número de venta {numero_venta}: {str(e)}")

    async def validate_cliente_exists_and_active(self, cliente_id: int) -> bool:
        """Valida que el cliente exista y esté activo"""
        try:
            stmt = select(func.count(ClienteModel.id)).where(
                and_(
                    ClienteModel.id == cliente_id,
                    ClienteModel.is_status == True,
                    ClienteModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al validar cliente {cliente_id}: {str(e)}")

    async def validate_vendedor_exists_and_active(self, vendedor_id: int) -> bool:
        """Valida que el vendedor (usuario) exista y esté activo"""
        try:
            stmt = select(func.count(UserModel.id)).where(
                and_(
                    UserModel.id == vendedor_id,
                    UserModel.is_active == True,
                    UserModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al validar vendedor {vendedor_id}: {str(e)}")

    async def validate_sucursal_exists_and_active(self, sucursal_id: int) -> bool:
        """Valida que la sucursal exista y esté activa"""
        try:
            stmt = select(func.count(BranchModel.id)).where(
                and_(
                    BranchModel.id == sucursal_id,
                    BranchModel.is_active == True
                )
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al validar sucursal {sucursal_id}: {str(e)}")

    async def validate_caja_exists_and_can_operate(self, caja_id: int) -> bool:
        """Valida que la caja exista y pueda realizar operaciones"""
        try:
            from app.infrastructure.orm.models import EstadoCajaEnum

            stmt = select(func.count(CajaModel.id)).where(
                and_(
                    CajaModel.id == caja_id,
                    CajaModel.activa == True,
                    CajaModel.estado == EstadoCajaEnum.ABIERTA,
                    CajaModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al validar caja {caja_id}: {str(e)}")

    # ========================
    # Consultas paginadas con filtros
    # ========================

    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        estado: Optional[EstadoVentaEnum] = None,
        tipo_venta: Optional[TipoVentaEnum] = None,
        origen_venta: Optional['OrigenVentaEnum'] = None,
        cliente_id: Optional[int] = None,
        vendedor_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        total_min: Optional[Decimal] = None,
        total_max: Optional[Decimal] = None,
        procesado_inventario: Optional[bool] = None,
        procesado_caja: Optional[bool] = None,
        sort_by: str = "fecha_venta",
        order: str = "desc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene ventas paginadas con filtros opcionales"""
        try:
            # Construir query base con JOIN para obtener información del cliente
            query = select(
                VentaModel,
                func.concat(ClienteModel.nombres, ' ', ClienteModel.apellidos).label('cliente_nombre')
            ).join(
                ClienteModel, VentaModel.cliente_id == ClienteModel.id
            )

            # Filtro de eliminados
            if not include_deleted:
                query = query.where(VentaModel.deleted_at.is_(None))

            # Aplicar filtros
            if search:
                search_term = f"%{search}%"
                query = query.where(
                    or_(
                        VentaModel.numero_venta.ilike(search_term),
                        VentaModel.observaciones.ilike(search_term),
                        ClienteModel.nombres.ilike(search_term),
                        ClienteModel.apellidos.ilike(search_term),
                        ClienteModel.nombre_completo.ilike(search_term)
                    )
                )

            if estado:
                query = query.where(VentaModel.estado == EstadoVentaModelEnum(estado.value))

            if tipo_venta:
                query = query.where(VentaModel.tipo_venta == TipoVentaModelEnum(tipo_venta.value))

            if origen_venta:
                from app.infrastructure.orm.models import OrigenVentaEnum as OrigenVentaModelEnum
                query = query.where(VentaModel.origen_venta == OrigenVentaModelEnum(origen_venta.value))

            if cliente_id:
                query = query.where(VentaModel.cliente_id == cliente_id)

            if vendedor_id:
                query = query.where(VentaModel.vendedor_id == vendedor_id)

            if sucursal_id:
                query = query.where(VentaModel.sucursal_id == sucursal_id)

            if caja_id:
                query = query.where(VentaModel.caja_id == caja_id)

            if fecha_desde:
                query = query.where(VentaModel.fecha_venta >= fecha_desde)

            if fecha_hasta:
                # Agregar 23:59:59 para incluir todo el día
                fecha_hasta_end = datetime.combine(fecha_hasta, datetime.max.time())
                query = query.where(VentaModel.fecha_venta <= fecha_hasta_end)

            if total_min is not None:
                query = query.where(VentaModel.total >= float(total_min))

            if total_max is not None:
                query = query.where(VentaModel.total <= float(total_max))

            if procesado_inventario is not None:
                query = query.where(VentaModel.procesado_inventario == procesado_inventario)

            if procesado_caja is not None:
                query = query.where(VentaModel.procesado_caja == procesado_caja)

            # Contar total - crear una query de conteo separada con el mismo JOIN
            count_query = select(func.count(VentaModel.id)).join(
                ClienteModel, VentaModel.cliente_id == ClienteModel.id
            )

            # Aplicar los mismos filtros para el conteo
            if not include_deleted:
                count_query = count_query.where(VentaModel.deleted_at.is_(None))

            if search:
                search_term = f"%{search}%"
                count_query = count_query.where(
                    or_(
                        VentaModel.numero_venta.ilike(search_term),
                        VentaModel.observaciones.ilike(search_term),
                        ClienteModel.nombres.ilike(search_term),
                        ClienteModel.apellidos.ilike(search_term),
                        ClienteModel.nombre_completo.ilike(search_term)
                    )
                )

            if estado:
                count_query = count_query.where(VentaModel.estado == EstadoVentaModelEnum(estado.value))

            if tipo_venta:
                count_query = count_query.where(VentaModel.tipo_venta == TipoVentaModelEnum(tipo_venta.value))

            if cliente_id:
                count_query = count_query.where(VentaModel.cliente_id == cliente_id)

            if vendedor_id:
                count_query = count_query.where(VentaModel.vendedor_id == vendedor_id)

            if sucursal_id:
                count_query = count_query.where(VentaModel.sucursal_id == sucursal_id)

            if caja_id:
                count_query = count_query.where(VentaModel.caja_id == caja_id)

            if fecha_desde:
                count_query = count_query.where(VentaModel.fecha_venta >= fecha_desde)

            if fecha_hasta:
                fecha_hasta_end = datetime.combine(fecha_hasta, datetime.max.time())
                count_query = count_query.where(VentaModel.fecha_venta <= fecha_hasta_end)

            if total_min is not None:
                count_query = count_query.where(VentaModel.total >= float(total_min))

            if total_max is not None:
                count_query = count_query.where(VentaModel.total <= float(total_max))

            if procesado_inventario is not None:
                count_query = count_query.where(VentaModel.procesado_inventario == procesado_inventario)

            if procesado_caja is not None:
                count_query = count_query.where(VentaModel.procesado_caja == procesado_caja)

            count_result = await self.session.execute(count_query)
            total = count_result.scalar()

            # Aplicar ordenamiento
            if hasattr(VentaModel, sort_by):
                order_column = getattr(VentaModel, sort_by)
                if order.lower() == "desc":
                    query = query.order_by(desc(order_column))
                else:
                    query = query.order_by(asc(order_column))

            # Aplicar paginación
            offset = (page - 1) * limit
            query = query.offset(offset).limit(limit)

            # Ejecutar query
            result = await self.session.execute(query)
            rows = result.all()

            # Convertir a entidades con información del cliente
            items = []
            for row in rows:
                venta_model = row[0]  # VentaModel
                cliente_nombre = row[1]  # cliente_nombre

                # Convertir a entidad y agregar cliente_nombre
                venta_entity = self._model_to_entity(venta_model)
                # Agregar cliente_nombre como atributo temporal
                venta_entity.cliente_nombre = cliente_nombre
                items.append(venta_entity)

            # Calcular metadatos de paginación
            total_pages = (total + limit - 1) // limit
            has_next = page < total_pages
            has_prev = page > 1

            return {
                "items": items,
                "total": total,
                "page": page,
                "limit": limit,
                "pages": total_pages,
                "has_next": has_next,
                "has_prev": has_prev
            }

        except Exception as e:
            raise ValidationException(f"Error al obtener ventas paginadas: {str(e)}")

    # ========================
    # Métodos auxiliares privados
    # ========================

    async def _validate_relationships(self, entity: Venta) -> None:
        """Valida que todas las relaciones existan y estén activas"""
        # Validar cliente
        if not await self.validate_cliente_exists_and_active(entity.cliente_id):
            raise ValidationException(f"Cliente {entity.cliente_id} no existe o no está activo")

        # Validar vendedor
        if not await self.validate_vendedor_exists_and_active(entity.vendedor_id):
            raise ValidationException(f"Vendedor {entity.vendedor_id} no existe o no está activo")

        # Validar sucursal
        if not await self.validate_sucursal_exists_and_active(entity.sucursal_id):
            raise ValidationException(f"Sucursal {entity.sucursal_id} no existe o no está activa")

        # Validar caja
        if not await self.validate_caja_exists_and_can_operate(entity.caja_id):
            raise ValidationException(f"Caja {entity.caja_id} no existe o no puede operar")

    # ========================
    # Métodos de cambio de estado (implementación básica)
    # ========================

    async def cambiar_estado(
        self,
        venta_id: int,
        nuevo_estado: EstadoVentaEnum,
        updated_by: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> bool:
        """Cambia el estado de una venta"""
        try:
            updates = {
                "estado": EstadoVentaModelEnum(nuevo_estado.value),
                "updated_at": datetime.now()
            }

            if updated_by:
                updates["updated_by"] = updated_by

            if observaciones:
                # Agregar observaciones al campo existente
                existing_venta = await self.get_by_id(venta_id)
                if existing_venta and existing_venta.observaciones:
                    updates["observaciones"] = f"{existing_venta.observaciones}\n{observaciones}"
                else:
                    updates["observaciones"] = observaciones

            stmt = update(VentaModel).where(
                and_(VentaModel.id == venta_id, VentaModel.deleted_at.is_(None))
            ).values(**updates)

            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al cambiar estado de venta {venta_id}: {str(e)}")

    async def validar_venta(self, venta_id: int, validado_por: Optional[int] = None) -> bool:
        """Cambia el estado a VALIDADO"""
        return await self.cambiar_estado(
            venta_id,
            EstadoVentaEnum.VALIDADO,
            validado_por,
            "Venta validada"
        )

    async def autorizar_venta(self, venta_id: int, autorizado_por: Optional[int] = None) -> bool:
        """Cambia el estado a AUTORIZADO"""
        return await self.cambiar_estado(
            venta_id,
            EstadoVentaEnum.AUTORIZADO,
            autorizado_por,
            "Venta autorizada"
        )

    async def anular_venta(
        self,
        venta_id: int,
        anulado_por: Optional[int] = None,
        motivo: Optional[str] = None
    ) -> bool:
        """Anula una venta"""
        observacion = f"Venta anulada - {motivo}" if motivo else "Venta anulada"
        return await self.cambiar_estado(
            venta_id,
            EstadoVentaEnum.ANULADO,
            anulado_por,
            observacion
        )

    # ========================
    # Métodos de procesamiento
    # ========================

    async def marcar_inventario_procesado(self, venta_id: int) -> bool:
        """Procesa el inventario y marca como procesado"""
        try:
            # Obtener venta con detalles
            venta_completa = await self.get_with_detalles(venta_id)
            if not venta_completa or not venta_completa.detalles:
                raise ValidationException(f"Venta {venta_id} no encontrada o sin detalles")

            # Procesar cada detalle de venta
            from app.infrastructure.orm.models import MovimientoStockModel, ProductoStockModel, MovimientoInventarioModel, TipoMovimientoInventarioEnum

            for detalle in venta_completa.detalles:
                # Verificar stock actual en producto_stock para la sucursal
                stmt_stock = select(ProductoStockModel.cantidad).where(
                    and_(
                        ProductoStockModel.producto_id == detalle.producto_id,
                        ProductoStockModel.branch_id == venta_completa.sucursal_id
                    )
                )
                result_stock = await self.session.execute(stmt_stock)
                stock_actual = result_stock.scalar()

                # Si no existe registro de stock para esta sucursal, crear uno con cantidad 0
                if stock_actual is None:
                    nuevo_registro_stock = ProductoStockModel(
                        producto_id=detalle.producto_id,
                        branch_id=venta_completa.sucursal_id,
                        cantidad=0,
                        created_at=datetime.now(),
                        created_by=venta_completa.vendedor_id
                    )
                    self.session.add(nuevo_registro_stock)
                    await self.session.flush()
                    stock_actual = 0

                cantidad_salida = int(detalle.cantidad)
                nuevo_stock = stock_actual - cantidad_salida

                if nuevo_stock < 0:
                    raise ValidationException(f"Stock insuficiente para producto {detalle.producto_id} en sucursal {venta_completa.sucursal_id}. Stock actual: {stock_actual}, necesario: {cantidad_salida}")

                # Actualizar stock en producto_stock
                stmt_update_stock = update(ProductoStockModel).where(
                    and_(
                        ProductoStockModel.producto_id == detalle.producto_id,
                        ProductoStockModel.branch_id == venta_completa.sucursal_id
                    )
                ).values(
                    cantidad=nuevo_stock,
                    updated_at=datetime.now(),
                    updated_by=venta_completa.vendedor_id
                )
                await self.session.execute(stmt_update_stock)

                # Sincronizar stock total en productos (suma de todas las sucursales)
                await self.sincronizar_stock_total_producto(detalle.producto_id, venta_completa.vendedor_id)

                # Crear movimiento de stock
                movimiento = MovimientoStockModel(
                    producto_id=detalle.producto_id,
                    branch_id=venta_completa.sucursal_id,
                    tipo_movimiento='SALIDA',
                    cantidad=cantidad_salida,
                    cantidad_anterior=stock_actual,
                    cantidad_nueva=nuevo_stock,
                    motivo='Venta validada',
                    referencia=f"VENTA-{venta_completa.numero_venta}",
                    observaciones=f"Salida por venta #{venta_completa.numero_venta}",
                    created_at=datetime.now(),
                    created_by=venta_completa.vendedor_id
                )
                self.session.add(movimiento)

                # Crear movimiento en kardex (movimientos_inventario)
                movimiento_kardex = MovimientoInventarioModel(
                    producto_id=detalle.producto_id,
                    fecha=datetime.now(),
                    tipo=TipoMovimientoInventarioEnum.SALIDA,
                    doc_tipo='VENTA',
                    doc_ref=venta_completa.numero_venta,
                    bodega_origen_id=venta_completa.sucursal_id,
                    bodega_destino_id=None,
                    cantidad_in=0,
                    cantidad_out=cantidad_salida,
                    costo_unitario=detalle.precio_unitario,
                    saldo_anterior=stock_actual,
                    saldo_nuevo=nuevo_stock,
                    usuario_id=venta_completa.vendedor_id,
                    observaciones=f"Salida por venta #{venta_completa.numero_venta}",
                    created_at=datetime.now(),
                    created_by=venta_completa.vendedor_id
                )
                self.session.add(movimiento_kardex)

            # Marcar venta como inventario procesado
            stmt = update(VentaModel).where(VentaModel.id == venta_id).values(
                procesado_inventario=True,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al procesar inventario {venta_id}: {str(e)}")

    async def marcar_caja_procesada(self, venta_id: int) -> bool:
        """Procesa el movimiento de caja y marca como procesado"""
        try:
            # Obtener venta
            venta = await self.get_by_id(venta_id)
            if not venta:
                raise ValidationException(f"Venta {venta_id} no encontrada")

            # Importar modelos necesarios
            from app.infrastructure.orm.models import (
                MovimientoCajaModel, CajaModel,
                TipoMovimientoCajaEnum, OrigenMovimientoEnum
            )

            # Verificar que la caja esté abierta y activa
            stmt_caja = select(CajaModel).where(CajaModel.id == venta.caja_id)
            result_caja = await self.session.execute(stmt_caja)
            caja = result_caja.scalar_one_or_none()

            if not caja:
                raise ValidationException(f"Caja {venta.caja_id} no encontrada")

            # Actualizar saldo de la caja
            nuevo_saldo = caja.saldo_actual + venta.total
            stmt_update_caja = update(CajaModel).where(
                CajaModel.id == venta.caja_id
            ).values(
                saldo_actual=nuevo_saldo,
                updated_at=datetime.now()
            )
            await self.session.execute(stmt_update_caja)

            # Obtener siguiente número de recibo
            recibo_num = caja.correlativo_recibo
            stmt_update_correlativo = update(CajaModel).where(
                CajaModel.id == venta.caja_id
            ).values(
                correlativo_recibo=recibo_num + 1
            )
            await self.session.execute(stmt_update_correlativo)

            # Crear movimiento de caja
            movimiento = MovimientoCajaModel(
                caja_id=venta.caja_id,
                tipo=TipoMovimientoCajaEnum.INGRESO,
                monto=venta.total,
                concepto=f"Venta #{venta.numero_venta}",
                usuario_id=venta.vendedor_id,
                fecha_hora=datetime.now(),
                origen=OrigenMovimientoEnum.VENTA,
                referencia=venta.numero_venta,
                recibo_num=recibo_num,
                created_at=datetime.now(),
                created_by=venta.vendedor_id
            )
            self.session.add(movimiento)

            # Marcar venta como caja procesada
            stmt = update(VentaModel).where(VentaModel.id == venta_id).values(
                procesado_caja=True,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al procesar caja {venta_id}: {str(e)}")

    async def reversar_inventario(self, venta_id: int) -> bool:
        """Revierte el procesamiento de inventario"""
        try:
            stmt = update(VentaModel).where(VentaModel.id == venta_id).values(
                procesado_inventario=False,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al reversar inventario {venta_id}: {str(e)}")

    async def reversar_caja(self, venta_id: int) -> bool:
        """Revierte el procesamiento de caja"""
        try:
            stmt = update(VentaModel).where(VentaModel.id == venta_id).values(
                procesado_caja=False,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al reversar caja {venta_id}: {str(e)}")

    # ========================
    # Métodos de consulta por estado (implementaciones básicas)
    # ========================

    async def get_by_estado(
        self,
        estado: EstadoVentaEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene ventas filtradas por estado específico"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            estado=estado,
            sucursal_id=sucursal_id
        )

    async def get_pendientes_validacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas en estado CREADO pendientes de validación"""
        return await self.get_by_estado(
            EstadoVentaEnum.CREADO,
            page,
            limit,
            sucursal_id
        )

    async def get_pendientes_autorizacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas en estado VALIDADO pendientes de autorización"""
        return await self.get_by_estado(
            EstadoVentaEnum.VALIDADO,
            page,
            limit,
            sucursal_id
        )

    async def get_pendientes_inventario(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas validadas que no han procesado inventario"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            estado=EstadoVentaEnum.VALIDADO,
            procesado_inventario=False,
            sucursal_id=sucursal_id
        )

    async def get_pendientes_caja(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene ventas autorizadas que no han procesado caja"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            estado=EstadoVentaEnum.AUTORIZADO,
            procesado_caja=False,
            sucursal_id=sucursal_id
        )

    # ========================
    # Validaciones de stock (implementación básica)
    # ========================

    async def validate_stock_disponible(self, detalles: List[DetalleVenta], sucursal_id: Optional[int] = None) -> Dict[int, bool]:
        """Valida si hay stock disponible para todos los productos en una sucursal específica"""
        try:
            resultado = {}

            for detalle in detalles:
                if sucursal_id:
                    stock_actual = await self.get_stock_actual(detalle.producto_id, sucursal_id)
                else:
                    stock_actual = await self.get_stock_actual(detalle.producto_id)
                resultado[detalle.producto_id] = stock_actual >= float(detalle.cantidad)

            return resultado

        except Exception as e:
            raise ValidationException(f"Error al validar stock disponible: {str(e)}")

    async def get_stock_actual(self, producto_id: int, sucursal_id: Optional[int] = None) -> int:
        """Obtiene el stock actual de un producto (total o por sucursal)"""
        try:
            if sucursal_id:
                # Stock de una sucursal específica
                stmt = select(ProductoStockModel.cantidad).where(
                    and_(
                        ProductoStockModel.producto_id == producto_id,
                        ProductoStockModel.branch_id == sucursal_id
                    )
                )
                result = await self.session.execute(stmt)
                stock = result.scalar()
                return stock or 0
            else:
                # Stock total de todas las sucursales
                stmt = select(func.sum(ProductoStockModel.cantidad)).where(
                    ProductoStockModel.producto_id == producto_id
                )
                result = await self.session.execute(stmt)
                stock = result.scalar()
                return stock or 0

        except Exception as e:
            raise ValidationException(f"Error al obtener stock de producto {producto_id}: {str(e)}")

    async def sincronizar_stock_total_producto(self, producto_id: int, updated_by: Optional[int] = None) -> int:
        """Sincroniza el stock total en productos basado en la suma de producto_stock"""
        try:
            # Calcular stock total sumando todas las sucursales
            stmt_total_stock = select(func.sum(ProductoStockModel.cantidad)).where(
                ProductoStockModel.producto_id == producto_id
            )
            result_total = await self.session.execute(stmt_total_stock)
            stock_total = result_total.scalar() or 0

            # Actualizar el saldo total en la tabla productos
            from app.infrastructure.orm.models import ProductoModel
            stmt_update_producto = update(ProductoModel).where(
                ProductoModel.id == producto_id
            ).values(
                saldo=stock_total,
                updated_at=datetime.now(),
                updated_by=updated_by
            )
            await self.session.execute(stmt_update_producto)

            return stock_total

        except Exception as e:
            raise ValidationException(f"Error al sincronizar stock total de producto {producto_id}: {str(e)}")

    # ========================
    # Reportes y estadísticas (implementaciones básicas)
    # ========================

    async def get_ventas_por_periodo(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        vendedor_id: Optional[int] = None,
        estado: Optional[EstadoVentaEnum] = None
    ) -> List[Venta]:
        """Obtiene ventas por período específico"""
        try:
            query = select(VentaModel).where(
                and_(
                    VentaModel.fecha_venta >= fecha_desde,
                    VentaModel.fecha_venta <= datetime.combine(fecha_hasta, datetime.max.time()),
                    VentaModel.deleted_at.is_(None)
                )
            )

            if sucursal_id:
                query = query.where(VentaModel.sucursal_id == sucursal_id)

            if vendedor_id:
                query = query.where(VentaModel.vendedor_id == vendedor_id)

            if estado:
                query = query.where(VentaModel.estado == EstadoVentaModelEnum(estado.value))

            query = query.order_by(VentaModel.fecha_venta)

            result = await self.session.execute(query)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener ventas por período: {str(e)}")

    async def get_estadisticas_ventas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene estadísticas de ventas para un período"""
        try:
            # Query base para el período
            base_query = select(VentaModel).where(
                and_(
                    VentaModel.fecha_venta >= fecha_desde,
                    VentaModel.fecha_venta <= datetime.combine(fecha_hasta, datetime.max.time()),
                    VentaModel.deleted_at.is_(None)
                )
            )

            if sucursal_id:
                base_query = base_query.where(VentaModel.sucursal_id == sucursal_id)

            # Total de ventas
            count_stmt = select(func.count()).select_from(base_query.subquery())
            count_result = await self.session.execute(count_stmt)
            total_ventas = count_result.scalar()

            # Monto total
            sum_stmt = select(func.sum(VentaModel.total)).select_from(base_query.subquery())
            sum_result = await self.session.execute(sum_stmt)
            monto_total = sum_result.scalar() or Decimal('0.00')

            # Promedio de venta
            promedio_venta = monto_total / total_ventas if total_ventas > 0 else Decimal('0.00')

            return {
                "total_ventas": total_ventas,
                "monto_total": float(monto_total),
                "promedio_venta": float(promedio_venta)
            }

        except Exception as e:
            raise ValidationException(f"Error al obtener estadísticas de ventas: {str(e)}")

    # Métodos que requieren implementación completa
    async def get_top_productos_vendidos(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos más vendidos en un período"""
        # Implementación simplificada - requiere join con detalles
        return []

    async def get_top_vendedores(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los vendedores con mejores ventas en un período"""
        # Implementación simplificada
        return []

    async def search_ventas(
        self,
        search_term: str,
        search_fields: List[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Búsqueda avanzada de ventas"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            search=search_term
        )

    async def get_ventas_para_reporte(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        estado: Optional[str] = None,
        tipo_venta: Optional[str] = None,
        origen_venta: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        vendedor_id: Optional[int] = None,
        incluir_detalles: bool = False
    ) -> List[Venta]:
        """Obtiene ventas para reporte con filtros - Devuelve entidades con datos relacionados en metadata"""
        try:
            # Construir query base con joins para obtener datos relacionados
            query = select(VentaModel).options(
                joinedload(VentaModel.cliente),
                joinedload(VentaModel.vendedor),
                joinedload(VentaModel.sucursal),
                joinedload(VentaModel.caja)
            ).where(VentaModel.deleted_at.is_(None))

            # Si se incluyen detalles, agregar join
            if incluir_detalles:
                query = query.options(
                    joinedload(VentaModel.detalles).joinedload(DetalleVentaModel.producto)
                )

            # Aplicar filtros
            conditions = []

            # Filtro de fechas (obligatorio)
            conditions.append(
                func.date(VentaModel.fecha_venta) >= fecha_desde
            )
            conditions.append(
                func.date(VentaModel.fecha_venta) <= fecha_hasta
            )

            # Filtros opcionales
            if estado:
                conditions.append(VentaModel.estado == estado)

            if tipo_venta:
                conditions.append(VentaModel.tipo_venta == tipo_venta)

            if origen_venta:
                conditions.append(VentaModel.origen_venta == origen_venta)

            if sucursal_id:
                conditions.append(VentaModel.sucursal_id == sucursal_id)

            if vendedor_id:
                conditions.append(VentaModel.vendedor_id == vendedor_id)

            if conditions:
                query = query.where(and_(*conditions))

            # Ordenar por fecha
            query = query.order_by(VentaModel.fecha_venta.desc())

            # Ejecutar query
            result = await self.session.execute(query)
            ventas_models = result.unique().scalars().all()

            # Convertir a entidades y agregar metadata con datos relacionados
            ventas_con_metadata = []
            for model in ventas_models:
                venta = self._model_to_entity(model)

                # Agregar datos relacionados como atributos dinámicos (no están en la definición de la entidad)
                # Esto es seguro para reportes ya que es de solo lectura
                venta._cliente_nombre = model.cliente.nombre_completo if model.cliente else "Cliente Desconocido"
                venta._vendedor_nombre = f"{model.vendedor.first_name} {model.vendedor.last_name}" if model.vendedor else "Vendedor Desconocido"
                venta._sucursal_nombre = model.sucursal.name if model.sucursal else "Sucursal Desconocida"

                # Si se incluyen detalles, agregar info de productos
                if incluir_detalles and model.detalles:
                    venta._detalles_info = []
                    for detalle in model.detalles:
                        venta._detalles_info.append({
                            'producto_nombre': detalle.producto.nombre if detalle.producto else "Producto Desconocido",
                            'cantidad': detalle.cantidad,
                            'precio_unitario': detalle.precio_unitario,
                            'descuento': detalle.descuento or Decimal("0"),
                            'subtotal': detalle.subtotal_item
                        })

                ventas_con_metadata.append(venta)

            return ventas_con_metadata

        except Exception as e:
            raise RepositoryException(f"Error obteniendo ventas para reporte: {str(e)}")


class DetalleVentaRepositoryImpl(DetalleVentaRepository):
    """
    Implementación del repositorio de DetalleVenta.

    Maneja todas las operaciones de persistencia para detalles de venta,
    incluyendo cálculos automáticos y validaciones de producto.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Conversores Entity <-> Model
    # ========================

    def _model_to_entity(self, model: DetalleVentaModel) -> DetalleVenta:
        """Convierte un modelo ORM a entidad de dominio"""
        return DetalleVenta(
            id=model.id,
            venta_id=model.venta_id,
            producto_id=model.producto_id,
            descripcion_producto=model.descripcion_producto,
            cantidad=Decimal(str(model.cantidad)),
            precio_unitario=Decimal(str(model.precio_unitario)),
            porcentaje_descuento=Decimal(str(model.porcentaje_descuento)),
            valor_descuento=Decimal(str(model.valor_descuento)),
            porcentaje_impuesto=Decimal(str(model.porcentaje_impuesto)),
            valor_impuesto=Decimal(str(model.valor_impuesto)),
            subtotal_antes_impuesto=Decimal(str(model.subtotal_antes_impuesto)),
            subtotal_item=Decimal(str(model.subtotal_item))
        )

    def _entity_to_model_data(self, entity: DetalleVenta) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        return {
            "venta_id": entity.venta_id,
            "producto_id": entity.producto_id,
            "descripcion_producto": entity.descripcion_producto,
            "cantidad": float(entity.cantidad),
            "precio_unitario": float(entity.precio_unitario),
            "porcentaje_descuento": float(entity.porcentaje_descuento),
            "valor_descuento": float(entity.valor_descuento),
            "porcentaje_impuesto": float(entity.porcentaje_impuesto),
            "valor_impuesto": float(entity.valor_impuesto),
            "subtotal_antes_impuesto": float(entity.subtotal_antes_impuesto),
            "subtotal_item": float(entity.subtotal_item)
        }

    # ========================
    # Operaciones básicas (BaseRepository)
    # ========================

    async def get_by_id(self, detalle_id: int) -> Optional[DetalleVenta]:
        """Obtiene un detalle por ID"""
        try:
            stmt = select(DetalleVentaModel).where(DetalleVentaModel.id == detalle_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener detalle {detalle_id}: {str(e)}")

    async def create(self, entity: DetalleVenta) -> DetalleVenta:
        """Crea un nuevo detalle de venta"""
        try:
            # Validar producto
            if not await self.validate_producto_exists_and_active(entity.producto_id):
                raise ValidationException(f"Producto {entity.producto_id} no existe o no está activo")

            # Crear modelo
            model_data = self._entity_to_model_data(entity)
            model = DetalleVentaModel(**model_data)

            self.session.add(model)
            await self.session.flush()

            # Actualizar la entidad con el ID generado
            entity.id = model.id

            return entity

        except ValidationException:
            raise
        except Exception as e:
            raise ValidationException(f"Error al crear detalle de venta: {str(e)}")

    async def update(self, entity: DetalleVenta) -> DetalleVenta:
        """Actualiza un detalle existente"""
        try:
            # Validar que el detalle existe
            existing = await self.get_by_id(entity.id)
            if not existing:
                raise NotFoundException(f"Detalle con ID {entity.id} no encontrado")

            # Validar producto
            if not await self.validate_producto_exists_and_active(entity.producto_id):
                raise ValidationException(f"Producto {entity.producto_id} no existe o no está activo")

            # Actualizar modelo
            model_data = self._entity_to_model_data(entity)

            stmt = update(DetalleVentaModel).where(DetalleVentaModel.id == entity.id).values(**model_data)
            await self.session.execute(stmt)

            return entity

        except (NotFoundException, ValidationException):
            raise
        except Exception as e:
            raise ValidationException(f"Error al actualizar detalle {entity.id}: {str(e)}")

    async def delete(self, detalle_id: int) -> bool:
        """Elimina un detalle de venta"""
        try:
            stmt = select(DetalleVentaModel).where(DetalleVentaModel.id == detalle_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                await self.session.delete(model)
                return True

            return False

        except Exception as e:
            raise ValidationException(f"Error al eliminar detalle {detalle_id}: {str(e)}")

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[DetalleVenta]:
        """Obtiene todos los detalles"""
        try:
            stmt = select(DetalleVentaModel).offset(skip).limit(limit)
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles: {str(e)}")

    # ========================
    # Búsquedas específicas
    # ========================

    async def get_by_venta_id(self, venta_id: int) -> List[DetalleVenta]:
        """Obtiene todos los detalles de una venta específica"""
        try:
            stmt = select(DetalleVentaModel).where(
                DetalleVentaModel.venta_id == venta_id
            ).order_by(DetalleVentaModel.id)

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles de venta {venta_id}: {str(e)}")

    async def get_by_producto_id(
        self,
        producto_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[DetalleVenta]:
        """Obtiene todos los detalles que incluyen un producto específico"""
        try:
            stmt = select(DetalleVentaModel).join(VentaModel).where(
                DetalleVentaModel.producto_id == producto_id
            )

            if fecha_desde:
                stmt = stmt.where(VentaModel.fecha_venta >= fecha_desde)

            if fecha_hasta:
                fecha_hasta_end = datetime.combine(fecha_hasta, datetime.max.time())
                stmt = stmt.where(VentaModel.fecha_venta <= fecha_hasta_end)

            stmt = stmt.order_by(VentaModel.fecha_venta.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles por producto {producto_id}: {str(e)}")

    # ========================
    # Validaciones
    # ========================

    async def validate_producto_exists_and_active(self, producto_id: int) -> bool:
        """Valida que el producto exista y esté activo"""
        try:
            stmt = select(func.count(ProductoModel.id)).where(
                and_(
                    ProductoModel.id == producto_id,
                    ProductoModel.is_status == True,
                    ProductoModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al validar producto {producto_id}: {str(e)}")

    async def get_precio_actual_producto(self, producto_id: int) -> Optional[Decimal]:
        """Obtiene el precio actual de un producto"""
        try:
            stmt = select(ProductoModel.precio_unitario).where(
                and_(
                    ProductoModel.id == producto_id,
                    ProductoModel.is_status == True,
                    ProductoModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            precio = result.scalar()

            return Decimal(str(precio)) if precio else None

        except Exception as e:
            raise ValidationException(f"Error al obtener precio de producto {producto_id}: {str(e)}")

    # ========================
    # Operaciones en lote
    # ========================

    async def create_multiple(self, detalles: List[DetalleVenta]) -> List[DetalleVenta]:
        """Crea múltiples detalles en una sola transacción"""
        try:
            created_detalles = []

            for detalle in detalles:
                # Validar producto
                if not await self.validate_producto_exists_and_active(detalle.producto_id):
                    raise ValidationException(f"Producto {detalle.producto_id} no existe o no está activo")

                # Crear modelo
                model_data = self._entity_to_model_data(detalle)
                model = DetalleVentaModel(**model_data)

                self.session.add(model)
                created_detalles.append(detalle)

            await self.session.flush()

            # Actualizar IDs generados
            for i, model in enumerate(self.session.new):
                if isinstance(model, DetalleVentaModel):
                    created_detalles[i].id = model.id

            return created_detalles

        except ValidationException:
            raise
        except Exception as e:
            raise ValidationException(f"Error al crear múltiples detalles: {str(e)}")

    async def update_multiple(self, detalles: List[DetalleVenta]) -> List[DetalleVenta]:
        """Actualiza múltiples detalles en una sola transacción"""
        try:
            for detalle in detalles:
                await self.update(detalle)

            return detalles

        except Exception as e:
            raise ValidationException(f"Error al actualizar múltiples detalles: {str(e)}")

    async def delete_by_venta_id(self, venta_id: int) -> bool:
        """Elimina todos los detalles de una venta específica"""
        try:
            stmt = select(DetalleVentaModel).where(DetalleVentaModel.venta_id == venta_id)
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            for model in models:
                await self.session.delete(model)

            return len(models) > 0

        except Exception as e:
            raise ValidationException(f"Error al eliminar detalles de venta {venta_id}: {str(e)}")

    # ========================
    # Cálculos y totales
    # ========================

    async def recalcular_totales_venta(self, venta_id: int) -> Dict[str, Decimal]:
        """Recalcula y retorna los totales de una venta basado en sus detalles"""
        try:
            stmt = select(
                func.sum(DetalleVentaModel.subtotal_antes_impuesto).label('subtotal'),
                func.sum(DetalleVentaModel.valor_descuento).label('total_descuento'),
                func.sum(DetalleVentaModel.valor_impuesto).label('total_impuesto'),
                func.sum(DetalleVentaModel.subtotal_item).label('total')
            ).where(DetalleVentaModel.venta_id == venta_id)

            result = await self.session.execute(stmt)
            row = result.first()

            return {
                "subtotal": Decimal(str(row.subtotal or 0)),
                "total_descuento": Decimal(str(row.total_descuento or 0)),
                "total_impuesto": Decimal(str(row.total_impuesto or 0)),
                "total": Decimal(str(row.total or 0))
            }

        except Exception as e:
            raise ValidationException(f"Error al recalcular totales de venta {venta_id}: {str(e)}")

    # ========================
    # Reportes por detalle (implementaciones básicas)
    # ========================

    async def get_productos_mas_vendidos(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        origen_venta: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene estadísticas de productos más vendidos"""
        try:
            # Query para agrupar ventas de productos
            query = select(
                ProductoModel.id.label('producto_id'),
                ProductoModel.nombre.label('descripcion_producto'),
                func.sum(DetalleVentaModel.cantidad).label('cantidad_vendida'),
                func.sum(DetalleVentaModel.subtotal_item).label('monto_total'),
                func.count(DetalleVentaModel.id).label('numero_ventas')
            ).join(
                DetalleVentaModel, ProductoModel.id == DetalleVentaModel.producto_id
            ).join(
                VentaModel, DetalleVentaModel.venta_id == VentaModel.id
            ).where(
                and_(
                    VentaModel.fecha_venta >= fecha_desde,
                    VentaModel.fecha_venta <= datetime.combine(fecha_hasta, datetime.max.time()),
                    VentaModel.deleted_at.is_(None)
                )
            )

            # Filtro por sucursal
            if sucursal_id:
                query = query.where(VentaModel.sucursal_id == sucursal_id)

            # Filtro por origen de venta
            if origen_venta:
                from app.infrastructure.orm.models import OrigenVentaEnum as OrigenVentaModelEnum
                query = query.where(VentaModel.origen_venta == OrigenVentaModelEnum(origen_venta))

            # Agrupar por producto y ordenar por cantidad vendida
            query = query.group_by(
                ProductoModel.id,
                ProductoModel.nombre
            ).order_by(
                desc(func.sum(DetalleVentaModel.cantidad))
            ).limit(limit)

            result = await self.session.execute(query)
            rows = result.all()

            # Convertir a lista de diccionarios
            productos_vendidos = []
            for row in rows:
                productos_vendidos.append({
                    'producto_id': row.producto_id,
                    'descripcion_producto': row.descripcion_producto,
                    'cantidad_vendida': float(row.cantidad_vendida or 0),
                    'monto_total': float(row.monto_total or 0),
                    'numero_ventas': row.numero_ventas or 0
                })

            return productos_vendidos

        except Exception as e:
            raise ValidationException(f"Error al obtener productos más vendidos: {str(e)}")

    async def get_estadisticas_por_producto(
        self,
        producto_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """Obtiene estadísticas detalladas de un producto específico"""
        try:
            stmt = select(
                func.sum(DetalleVentaModel.cantidad).label('cantidad_vendida'),
                func.sum(DetalleVentaModel.subtotal_item).label('monto_total'),
                func.count(DetalleVentaModel.id).label('numero_ventas'),
                func.avg(DetalleVentaModel.precio_unitario).label('precio_promedio')
            ).join(VentaModel).where(
                and_(
                    DetalleVentaModel.producto_id == producto_id,
                    VentaModel.fecha_venta >= fecha_desde,
                    VentaModel.fecha_venta <= datetime.combine(fecha_hasta, datetime.max.time()),
                    VentaModel.deleted_at.is_(None)
                )
            )

            result = await self.session.execute(stmt)
            row = result.first()

            return {
                "cantidad_vendida": float(row.cantidad_vendida or 0),
                "monto_total": float(row.monto_total or 0),
                "numero_ventas": row.numero_ventas or 0,
                "precio_promedio": float(row.precio_promedio or 0)
            }

        except Exception as e:
            raise ValidationException(f"Error al obtener estadísticas de producto {producto_id}: {str(e)}")

    async def get_ventas_para_reporte(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        estado: Optional[str] = None,
        tipo_venta: Optional[str] = None,
        origen_venta: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        vendedor_id: Optional[int] = None,
        incluir_detalles: bool = False
    ) -> List[Venta]:
        """Obtiene ventas para reporte con filtros - Implementado en VentaRepository"""
        # Este método está definido en DetalleVentaRepository por error
        # La implementación real está en VentaRepositoryImpl
        # Por compatibilidad, delegamos a una nueva instancia de VentaRepositoryImpl
        venta_repo = VentaRepositoryImpl(self.session)
        return await venta_repo.get_ventas_para_reporte(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            estado=estado,
            tipo_venta=tipo_venta,
            origen_venta=origen_venta,
            sucursal_id=sucursal_id,
            vendedor_id=vendedor_id,
            incluir_detalles=incluir_detalles
        )

