from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy import func, and_, or_, text, desc, asc, update
from sqlalchemy.exc import IntegrityError

from app.domain.entities.devolucion import (
    Devolucion,
    DetalleDevolucion,
    EstadoDevolucionEnum,
    MotivoDevolucionEnum,
    MetodoReembolsoEnum,
    EstadoProductoDevueltoEnum
)
from app.domain.repositories.devolucion_repository import (
    DevolucionRepository,
    DetalleDevolucionRepository
)
from app.infrastructure.orm.models import (
    DevolucionModel,
    DetalleDevolucionModel,
    EstadoDevolucionEnum as EstadoDevolucionModelEnum,
    MotivoDevolucionEnum as MotivoDevolucionModelEnum,
    MetodoReembolsoEnum as MetodoReembolsoModelEnum,
    EstadoProductoDevueltoEnum as EstadoProductoDevueltoModelEnum,
    VentaModel,
    ClienteModel,
    UserModel,
    BranchModel,
    ProductoModel
)
from app.core.exceptions import (
    NotFoundException,
    ValidationException,
    ConflictException
)


class DevolucionRepositoryImpl(DevolucionRepository):
    """
    Implementación del repositorio de Devolucion.

    Maneja todas las operaciones de persistencia para devoluciones,
    incluyendo validaciones, cambios de estado,
    procesamiento de inventario y reembolsos.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Conversores Entity <-> Model
    # ========================

    def _model_to_entity(self, model: DevolucionModel) -> Devolucion:
        """Convierte un modelo ORM a entidad de dominio"""
        devolucion = Devolucion(
            id=model.id,
            numero_devolucion=model.numero_devolucion,
            venta_id=model.venta_id,
            cliente_id=model.cliente_id,
            usuario_registra_id=model.usuario_registra_id,
            sucursal_id=model.sucursal_id,
            fecha_devolucion=model.fecha_devolucion,
            estado=EstadoDevolucionEnum(model.estado.value),
            motivo_devolucion=MotivoDevolucionEnum(model.motivo_devolucion.value),
            metodo_reembolso=MetodoReembolsoEnum(model.metodo_reembolso.value),
            subtotal=Decimal(str(model.subtotal)),
            total_descuento=Decimal(str(model.total_descuento)),
            total_impuesto=Decimal(str(model.total_impuesto)),
            total=Decimal(str(model.total)),
            descripcion_motivo=model.descripcion_motivo,
            observaciones=model.observaciones,
            evidencias_urls=model.evidencias_urls or [],
            procesado_inventario=model.procesado_inventario,
            procesado_reembolso=model.procesado_reembolso,
            created_at=model.created_at,
            updated_at=model.updated_at,
            created_by=model.created_by,
            updated_by=model.updated_by,
            deleted_at=model.deleted_at,
            deleted_by=model.deleted_by
        )

        # Convertir detalles si están cargados
        try:
            if hasattr(model, '__dict__') and 'detalles' in model.__dict__ and model.__dict__['detalles']:
                detalle_repo = DetalleDevolucionRepositoryImpl(self.session)
                devolucion.detalles = [
                    detalle_repo._model_to_entity(detalle_model)
                    for detalle_model in model.__dict__['detalles']
                ]
        except Exception:
            pass

        return devolucion

    def _entity_to_model_data(self, entity: Devolucion) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        data = {
            "numero_devolucion": entity.numero_devolucion,
            "venta_id": entity.venta_id,
            "cliente_id": entity.cliente_id,
            "usuario_registra_id": entity.usuario_registra_id,
            "sucursal_id": entity.sucursal_id,
            "fecha_devolucion": entity.fecha_devolucion,
            "estado": EstadoDevolucionModelEnum(entity.estado.value),
            "motivo_devolucion": MotivoDevolucionModelEnum(entity.motivo_devolucion.value),
            "metodo_reembolso": MetodoReembolsoModelEnum(entity.metodo_reembolso.value),
            "subtotal": float(entity.subtotal),
            "total_descuento": float(entity.total_descuento),
            "total_impuesto": float(entity.total_impuesto),
            "total": float(entity.total),
            "descripcion_motivo": entity.descripcion_motivo,
            "observaciones": entity.observaciones,
            "evidencias_urls": entity.evidencias_urls,
            "procesado_inventario": entity.procesado_inventario,
            "procesado_reembolso": entity.procesado_reembolso,
            "created_by": entity.created_by,
            "updated_by": entity.updated_by,
            "deleted_by": entity.deleted_by
        }

        return data

    # ========================
    # Operaciones básicas (BaseRepository)
    # ========================

    async def get_by_id(self, devolucion_id: int) -> Optional[Devolucion]:
        """Obtiene una devolución por ID"""
        try:
            stmt = select(DevolucionModel).where(
                and_(DevolucionModel.id == devolucion_id, DevolucionModel.deleted_at.is_(None))
            )
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener devolución {devolucion_id}: {str(e)}")

    async def create(self, entity: Devolucion) -> Devolucion:
        """Crea una nueva devolución"""
        try:
            # Validar relaciones antes de crear
            await self._validate_relationships(entity)

            # Generar número de devolución si no existe
            if not entity.numero_devolucion:
                entity.numero_devolucion = await self.generate_numero_devolucion(entity.fecha_devolucion)

            # Crear modelo
            model_data = self._entity_to_model_data(entity)
            model = DevolucionModel(**model_data)

            self.session.add(model)
            await self.session.flush()

            # Actualizar la entidad con el ID generado
            entity.id = model.id

            return entity

        except IntegrityError as e:
            if "numero_devolucion" in str(e):
                raise ConflictException(f"El número de devolución {entity.numero_devolucion} ya existe")
            raise ValidationException(f"Error de integridad al crear devolución: {str(e)}")
        except Exception as e:
            raise ValidationException(f"Error al crear devolución: {str(e)}")

    async def update(self, entity: Devolucion) -> Devolucion:
        """Actualiza una devolución existente"""
        try:
            # Validar que la devolución existe
            existing = await self.get_by_id(entity.id)
            if not existing:
                raise NotFoundException(f"Devolución con ID {entity.id} no encontrada")

            # Validar relaciones
            await self._validate_relationships(entity)

            # Actualizar modelo
            model_data = self._entity_to_model_data(entity)
            model_data['updated_at'] = datetime.now()

            stmt = update(DevolucionModel).where(DevolucionModel.id == entity.id).values(**model_data)
            await self.session.execute(stmt)
            await self.session.commit()  # CRÍTICO: Commit para persistir

            return entity

        except Exception as e:
            await self.session.rollback()
            raise ValidationException(f"Error al actualizar devolución: {str(e)}")

    async def delete(self, devolucion_id: int, deleted_by: Optional[int] = None) -> bool:
        """Elimina (soft delete) una devolución"""
        try:
            devolucion = await self.get_by_id(devolucion_id)
            if not devolucion:
                raise NotFoundException(f"Devolución con ID {devolucion_id} no encontrada")

            # Soft delete
            stmt = update(DevolucionModel).where(
                DevolucionModel.id == devolucion_id
            ).values(
                deleted_at=datetime.now(),
                deleted_by=deleted_by
            )

            await self.session.execute(stmt)
            return True

        except Exception as e:
            raise ValidationException(f"Error al eliminar devolución: {str(e)}")

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Devolucion]:
        """Obtiene todas las devoluciones"""
        try:
            stmt = select(DevolucionModel).where(
                DevolucionModel.deleted_at.is_(None)
            ).offset(skip).limit(limit)

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener devoluciones: {str(e)}")

    # ========================
    # Búsquedas específicas
    # ========================

    async def get_by_numero_devolucion(self, numero_devolucion: str) -> Optional[Devolucion]:
        """Busca una devolución por su número único"""
        try:
            stmt = select(DevolucionModel).where(
                and_(
                    DevolucionModel.numero_devolucion == numero_devolucion,
                    DevolucionModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al buscar devolución: {str(e)}")

    async def get_with_detalles(self, devolucion_id: int) -> Optional[Devolucion]:
        """Obtiene una devolución con todos sus detalles cargados"""
        try:
            stmt = select(DevolucionModel).options(
                selectinload(DevolucionModel.detalles),
                selectinload(DevolucionModel.venta),
                selectinload(DevolucionModel.cliente)
            ).where(
                and_(DevolucionModel.id == devolucion_id, DevolucionModel.deleted_at.is_(None))
            )
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener devolución con detalles: {str(e)}")

    async def get_model_with_relations(self, devolucion_id: int) -> Optional[DevolucionModel]:
        """Obtiene el modelo ORM de una devolución con todas sus relaciones cargadas"""
        try:
            stmt = select(DevolucionModel).options(
                selectinload(DevolucionModel.detalles),
                selectinload(DevolucionModel.venta),
                selectinload(DevolucionModel.cliente)
            ).where(
                and_(DevolucionModel.id == devolucion_id, DevolucionModel.deleted_at.is_(None))
            )
            result = await self.session.execute(stmt)
            return result.scalar_one_or_none()

        except Exception as e:
            raise ValidationException(f"Error al obtener modelo de devolución: {str(e)}")

    async def get_by_id_include_deleted(self, devolucion_id: int) -> Optional[Devolucion]:
        """Busca una devolución por ID incluyendo las eliminadas"""
        try:
            stmt = select(DevolucionModel).where(DevolucionModel.id == devolucion_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al buscar devolución: {str(e)}")

    async def get_by_venta_id(self, venta_id: int) -> List[Devolucion]:
        """Obtiene todas las devoluciones asociadas a una venta"""
        try:
            stmt = select(DevolucionModel).where(
                and_(
                    DevolucionModel.venta_id == venta_id,
                    DevolucionModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener devoluciones de venta: {str(e)}")

    # ========================
    # Generación de número único
    # ========================

    async def generate_numero_devolucion(self, fecha_devolucion: Optional[datetime] = None) -> str:
        """Genera un número único para la devolución en formato DEV-YYYYMM0000000001"""
        if fecha_devolucion is None:
            fecha_devolucion = datetime.now()

        year = fecha_devolucion.year
        month = fecha_devolucion.month

        correlativo = await self.get_next_correlativo(year, month)
        numero = f"DEV-{year}{month:02d}{correlativo:010d}"

        return numero

    async def get_next_correlativo(self, year: int, month: int) -> int:
        """Obtiene el siguiente correlativo para el año/mes dado"""
        try:
            prefix = f"DEV-{year}{month:02d}"

            stmt = select(func.count(DevolucionModel.id)).where(
                DevolucionModel.numero_devolucion.like(f"{prefix}%")
            )

            result = await self.session.execute(stmt)
            count = result.scalar()

            return (count or 0) + 1

        except Exception as e:
            raise ValidationException(f"Error al generar correlativo: {str(e)}")

    # ========================
    # Validaciones de existencia
    # ========================

    async def exists_by_numero_devolucion(self, numero_devolucion: str) -> bool:
        """Verifica si existe una devolución con el número dado"""
        try:
            stmt = select(func.count(DevolucionModel.id)).where(
                DevolucionModel.numero_devolucion == numero_devolucion
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al verificar existencia: {str(e)}")

    async def validate_venta_exists_and_can_return(self, venta_id: int) -> bool:
        """Valida que la venta exista y permita devoluciones"""
        try:
            stmt = select(VentaModel).where(
                and_(
                    VentaModel.id == venta_id,
                    VentaModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            venta = result.scalar_one_or_none()

            return venta is not None

        except Exception as e:
            raise ValidationException(f"Error al validar venta: {str(e)}")

    async def validate_cliente_exists_and_active(self, cliente_id: int) -> bool:
        """Valida que el cliente exista y esté activo"""
        try:
            stmt = select(ClienteModel).where(
                and_(
                    ClienteModel.id == cliente_id,
                    ClienteModel.is_status == True,
                    ClienteModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            cliente = result.scalar_one_or_none()

            return cliente is not None

        except Exception as e:
            raise ValidationException(f"Error al validar cliente: {str(e)}")

    async def validate_usuario_exists_and_active(self, usuario_id: int) -> bool:
        """Valida que el usuario exista y esté activo"""
        try:
            stmt = select(UserModel).where(
                and_(
                    UserModel.id == usuario_id,
                    UserModel.is_active == True,
                    UserModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            usuario = result.scalar_one_or_none()

            return usuario is not None

        except Exception as e:
            raise ValidationException(f"Error al validar usuario: {str(e)}")

    async def validate_sucursal_exists_and_active(self, sucursal_id: int) -> bool:
        """Valida que la sucursal exista y esté activa"""
        try:
            stmt = select(BranchModel).where(
                and_(
                    BranchModel.id == sucursal_id,
                    BranchModel.is_active == True
                )
            )
            result = await self.session.execute(stmt)
            sucursal = result.scalar_one_or_none()

            return sucursal is not None

        except Exception as e:
            raise ValidationException(f"Error al validar sucursal: {str(e)}")

    async def _validate_relationships(self, entity: Devolucion) -> None:
        """Valida todas las relaciones de la devolución"""
        if not await self.validate_venta_exists_and_can_return(entity.venta_id):
            raise ValidationException(f"Venta {entity.venta_id} no existe o no permite devoluciones")

        if not await self.validate_cliente_exists_and_active(entity.cliente_id):
            raise ValidationException(f"Cliente {entity.cliente_id} no existe o no está activo")

        if not await self.validate_usuario_exists_and_active(entity.usuario_registra_id):
            raise ValidationException(f"Usuario {entity.usuario_registra_id} no existe o no está activo")

        if not await self.validate_sucursal_exists_and_active(entity.sucursal_id):
            raise ValidationException(f"Sucursal {entity.sucursal_id} no existe o no está activa")

    # ========================
    # Consultas paginadas con filtros
    # ========================

    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        estado: Optional[EstadoDevolucionEnum] = None,
        motivo: Optional[MotivoDevolucionEnum] = None,
        metodo_reembolso: Optional[MetodoReembolsoEnum] = None,
        cliente_id: Optional[int] = None,
        usuario_registra_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        venta_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        total_min: Optional[Decimal] = None,
        total_max: Optional[Decimal] = None,
        procesado_inventario: Optional[bool] = None,
        procesado_reembolso: Optional[bool] = None,
        sort_by: str = "fecha_devolucion",
        order: str = "desc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene devoluciones paginadas con filtros opcionales"""
        try:
            # Query base con joins para obtener nombres de entidades relacionadas
            query = select(
                DevolucionModel,
                VentaModel.numero_venta.label('venta_numero'),
                ClienteModel.nombre_completo.label('cliente_nombre'),
                UserModel.username.label('usuario_registra_nombre'),
                BranchModel.name.label('sucursal_nombre')
            ).outerjoin(
                VentaModel, DevolucionModel.venta_id == VentaModel.id
            ).outerjoin(
                ClienteModel, DevolucionModel.cliente_id == ClienteModel.id
            ).outerjoin(
                UserModel, DevolucionModel.usuario_registra_id == UserModel.id
            ).outerjoin(
                BranchModel, DevolucionModel.sucursal_id == BranchModel.id
            )

            # Filtros
            conditions = []

            if not include_deleted:
                conditions.append(DevolucionModel.deleted_at.is_(None))

            if search:
                conditions.append(
                    or_(
                        DevolucionModel.numero_devolucion.like(f"%{search}%"),
                        DevolucionModel.observaciones.like(f"%{search}%")
                    )
                )

            if estado:
                conditions.append(DevolucionModel.estado == EstadoDevolucionModelEnum(estado.value))

            if motivo:
                conditions.append(DevolucionModel.motivo_devolucion == MotivoDevolucionModelEnum(motivo.value))

            if metodo_reembolso:
                conditions.append(DevolucionModel.metodo_reembolso == MetodoReembolsoModelEnum(metodo_reembolso.value))

            if cliente_id:
                conditions.append(DevolucionModel.cliente_id == cliente_id)

            if usuario_registra_id:
                conditions.append(DevolucionModel.usuario_registra_id == usuario_registra_id)

            if sucursal_id:
                conditions.append(DevolucionModel.sucursal_id == sucursal_id)

            if venta_id:
                conditions.append(DevolucionModel.venta_id == venta_id)

            if fecha_desde:
                conditions.append(DevolucionModel.fecha_devolucion >= fecha_desde)

            if fecha_hasta:
                conditions.append(DevolucionModel.fecha_devolucion <= fecha_hasta)

            if total_min:
                conditions.append(DevolucionModel.total >= float(total_min))

            if total_max:
                conditions.append(DevolucionModel.total <= float(total_max))

            if procesado_inventario is not None:
                conditions.append(DevolucionModel.procesado_inventario == procesado_inventario)

            if procesado_reembolso is not None:
                conditions.append(DevolucionModel.procesado_reembolso == procesado_reembolso)

            if conditions:
                query = query.where(and_(*conditions))

            # Contar total (query separada sin los joins para contar)
            count_query = select(func.count(DevolucionModel.id))
            if not include_deleted:
                count_query = count_query.where(DevolucionModel.deleted_at.is_(None))
            if conditions:
                count_query = count_query.where(and_(*conditions))
            total_result = await self.session.execute(count_query)
            total = total_result.scalar()

            # Ordenamiento
            if hasattr(DevolucionModel, sort_by):
                order_column = getattr(DevolucionModel, sort_by)
                if order == "desc":
                    query = query.order_by(desc(order_column))
                else:
                    query = query.order_by(asc(order_column))

            # Paginación
            offset = (page - 1) * limit
            query = query.offset(offset).limit(limit)

            # Ejecutar query
            result = await self.session.execute(query)
            rows = result.all()

            # Convertir a entidades y agregar los nombres relacionados
            items = []
            for row in rows:
                devolucion_model = row[0]  # DevolucionModel es el primer elemento
                devolucion_entity = self._model_to_entity(devolucion_model)

                # Agregar campos relacionados como atributos adicionales
                devolucion_entity.venta_numero = row[1] if len(row) > 1 else None
                devolucion_entity.cliente_nombre = row[2] if len(row) > 2 else None
                devolucion_entity.usuario_registra_nombre = row[3] if len(row) > 3 else None
                devolucion_entity.sucursal_nombre = row[4] if len(row) > 4 else None

                items.append(devolucion_entity)

            # Calcular metadatos de paginación
            pages = (total + limit - 1) // limit if total > 0 else 0

            return {
                "items": items,
                "total": total,
                "page": page,
                "limit": limit,
                "pages": pages,
                "has_next": page < pages,
                "has_prev": page > 1
            }

        except Exception as e:
            raise ValidationException(f"Error al obtener devoluciones paginadas: {str(e)}")

    # ========================
    # Consultas por estado
    # ========================

    async def get_by_estado(
        self,
        estado: EstadoDevolucionEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene devoluciones filtradas por estado específico"""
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
        """Obtiene devoluciones en estado CREADO pendientes de validación"""
        return await self.get_by_estado(
            EstadoDevolucionEnum.CREADO,
            page=page,
            limit=limit,
            sucursal_id=sucursal_id
        )

    async def get_pendientes_autorizacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones en estado VALIDADO pendientes de autorización"""
        return await self.get_by_estado(
            EstadoDevolucionEnum.VALIDADO,
            page=page,
            limit=limit,
            sucursal_id=sucursal_id
        )

    async def get_pendientes_aprobacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones en estado AUTORIZADO pendientes de aprobación"""
        return await self.get_by_estado(
            EstadoDevolucionEnum.AUTORIZADO,
            page=page,
            limit=limit,
            sucursal_id=sucursal_id
        )

    async def get_pendientes_inventario(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones aprobadas que no han procesado inventario"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            estado=EstadoDevolucionEnum.APROBADO,
            procesado_inventario=False,
            sucursal_id=sucursal_id
        )

    async def get_pendientes_reembolso(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene devoluciones aprobadas que no han procesado reembolso"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            estado=EstadoDevolucionEnum.APROBADO,
            procesado_reembolso=False,
            sucursal_id=sucursal_id
        )

    # ========================
    # Operaciones de cambio de estado
    # ========================

    async def cambiar_estado(
        self,
        devolucion_id: int,
        nuevo_estado: EstadoDevolucionEnum,
        updated_by: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> bool:
        """Cambia el estado de una devolución validando las transiciones permitidas"""
        try:
            devolucion = await self.get_by_id(devolucion_id)
            if not devolucion:
                raise NotFoundException(f"Devolución {devolucion_id} no encontrada")

            # Cambiar estado en la entidad (validaciones de negocio)
            if nuevo_estado == EstadoDevolucionEnum.VALIDADO:
                devolucion.validar(updated_by)
            elif nuevo_estado == EstadoDevolucionEnum.AUTORIZADO:
                devolucion.autorizar(updated_by)
            elif nuevo_estado == EstadoDevolucionEnum.APROBADO:
                devolucion.aprobar(updated_by)
            elif nuevo_estado == EstadoDevolucionEnum.RECHAZADO:
                devolucion.rechazar(updated_by, observaciones)
            elif nuevo_estado == EstadoDevolucionEnum.COMPLETADO:
                devolucion.completar(updated_by)
            else:
                raise ValidationException(f"Cambio de estado a {nuevo_estado.value} no permitido")

            # Persistir cambios
            await self.update(devolucion)
            return True

        except Exception as e:
            raise ValidationException(f"Error al cambiar estado: {str(e)}")

    async def validar_devolucion(self, devolucion_id: int, validado_por: Optional[int] = None) -> bool:
        """Cambia el estado a VALIDADO"""
        return await self.cambiar_estado(devolucion_id, EstadoDevolucionEnum.VALIDADO, validado_por)

    async def autorizar_devolucion(self, devolucion_id: int, autorizado_por: Optional[int] = None) -> bool:
        """Cambia el estado a AUTORIZADO"""
        return await self.cambiar_estado(devolucion_id, EstadoDevolucionEnum.AUTORIZADO, autorizado_por)

    async def aprobar_devolucion(self, devolucion_id: int, aprobado_por: Optional[int] = None) -> bool:
        """Cambia el estado a APROBADO y procesa inventario y reembolso"""
        return await self.cambiar_estado(devolucion_id, EstadoDevolucionEnum.APROBADO, aprobado_por)

    async def rechazar_devolucion(
        self,
        devolucion_id: int,
        rechazado_por: Optional[int] = None,
        motivo: Optional[str] = None
    ) -> bool:
        """Rechaza una devolución"""
        return await self.cambiar_estado(devolucion_id, EstadoDevolucionEnum.RECHAZADO, rechazado_por, motivo)

    async def completar_devolucion(self, devolucion_id: int, completado_por: Optional[int] = None) -> bool:
        """Marca la devolución como COMPLETADO"""
        return await self.cambiar_estado(devolucion_id, EstadoDevolucionEnum.COMPLETADO, completado_por)

    # ========================
    # Procesamiento de inventario y reembolso
    # ========================

    async def marcar_inventario_procesado(self, devolucion_id: int) -> bool:
        """Marca el inventario como procesado"""
        try:
            stmt = update(DevolucionModel).where(
                DevolucionModel.id == devolucion_id
            ).values(procesado_inventario=True)

            await self.session.execute(stmt)
            await self.session.commit()  # CRÍTICO: Commit para persistir
            return True

        except Exception as e:
            await self.session.rollback()
            raise ValidationException(f"Error al marcar inventario procesado: {str(e)}")

    async def marcar_reembolso_procesado(self, devolucion_id: int) -> bool:
        """Marca el reembolso como procesado"""
        try:
            stmt = update(DevolucionModel).where(
                DevolucionModel.id == devolucion_id
            ).values(procesado_reembolso=True)

            await self.session.execute(stmt)
            await self.session.commit()  # CRÍTICO: Commit para persistir
            return True

        except Exception as e:
            await self.session.rollback()
            raise ValidationException(f"Error al marcar reembolso procesado: {str(e)}")

    async def reversar_inventario(self, devolucion_id: int) -> bool:
        """Revierte el procesamiento de inventario"""
        try:
            stmt = update(DevolucionModel).where(
                DevolucionModel.id == devolucion_id
            ).values(procesado_inventario=False)

            await self.session.execute(stmt)
            return True

        except Exception as e:
            raise ValidationException(f"Error al reversar inventario: {str(e)}")

    async def reversar_reembolso(self, devolucion_id: int) -> bool:
        """Revierte el procesamiento de reembolso"""
        try:
            stmt = update(DevolucionModel).where(
                DevolucionModel.id == devolucion_id
            ).values(procesado_reembolso=False)

            await self.session.execute(stmt)
            return True

        except Exception as e:
            raise ValidationException(f"Error al reversar reembolso: {str(e)}")

    # ========================
    # Evidencias (MinIO)
    # ========================

    async def agregar_evidencia(self, devolucion_id: int, url: str) -> bool:
        """Agrega una URL de evidencia a la devolución"""
        try:
            devolucion = await self.get_by_id(devolucion_id)
            if not devolucion:
                raise NotFoundException(f"Devolución {devolucion_id} no encontrada")

            devolucion.agregar_evidencia(url)
            await self.update(devolucion)
            return True

        except Exception as e:
            raise ValidationException(f"Error al agregar evidencia: {str(e)}")

    async def remover_evidencia(self, devolucion_id: int, url: str) -> bool:
        """Remueve una URL de evidencia de la devolución"""
        try:
            devolucion = await self.get_by_id(devolucion_id)
            if not devolucion:
                raise NotFoundException(f"Devolución {devolucion_id} no encontrada")

            devolucion.remover_evidencia(url)
            await self.update(devolucion)
            return True

        except Exception as e:
            raise ValidationException(f"Error al remover evidencia: {str(e)}")

    async def get_evidencias(self, devolucion_id: int) -> List[str]:
        """Obtiene todas las evidencias de una devolución"""
        try:
            devolucion = await self.get_by_id(devolucion_id)
            if not devolucion:
                raise NotFoundException(f"Devolución {devolucion_id} no encontrada")

            return devolucion.evidencias_urls

        except Exception as e:
            raise ValidationException(f"Error al obtener evidencias: {str(e)}")

    # ========================
    # Validaciones de negocio
    # ========================

    async def validate_productos_pertenecen_venta(
        self,
        venta_id: int,
        productos_ids: List[int]
    ) -> bool:
        """Valida que los productos pertenezcan a la venta original"""
        # TODO: Implementar validación
        return True

    async def validate_cantidad_devuelta(
        self,
        venta_detalle_id: int,
        cantidad_devolver: Decimal
    ) -> bool:
        """Valida que la cantidad a devolver no exceda lo comprado considerando devoluciones previas"""
        # TODO: Implementar validación
        return True

    # ========================
    # Reportes y estadísticas
    # ========================

    async def get_devoluciones_por_periodo(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        estado: Optional[EstadoDevolucionEnum] = None
    ) -> List[Devolucion]:
        """Obtiene devoluciones por período específico"""
        result = await self.get_paginated(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            sucursal_id=sucursal_id,
            estado=estado,
            limit=10000  # Obtener todas
        )
        return result["items"]

    async def get_estadisticas_devoluciones(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene estadísticas de devoluciones para un período"""
        # TODO: Implementar estadísticas detalladas
        devoluciones = await self.get_devoluciones_por_periodo(fecha_desde, fecha_hasta, sucursal_id)

        return {
            "total_devoluciones": len(devoluciones),
            "monto_total": sum(d.total for d in devoluciones),
            "promedio_devolucion": sum(d.total for d in devoluciones) / len(devoluciones) if devoluciones else 0
        }

    async def get_productos_mas_devueltos(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos más devueltos en un período"""
        # TODO: Implementar query de productos más devueltos
        return []

    async def get_motivos_devoluciones_estadisticas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene estadísticas agrupadas por motivo de devolución"""
        # TODO: Implementar estadísticas por motivo
        return {}

    # ========================
    # Búsqueda avanzada
    # ========================

    async def search_devoluciones(
        self,
        search_term: str,
        search_fields: List[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Búsqueda avanzada de devoluciones"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            search=search_term
        )


class DetalleDevolucionRepositoryImpl(DetalleDevolucionRepository):
    """
    Implementación del repositorio de DetalleDevolucion.

    Maneja todas las operaciones de persistencia para detalles de devolución.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    def _model_to_entity(self, model: DetalleDevolucionModel) -> DetalleDevolucion:
        """Convierte un modelo ORM a entidad de dominio"""
        return DetalleDevolucion(
            id=model.id,
            devolucion_id=model.devolucion_id,
            venta_detalle_id=model.venta_detalle_id,
            producto_id=model.producto_id,
            descripcion_producto=model.descripcion_producto,
            cantidad=Decimal(str(model.cantidad)),
            precio_unitario=Decimal(str(model.precio_unitario)),
            porcentaje_descuento=Decimal(str(model.porcentaje_descuento)),
            porcentaje_impuesto=Decimal(str(model.porcentaje_impuesto)),
            monto_reembolso_ajustado=Decimal(str(model.monto_reembolso_ajustado)) if model.monto_reembolso_ajustado is not None else None,
            valor_descuento=Decimal(str(model.valor_descuento)),
            subtotal_antes_impuesto=Decimal(str(model.subtotal_antes_impuesto)),
            valor_impuesto=Decimal(str(model.valor_impuesto)),
            subtotal_item=Decimal(str(model.subtotal_item)),
            estado_producto=EstadoProductoDevueltoEnum(model.estado_producto.value)
        )

    def _entity_to_model_data(self, entity: DetalleDevolucion) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        return {
            "devolucion_id": entity.devolucion_id,
            "venta_detalle_id": entity.venta_detalle_id,
            "producto_id": entity.producto_id,
            "descripcion_producto": entity.descripcion_producto,
            "cantidad": float(entity.cantidad),
            "precio_unitario": float(entity.precio_unitario),
            "porcentaje_descuento": float(entity.porcentaje_descuento),
            "porcentaje_impuesto": float(entity.porcentaje_impuesto),
            "monto_reembolso_ajustado": float(entity.monto_reembolso_ajustado) if entity.monto_reembolso_ajustado is not None else None,
            "valor_descuento": float(entity.valor_descuento),
            "subtotal_antes_impuesto": float(entity.subtotal_antes_impuesto),
            "valor_impuesto": float(entity.valor_impuesto),
            "subtotal_item": float(entity.subtotal_item),
            "estado_producto": EstadoProductoDevueltoModelEnum(entity.estado_producto.value)
        }

    async def get_by_id(self, detalle_id: int) -> Optional[DetalleDevolucion]:
        """Obtiene un detalle por ID"""
        try:
            stmt = select(DetalleDevolucionModel).where(DetalleDevolucionModel.id == detalle_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener detalle: {str(e)}")

    async def create(self, entity: DetalleDevolucion) -> DetalleDevolucion:
        """Crea un nuevo detalle"""
        try:
            model_data = self._entity_to_model_data(entity)
            model = DetalleDevolucionModel(**model_data)

            self.session.add(model)
            await self.session.flush()

            entity.id = model.id
            return entity

        except Exception as e:
            raise ValidationException(f"Error al crear detalle: {str(e)}")

    async def update(self, entity: DetalleDevolucion) -> DetalleDevolucion:
        """Actualiza un detalle existente"""
        try:
            model_data = self._entity_to_model_data(entity)
            stmt = update(DetalleDevolucionModel).where(
                DetalleDevolucionModel.id == entity.id
            ).values(**model_data)

            await self.session.execute(stmt)
            return entity

        except Exception as e:
            raise ValidationException(f"Error al actualizar detalle: {str(e)}")

    async def delete(self, detalle_id: int) -> bool:
        """Elimina un detalle"""
        try:
            stmt = select(DetalleDevolucionModel).where(DetalleDevolucionModel.id == detalle_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                await self.session.delete(model)
                return True
            return False

        except Exception as e:
            raise ValidationException(f"Error al eliminar detalle: {str(e)}")

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[DetalleDevolucion]:
        """Obtiene todos los detalles"""
        try:
            stmt = select(DetalleDevolucionModel).offset(skip).limit(limit)
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles: {str(e)}")

    async def get_by_devolucion_id(self, devolucion_id: int) -> List[DetalleDevolucion]:
        """Obtiene todos los detalles de una devolución específica"""
        try:
            stmt = select(DetalleDevolucionModel).where(
                DetalleDevolucionModel.devolucion_id == devolucion_id
            )
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles de devolución: {str(e)}")

    async def get_by_producto_id(
        self,
        producto_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[DetalleDevolucion]:
        """Obtiene todos los detalles que incluyen un producto específico"""
        # TODO: Implementar con filtros de fecha
        try:
            stmt = select(DetalleDevolucionModel).where(
                DetalleDevolucionModel.producto_id == producto_id
            )
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles por producto: {str(e)}")

    async def get_by_venta_detalle_id(self, venta_detalle_id: int) -> List[DetalleDevolucion]:
        """Obtiene todas las devoluciones asociadas a un detalle de venta"""
        try:
            stmt = select(DetalleDevolucionModel).where(
                DetalleDevolucionModel.venta_detalle_id == venta_detalle_id
            )
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles por venta_detalle: {str(e)}")

    async def validate_producto_exists_and_active(self, producto_id: int) -> bool:
        """Valida que el producto exista y esté activo"""
        try:
            stmt = select(ProductoModel).where(
                and_(
                    ProductoModel.id == producto_id,
                    ProductoModel.is_status == True,
                    ProductoModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            producto = result.scalar_one_or_none()

            return producto is not None

        except Exception as e:
            raise ValidationException(f"Error al validar producto: {str(e)}")

    async def create_multiple(self, detalles: List[DetalleDevolucion]) -> List[DetalleDevolucion]:
        """Crea múltiples detalles en una sola transacción"""
        try:
            created_detalles = []
            for detalle in detalles:
                created = await self.create(detalle)
                created_detalles.append(created)

            return created_detalles

        except Exception as e:
            raise ValidationException(f"Error al crear múltiples detalles: {str(e)}")

    async def update_multiple(self, detalles: List[DetalleDevolucion]) -> List[DetalleDevolucion]:
        """Actualiza múltiples detalles en una sola transacción"""
        try:
            updated_detalles = []
            for detalle in detalles:
                updated = await self.update(detalle)
                updated_detalles.append(updated)

            return updated_detalles

        except Exception as e:
            raise ValidationException(f"Error al actualizar múltiples detalles: {str(e)}")

    async def delete_by_devolucion_id(self, devolucion_id: int) -> bool:
        """Elimina todos los detalles de una devolución específica"""
        try:
            detalles = await self.get_by_devolucion_id(devolucion_id)
            for detalle in detalles:
                await self.delete(detalle.id)

            return True

        except Exception as e:
            raise ValidationException(f"Error al eliminar detalles de devolución: {str(e)}")

    async def recalcular_totales_devolucion(self, devolucion_id: int) -> Dict[str, Decimal]:
        """Recalcula y retorna los totales de una devolución basado en sus detalles"""
        try:
            detalles = await self.get_by_devolucion_id(devolucion_id)

            subtotal = sum(d.subtotal_antes_impuesto for d in detalles)
            total_descuento = sum(d.valor_descuento for d in detalles)
            total_impuesto = sum(d.valor_impuesto for d in detalles)
            total = sum(d.subtotal_item for d in detalles)

            return {
                "subtotal": subtotal,
                "total_descuento": total_descuento,
                "total_impuesto": total_impuesto,
                "total": total
            }

        except Exception as e:
            raise ValidationException(f"Error al recalcular totales: {str(e)}")

    async def get_productos_mas_devueltos_estadisticas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene estadísticas de productos más devueltos"""
        # TODO: Implementar query compleja
        return []

    async def get_estadisticas_por_producto(
        self,
        producto_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """Obtiene estadísticas detalladas de devoluciones de un producto específico"""
        # TODO: Implementar estadísticas
        return {}
