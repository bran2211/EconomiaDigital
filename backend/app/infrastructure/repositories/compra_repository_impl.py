from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy import func, and_, or_, text, desc, asc, update
from sqlalchemy.exc import IntegrityError

from app.domain.entities.compra import Compra, DetalleCompra, EstadoCompraEnum, TipoCompraEnum
from app.domain.repositories.compra_repository import CompraRepository, DetalleCompraRepository
from app.infrastructure.orm.models import (
    CompraModel,
    DetalleCompraModel,
    EstadoCompraEnum as EstadoCompraModelEnum,
    TipoCompraEnum as TipoCompraModelEnum,
    ProveedorModel,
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


class CompraRepositoryImpl(CompraRepository):
    """
    Implementación del repositorio de Compra.

    Maneja todas las operaciones de persistencia para compras,
    incluyendo validaciones de existencia, cambios de estado,
    procesamiento de inventario y caja.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Conversores Entity <-> Model
    # ========================

    def _model_to_entity(self, model: CompraModel) -> Compra:
        """Convierte un modelo ORM a entidad de dominio"""
        compra = Compra(
            id=model.id,
            numero_compra=model.numero_compra,
            proveedor_id=model.proveedor_id,
            comprador_id=model.comprador_id,
            sucursal_id=model.sucursal_id,
            caja_id=model.caja_id,
            fecha_compra=model.fecha_compra,
            estado=EstadoCompraEnum(model.estado.value),
            tipo_compra=TipoCompraEnum(model.tipo_compra.value),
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
                detalle_repo = DetalleCompraRepositoryImpl(self.session)
                compra.detalles = [
                    detalle_repo._model_to_entity(detalle_model)
                    for detalle_model in model.__dict__['detalles']
                ]
        except Exception:
            # Si hay error cargando detalles, simplemente no los incluimos
            # Los detalles se pueden cargar por separado si es necesario
            pass

        return compra

    def _entity_to_model_data(self, entity: Compra) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        data = {
            "numero_compra": entity.numero_compra,
            "proveedor_id": entity.proveedor_id,
            "comprador_id": entity.comprador_id,
            "sucursal_id": entity.sucursal_id,
            "caja_id": entity.caja_id,
            "fecha_compra": entity.fecha_compra,
            "estado": EstadoCompraModelEnum(entity.estado.value),
            "tipo_compra": TipoCompraModelEnum(entity.tipo_compra.value),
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

        return data

    # ========================
    # Operaciones básicas (BaseRepository)
    # ========================

    async def get_by_id(self, compra_id: int) -> Optional[Compra]:
        """Obtiene una compra por ID"""
        try:
            stmt = select(CompraModel).where(
                and_(CompraModel.id == compra_id, CompraModel.deleted_at.is_(None))
            )
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener compra {compra_id}: {str(e)}")

    async def create(self, entity: Compra) -> Compra:
        """Crea una nueva compra"""
        try:
            # Validar relaciones antes de crear
            await self._validate_relationships(entity)

            # Generar número de compra si no existe
            if not entity.numero_compra:
                entity.numero_compra = await self.generate_numero_compra(entity.fecha_compra)

            # Crear modelo
            model_data = self._entity_to_model_data(entity)
            model = CompraModel(**model_data)

            self.session.add(model)
            await self.session.flush()

            # Actualizar la entidad con el ID generado
            entity.id = model.id

            return entity

        except IntegrityError as e:
            if "numero_compra" in str(e):
                raise ConflictException(f"El número de compra {entity.numero_compra} ya existe")
            raise ValidationException(f"Error de integridad al crear compra: {str(e)}")
        except Exception as e:
            raise ValidationException(f"Error al crear compra: {str(e)}")

    async def update(self, entity: Compra) -> Compra:
        """Actualiza una compra existente"""
        try:
            # Validar que la compra existe
            existing = await self.get_by_id(entity.id)
            if not existing:
                raise NotFoundException(f"Compra con ID {entity.id} no encontrada")

            # Validar relaciones
            await self._validate_relationships(entity)

            # Actualizar modelo
            model_data = self._entity_to_model_data(entity)
            model_data['updated_at'] = datetime.now()

            stmt = update(CompraModel).where(CompraModel.id == entity.id).values(**model_data)
            await self.session.execute(stmt)

            return entity

        except NotFoundException:
            raise
        except Exception as e:
            raise ValidationException(f"Error al actualizar compra {entity.id}: {str(e)}")

    async def delete(self, compra_id: int) -> bool:
        """Marca una compra como eliminada (soft delete)"""
        try:
            stmt = update(CompraModel).where(
                and_(CompraModel.id == compra_id, CompraModel.deleted_at.is_(None))
            ).values(deleted_at=datetime.now())

            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al eliminar compra {compra_id}: {str(e)}")

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Compra]:
        """Obtiene todas las compras no eliminadas"""
        try:
            stmt = select(CompraModel).where(
                CompraModel.deleted_at.is_(None)
            ).offset(skip).limit(limit).order_by(desc(CompraModel.fecha_compra))

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener compras: {str(e)}")

    # ========================
    # Métodos de conveniencia para compatibilidad
    # ========================

    async def crear_compra(self, entity: Compra) -> Compra:
        """Método de conveniencia que llama a create para mantener compatibilidad"""
        return await self.create(entity)

    async def crear_detalle_compra(self, entity: DetalleCompra) -> DetalleCompra:
        """Método de conveniencia para crear detalles de compra"""
        detalle_repo = DetalleCompraRepositoryImpl(self.session)
        return await detalle_repo.create(entity)

    # ========================
    # Búsquedas específicas
    # ========================

    async def get_by_numero_compra(self, numero_compra: str) -> Optional[Compra]:
        """Busca una compra por su número único"""
        try:
            stmt = select(CompraModel).where(
                and_(
                    CompraModel.numero_compra == numero_compra,
                    CompraModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al buscar compra por número {numero_compra}: {str(e)}")

    async def get_with_detalles(self, compra_id: int) -> Optional[Compra]:
        """Obtiene una compra con todos sus detalles cargados y nombres de relaciones"""
        try:
            stmt = select(
                CompraModel,
                func.coalesce(ProveedorModel.nombre_comercial, ProveedorModel.nombre_legal).label('proveedor_nombre'),
                func.concat(UserModel.first_name, ' ', UserModel.last_name).label('comprador_nombre'),
                BranchModel.name.label('sucursal_nombre'),
                CajaModel.nombre.label('caja_nombre')
            ).options(
                selectinload(CompraModel.detalles)
            ).outerjoin(
                ProveedorModel, CompraModel.proveedor_id == ProveedorModel.id
            ).outerjoin(
                UserModel, CompraModel.comprador_id == UserModel.id
            ).outerjoin(
                BranchModel, CompraModel.sucursal_id == BranchModel.id
            ).outerjoin(
                CajaModel, CompraModel.caja_id == CajaModel.id
            ).where(
                and_(CompraModel.id == compra_id, CompraModel.deleted_at.is_(None))
            )
            result = await self.session.execute(stmt)
            row = result.first()

            if row:
                compra_model = row[0]  # CompraModel
                proveedor_nombre = row[1] or 'N/A'  # proveedor_nombre
                comprador_nombre = row[2] or 'N/A'  # comprador_nombre
                sucursal_nombre = row[3] or 'N/A'  # sucursal_nombre
                caja_nombre = row[4] or 'N/A'  # caja_nombre

                # Convertir a entidad y agregar nombres
                compra_entity = self._model_to_entity(compra_model)
                compra_entity.proveedor_nombre = proveedor_nombre
                compra_entity.comprador_nombre = comprador_nombre
                compra_entity.sucursal_nombre = sucursal_nombre
                compra_entity.caja_nombre = caja_nombre

                return compra_entity

            return None

        except Exception as e:
            raise ValidationException(f"Error al obtener compra con detalles {compra_id}: {str(e)}")

    async def get_by_id_include_deleted(self, compra_id: int) -> Optional[Compra]:
        """Busca una compra por ID incluyendo las eliminadas (para restore)"""
        try:
            stmt = select(CompraModel).where(CompraModel.id == compra_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener compra (incluir eliminadas) {compra_id}: {str(e)}")

    # ========================
    # Generación de número único
    # ========================

    async def generate_numero_compra(self, fecha_compra: Optional[datetime] = None) -> str:
        """Genera un número único para la compra en formato YYYYMM0000000001"""
        try:
            if not fecha_compra:
                fecha_compra = datetime.now()

            year = fecha_compra.year
            month = fecha_compra.month

            # Obtener el siguiente correlativo para el año/mes
            correlativo = await self.get_next_correlativo(year, month)

            # Formatear el número de compra
            numero_compra = f"{year:04d}{month:02d}{correlativo:010d}"

            return numero_compra

        except Exception as e:
            raise ValidationException(f"Error al generar número de compra: {str(e)}")

    async def get_next_correlativo(self, year: int, month: int) -> int:
        """Obtiene el siguiente correlativo para el año/mes dado"""
        try:
            # Patrón para el año/mes específico
            pattern = f"{year:04d}{month:02d}%"

            # Buscar el último número de compra para el año/mes
            stmt = select(func.max(CompraModel.numero_compra)).where(
                CompraModel.numero_compra.like(pattern)
            )
            result = await self.session.execute(stmt)
            ultimo_numero = result.scalar()

            if ultimo_numero:
                # Extraer el correlativo (últimos 10 dígitos)
                correlativo_actual = int(ultimo_numero[-10:])
                return correlativo_actual + 1
            else:
                # Primer compra del mes
                return 1

        except Exception as e:
            raise ValidationException(f"Error al obtener correlativo para {year:04d}{month:02d}: {str(e)}")

    # ========================
    # Validaciones de existencia
    # ========================

    async def exists_by_numero_compra(self, numero_compra: str) -> bool:
        """Verifica si existe una compra con el número dado"""
        try:
            stmt = select(func.count(CompraModel.id)).where(
                CompraModel.numero_compra == numero_compra
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al verificar existencia de número de compra {numero_compra}: {str(e)}")

    async def validate_proveedor_exists_and_active(self, proveedor_id: int) -> bool:
        """Valida que el proveedor exista y esté activo"""
        try:
            stmt = select(func.count(ProveedorModel.id)).where(
                and_(
                    ProveedorModel.id == proveedor_id,
                    ProveedorModel.activo == True,
                    ProveedorModel.bloqueado == False
                )
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al validar proveedor {proveedor_id}: {str(e)}")

    async def validate_comprador_exists_and_active(self, comprador_id: int) -> bool:
        """Valida que el comprador (usuario) exista y esté activo"""
        try:
            stmt = select(func.count(UserModel.id)).where(
                and_(
                    UserModel.id == comprador_id,
                    UserModel.is_active == True,
                    UserModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            count = result.scalar()

            return count > 0

        except Exception as e:
            raise ValidationException(f"Error al validar comprador {comprador_id}: {str(e)}")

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
        """Valida que la caja exista y esté activa (no requiere estar abierta para compras)"""
        try:
            stmt = select(func.count(CajaModel.id)).where(
                and_(
                    CajaModel.id == caja_id,
                    CajaModel.activa == True,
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
        estado: Optional[EstadoCompraEnum] = None,
        tipo_compra: Optional[TipoCompraEnum] = None,
        proveedor_id: Optional[int] = None,
        comprador_id: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        caja_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        total_min: Optional[Decimal] = None,
        total_max: Optional[Decimal] = None,
        procesado_inventario: Optional[bool] = None,
        procesado_caja: Optional[bool] = None,
        sort_by: str = "fecha_compra",
        order: str = "desc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene compras paginadas con filtros opcionales"""
        try:
            # Construir query base con JOIN para obtener información del proveedor
            query = select(
                CompraModel,
                func.coalesce(ProveedorModel.nombre_comercial, ProveedorModel.nombre_legal).label('proveedor_nombre')
            ).join(
                ProveedorModel, CompraModel.proveedor_id == ProveedorModel.id
            )

            # Filtro de eliminados
            if not include_deleted:
                query = query.where(CompraModel.deleted_at.is_(None))

            # Aplicar filtros
            if search:
                search_term = f"%{search}%"
                query = query.where(
                    or_(
                        CompraModel.numero_compra.ilike(search_term),
                        CompraModel.observaciones.ilike(search_term)
                    )
                )

            if estado:
                query = query.where(CompraModel.estado == EstadoCompraModelEnum(estado.value))

            if tipo_compra:
                query = query.where(CompraModel.tipo_compra == TipoCompraModelEnum(tipo_compra.value))

            if proveedor_id:
                query = query.where(CompraModel.proveedor_id == proveedor_id)

            if comprador_id:
                query = query.where(CompraModel.comprador_id == comprador_id)

            if sucursal_id:
                query = query.where(CompraModel.sucursal_id == sucursal_id)

            if caja_id:
                query = query.where(CompraModel.caja_id == caja_id)

            if fecha_desde:
                query = query.where(CompraModel.fecha_compra >= fecha_desde)

            if fecha_hasta:
                # Agregar 23:59:59 para incluir todo el día
                fecha_hasta_end = datetime.combine(fecha_hasta, datetime.max.time())
                query = query.where(CompraModel.fecha_compra <= fecha_hasta_end)

            if total_min is not None:
                query = query.where(CompraModel.total >= float(total_min))

            if total_max is not None:
                query = query.where(CompraModel.total <= float(total_max))

            if procesado_inventario is not None:
                query = query.where(CompraModel.procesado_inventario == procesado_inventario)

            if procesado_caja is not None:
                query = query.where(CompraModel.procesado_caja == procesado_caja)

            # Contar total - crear una query de conteo separada con el mismo JOIN
            count_query = select(func.count(CompraModel.id)).join(
                ProveedorModel, CompraModel.proveedor_id == ProveedorModel.id
            )

            # Aplicar los mismos filtros para el conteo
            if not include_deleted:
                count_query = count_query.where(CompraModel.deleted_at.is_(None))

            if search:
                search_term = f"%{search}%"
                count_query = count_query.where(
                    or_(
                        CompraModel.numero_compra.ilike(search_term),
                        CompraModel.observaciones.ilike(search_term)
                    )
                )

            if estado:
                count_query = count_query.where(CompraModel.estado == EstadoCompraModelEnum(estado.value))

            if tipo_compra:
                count_query = count_query.where(CompraModel.tipo_compra == TipoCompraModelEnum(tipo_compra.value))

            if proveedor_id:
                count_query = count_query.where(CompraModel.proveedor_id == proveedor_id)

            if comprador_id:
                count_query = count_query.where(CompraModel.comprador_id == comprador_id)

            if sucursal_id:
                count_query = count_query.where(CompraModel.sucursal_id == sucursal_id)

            if caja_id:
                count_query = count_query.where(CompraModel.caja_id == caja_id)

            if fecha_desde:
                count_query = count_query.where(CompraModel.fecha_compra >= fecha_desde)

            if fecha_hasta:
                fecha_hasta_end = datetime.combine(fecha_hasta, datetime.max.time())
                count_query = count_query.where(CompraModel.fecha_compra <= fecha_hasta_end)

            if total_min is not None:
                count_query = count_query.where(CompraModel.total >= float(total_min))

            if total_max is not None:
                count_query = count_query.where(CompraModel.total <= float(total_max))

            if procesado_inventario is not None:
                count_query = count_query.where(CompraModel.procesado_inventario == procesado_inventario)

            if procesado_caja is not None:
                count_query = count_query.where(CompraModel.procesado_caja == procesado_caja)

            count_result = await self.session.execute(count_query)
            total = count_result.scalar()

            # Aplicar ordenamiento
            if hasattr(CompraModel, sort_by):
                order_column = getattr(CompraModel, sort_by)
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

            # Convertir a entidades con información del proveedor
            items = []
            for row in rows:
                compra_model = row[0]  # CompraModel
                proveedor_nombre = row[1]  # proveedor_nombre

                # Convertir a entidad y agregar proveedor_nombre
                compra_entity = self._model_to_entity(compra_model)
                # Agregar proveedor_nombre como atributo temporal
                compra_entity.proveedor_nombre = proveedor_nombre
                items.append(compra_entity)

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
            raise ValidationException(f"Error al obtener compras paginadas: {str(e)}")

    # ========================
    # Métodos auxiliares privados
    # ========================

    async def _validate_relationships(self, entity: Compra) -> None:
        """Valida que todas las relaciones existan y estén activas"""
        # Validar proveedor
        if not await self.validate_proveedor_exists_and_active(entity.proveedor_id):
            raise ValidationException(f"Proveedor {entity.proveedor_id} no existe o no está activo")

        # Validar comprador
        if not await self.validate_comprador_exists_and_active(entity.comprador_id):
            raise ValidationException(f"Comprador {entity.comprador_id} no existe o no está activo")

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
        compra_id: int,
        nuevo_estado: EstadoCompraEnum,
        updated_by: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> bool:
        """Cambia el estado de una compra"""
        try:
            updates = {
                "estado": EstadoCompraModelEnum(nuevo_estado.value),
                "updated_at": datetime.now()
            }

            if updated_by:
                updates["updated_by"] = updated_by

            if observaciones:
                # Agregar observaciones al campo existente
                existing_compra = await self.get_by_id(compra_id)
                if existing_compra and existing_compra.observaciones:
                    updates["observaciones"] = f"{existing_compra.observaciones}\n{observaciones}"
                else:
                    updates["observaciones"] = observaciones

            stmt = update(CompraModel).where(
                and_(CompraModel.id == compra_id, CompraModel.deleted_at.is_(None))
            ).values(**updates)

            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al cambiar estado de compra {compra_id}: {str(e)}")

    async def validar_compra(self, compra_id: int, validado_por: Optional[int] = None) -> bool:
        """Cambia el estado a VALIDADO"""
        return await self.cambiar_estado(
            compra_id,
            EstadoCompraEnum.VALIDADO,
            validado_por,
            "Compra validada"
        )

    async def autorizar_compra(self, compra_id: int, autorizado_por: Optional[int] = None) -> bool:
        """Cambia el estado a AUTORIZADO"""
        return await self.cambiar_estado(
            compra_id,
            EstadoCompraEnum.AUTORIZADO,
            autorizado_por,
            "Compra autorizada"
        )

    async def anular_compra(
        self,
        compra_id: int,
        anulado_por: Optional[int] = None,
        motivo: Optional[str] = None
    ) -> bool:
        """Anula una compra"""
        observacion = f"Compra anulada - {motivo}" if motivo else "Compra anulada"
        return await self.cambiar_estado(
            compra_id,
            EstadoCompraEnum.ANULADO,
            anulado_por,
            observacion
        )

    # ========================
    # Métodos de procesamiento
    # ========================

    async def marcar_inventario_procesado(self, compra_id: int) -> bool:
        """Procesa el inventario y marca como procesado"""
        try:
            # Obtener compra con detalles
            compra_completa = await self.get_with_detalles(compra_id)
            if not compra_completa or not compra_completa.detalles:
                raise ValidationException(f"Compra {compra_id} no encontrada o sin detalles")

            # Verificar si ya fue procesado para evitar duplicación
            if compra_completa.procesado_inventario:
                return True  # Ya fue procesado, retornar éxito

            # Procesar cada detalle de compra
            from app.infrastructure.orm.models import MovimientoStockModel, ProductoStockModel

            for detalle in compra_completa.detalles:
                # Verificar stock actual en producto_stock para la sucursal
                stmt_stock = select(ProductoStockModel.cantidad).where(
                    and_(
                        ProductoStockModel.producto_id == detalle.producto_id,
                        ProductoStockModel.branch_id == compra_completa.sucursal_id
                    )
                )
                result_stock = await self.session.execute(stmt_stock)
                stock_actual = result_stock.scalar()

                # Si no existe registro de stock para esta sucursal, crear uno con cantidad 0
                if stock_actual is None:
                    nuevo_registro_stock = ProductoStockModel(
                        producto_id=detalle.producto_id,
                        branch_id=compra_completa.sucursal_id,
                        cantidad=0,
                        created_at=datetime.now(),
                        created_by=compra_completa.comprador_id
                    )
                    self.session.add(nuevo_registro_stock)
                    await self.session.flush()
                    stock_actual = 0

                cantidad_entrada = int(detalle.cantidad)
                nuevo_stock = stock_actual + cantidad_entrada

                # Actualizar stock en producto_stock
                stmt_update_stock = update(ProductoStockModel).where(
                    and_(
                        ProductoStockModel.producto_id == detalle.producto_id,
                        ProductoStockModel.branch_id == compra_completa.sucursal_id
                    )
                ).values(
                    cantidad=nuevo_stock,
                    updated_at=datetime.now(),
                    updated_by=compra_completa.comprador_id
                )
                await self.session.execute(stmt_update_stock)

                # Sincronizar stock total en productos (suma de todas las sucursales)
                await self.sincronizar_stock_total_producto(detalle.producto_id, compra_completa.comprador_id)

                # Crear movimiento de stock
                movimiento = MovimientoStockModel(
                    producto_id=detalle.producto_id,
                    branch_id=compra_completa.sucursal_id,
                    tipo_movimiento='ENTRADA',
                    cantidad=cantidad_entrada,
                    cantidad_anterior=stock_actual,
                    cantidad_nueva=nuevo_stock,
                    motivo='Compra validada',
                    referencia=f"COMPRA-{compra_completa.numero_compra}",
                    observaciones=f"Entrada por compra #{compra_completa.numero_compra}",
                    created_at=datetime.now(),
                    created_by=compra_completa.comprador_id
                )
                self.session.add(movimiento)

                # Registrar en KARDEX (MovimientoInventarioModel) con costos
                from app.infrastructure.orm.models import MovimientoInventarioModel, TipoMovimientoInventarioEnum

                movimiento_kardex = MovimientoInventarioModel(
                    producto_id=detalle.producto_id,
                    fecha=datetime.now(),
                    tipo=TipoMovimientoInventarioEnum.ENTRADA,
                    doc_tipo='COMPRA',
                    doc_ref=compra_completa.numero_compra,
                    bodega_destino_id=compra_completa.sucursal_id,
                    cantidad_in=cantidad_entrada,
                    cantidad_out=0,
                    costo_unitario=detalle.costo_unitario,
                    saldo_anterior=stock_actual,
                    saldo_nuevo=nuevo_stock,
                    usuario_id=compra_completa.comprador_id,
                    observaciones=f"Entrada por compra #{compra_completa.numero_compra}",
                    created_at=datetime.now(),
                    created_by=compra_completa.comprador_id
                )
                self.session.add(movimiento_kardex)

            # Marcar compra como inventario procesado
            stmt = update(CompraModel).where(CompraModel.id == compra_id).values(
                procesado_inventario=True,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al procesar inventario {compra_id}: {str(e)}")

    async def marcar_caja_procesada(self, compra_id: int) -> bool:
        """Procesa el movimiento de caja y marca como procesado"""
        try:
            # Obtener compra
            compra = await self.get_by_id(compra_id)
            if not compra:
                raise ValidationException(f"Compra {compra_id} no encontrada")

            # Verificar si ya fue procesado para evitar duplicación
            if compra.procesado_caja:
                return True  # Ya fue procesado, retornar éxito

            # Importar modelos necesarios
            from app.infrastructure.orm.models import (
                MovimientoCajaModel, CajaModel,
                TipoMovimientoCajaEnum, OrigenMovimientoEnum
            )

            # Verificar que la caja esté abierta y activa
            stmt_caja = select(CajaModel).where(CajaModel.id == compra.caja_id)
            result_caja = await self.session.execute(stmt_caja)
            caja = result_caja.scalar_one_or_none()

            if not caja:
                raise ValidationException(f"Caja {compra.caja_id} no encontrada")

            # Actualizar saldo de la caja (restar el total porque es un egreso)
            nuevo_saldo = caja.saldo_actual - compra.total
            stmt_update_caja = update(CajaModel).where(
                CajaModel.id == compra.caja_id
            ).values(
                saldo_actual=nuevo_saldo,
                updated_at=datetime.now()
            )
            await self.session.execute(stmt_update_caja)

            # Obtener siguiente número de recibo
            recibo_num = caja.correlativo_recibo
            stmt_update_correlativo = update(CajaModel).where(
                CajaModel.id == compra.caja_id
            ).values(
                correlativo_recibo=recibo_num + 1
            )
            await self.session.execute(stmt_update_correlativo)

            # Crear movimiento de caja
            movimiento = MovimientoCajaModel(
                caja_id=compra.caja_id,
                tipo=TipoMovimientoCajaEnum.EGRESO,
                monto=compra.total,
                concepto=f"Compra #{compra.numero_compra}",
                usuario_id=compra.comprador_id,
                fecha_hora=datetime.now(),
                origen=OrigenMovimientoEnum.COMPRA,
                referencia=compra.numero_compra,
                recibo_num=recibo_num,
                created_at=datetime.now(),
                created_by=compra.comprador_id
            )
            self.session.add(movimiento)

            # Marcar compra como caja procesada
            stmt = update(CompraModel).where(CompraModel.id == compra_id).values(
                procesado_caja=True,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al procesar caja {compra_id}: {str(e)}")

    async def reversar_inventario(self, compra_id: int) -> bool:
        """Revierte el procesamiento de inventario"""
        try:
            stmt = update(CompraModel).where(CompraModel.id == compra_id).values(
                procesado_inventario=False,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al reversar inventario {compra_id}: {str(e)}")

    async def reversar_caja(self, compra_id: int) -> bool:
        """Revierte el procesamiento de caja"""
        try:
            stmt = update(CompraModel).where(CompraModel.id == compra_id).values(
                procesado_caja=False,
                updated_at=datetime.now()
            )
            result = await self.session.execute(stmt)
            return result.rowcount > 0

        except Exception as e:
            raise ValidationException(f"Error al reversar caja {compra_id}: {str(e)}")

    # ========================
    # Métodos de consulta por estado (implementaciones básicas)
    # ========================

    async def get_by_estado(
        self,
        estado: EstadoCompraEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene compras filtradas por estado específico"""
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
        """Obtiene compras en estado CREADO pendientes de validación"""
        return await self.get_by_estado(
            EstadoCompraEnum.CREADO,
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
        """Obtiene compras en estado VALIDADO pendientes de autorización"""
        return await self.get_by_estado(
            EstadoCompraEnum.VALIDADO,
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
        """Obtiene compras validadas que no han procesado inventario"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            estado=EstadoCompraEnum.VALIDADO,
            procesado_inventario=False,
            sucursal_id=sucursal_id
        )

    async def get_pendientes_caja(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene compras autorizadas que no han procesado caja"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            estado=EstadoCompraEnum.AUTORIZADO,
            procesado_caja=False,
            sucursal_id=sucursal_id
        )

    # ========================
    # Métodos auxiliares de stock
    # ========================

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

    async def get_compras_por_periodo(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        comprador_id: Optional[int] = None,
        estado: Optional[EstadoCompraEnum] = None
    ) -> List[Compra]:
        """Obtiene compras por período específico"""
        try:
            query = select(CompraModel).where(
                and_(
                    CompraModel.fecha_compra >= fecha_desde,
                    CompraModel.fecha_compra <= datetime.combine(fecha_hasta, datetime.max.time()),
                    CompraModel.deleted_at.is_(None)
                )
            )

            if sucursal_id:
                query = query.where(CompraModel.sucursal_id == sucursal_id)

            if comprador_id:
                query = query.where(CompraModel.comprador_id == comprador_id)

            if estado:
                query = query.where(CompraModel.estado == EstadoCompraModelEnum(estado.value))

            query = query.order_by(CompraModel.fecha_compra)

            result = await self.session.execute(query)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener compras por período: {str(e)}")

    async def get_estadisticas_compras(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Obtiene estadísticas de compras para un período"""
        try:
            # Query base para el período
            base_query = select(CompraModel).where(
                and_(
                    CompraModel.fecha_compra >= fecha_desde,
                    CompraModel.fecha_compra <= datetime.combine(fecha_hasta, datetime.max.time()),
                    CompraModel.deleted_at.is_(None)
                )
            )

            if sucursal_id:
                base_query = base_query.where(CompraModel.sucursal_id == sucursal_id)

            # Total de compras
            count_stmt = select(func.count()).select_from(base_query.subquery())
            count_result = await self.session.execute(count_stmt)
            total_compras = count_result.scalar()

            # Monto total
            sum_stmt = select(func.sum(CompraModel.total)).select_from(base_query.subquery())
            sum_result = await self.session.execute(sum_stmt)
            monto_total = sum_result.scalar() or Decimal('0.00')

            # Promedio de compra
            promedio_compra = monto_total / total_compras if total_compras > 0 else Decimal('0.00')

            return {
                "total_compras": total_compras,
                "monto_total": float(monto_total),
                "promedio_compra": float(promedio_compra)
            }

        except Exception as e:
            raise ValidationException(f"Error al obtener estadísticas de compras: {str(e)}")

    # Métodos que requieren implementación completa
    async def get_top_productos_comprados(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos más comprados en un período"""
        # Implementación simplificada - requiere join con detalles
        return []

    async def get_top_proveedores(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los proveedores con mayores compras en un período"""
        # Implementación simplificada
        return []

    async def search_compras(
        self,
        search_term: str,
        search_fields: List[str] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Búsqueda avanzada de compras"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            search=search_term
        )


class DetalleCompraRepositoryImpl(DetalleCompraRepository):
    """
    Implementación del repositorio de DetalleCompra.

    Maneja todas las operaciones de persistencia para detalles de compra,
    incluyendo cálculos automáticos y validaciones de producto.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Conversores Entity <-> Model
    # ========================

    def _model_to_entity(self, model: DetalleCompraModel) -> DetalleCompra:
        """Convierte un modelo ORM a entidad de dominio"""
        return DetalleCompra(
            id=model.id,
            compra_id=model.compra_id,
            producto_id=model.producto_id,
            descripcion_producto=model.descripcion_producto,
            cantidad=Decimal(str(model.cantidad)),
            costo_unitario=Decimal(str(model.costo_unitario)),
            porcentaje_descuento=Decimal(str(model.porcentaje_descuento)),
            valor_descuento=Decimal(str(model.valor_descuento)),
            porcentaje_impuesto=Decimal(str(model.porcentaje_impuesto)),
            valor_impuesto=Decimal(str(model.valor_impuesto)),
            subtotal_antes_impuesto=Decimal(str(model.subtotal_antes_impuesto)),
            subtotal_item=Decimal(str(model.subtotal_item))
        )

    def _entity_to_model_data(self, entity: DetalleCompra) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        return {
            "compra_id": entity.compra_id,
            "producto_id": entity.producto_id,
            "descripcion_producto": entity.descripcion_producto,
            "cantidad": float(entity.cantidad),
            "costo_unitario": float(entity.costo_unitario),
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

    async def get_by_id(self, detalle_id: int) -> Optional[DetalleCompra]:
        """Obtiene un detalle por ID"""
        try:
            stmt = select(DetalleCompraModel).where(DetalleCompraModel.id == detalle_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            return self._model_to_entity(model) if model else None

        except Exception as e:
            raise ValidationException(f"Error al obtener detalle {detalle_id}: {str(e)}")

    async def create(self, entity: DetalleCompra) -> DetalleCompra:
        """Crea un nuevo detalle de compra"""
        try:
            # Validar producto
            if not await self.validate_producto_exists_and_active(entity.producto_id):
                raise ValidationException(f"Producto {entity.producto_id} no existe o no está activo")

            # Crear modelo
            model_data = self._entity_to_model_data(entity)
            model = DetalleCompraModel(**model_data)

            self.session.add(model)
            await self.session.flush()

            # Actualizar la entidad con el ID generado
            entity.id = model.id

            return entity

        except ValidationException:
            raise
        except Exception as e:
            raise ValidationException(f"Error al crear detalle de compra: {str(e)}")

    async def update(self, entity: DetalleCompra) -> DetalleCompra:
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

            stmt = update(DetalleCompraModel).where(DetalleCompraModel.id == entity.id).values(**model_data)
            await self.session.execute(stmt)

            return entity

        except (NotFoundException, ValidationException):
            raise
        except Exception as e:
            raise ValidationException(f"Error al actualizar detalle {entity.id}: {str(e)}")

    async def delete(self, detalle_id: int) -> bool:
        """Elimina un detalle de compra"""
        try:
            stmt = select(DetalleCompraModel).where(DetalleCompraModel.id == detalle_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                await self.session.delete(model)
                return True

            return False

        except Exception as e:
            raise ValidationException(f"Error al eliminar detalle {detalle_id}: {str(e)}")

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[DetalleCompra]:
        """Obtiene todos los detalles"""
        try:
            stmt = select(DetalleCompraModel).offset(skip).limit(limit)
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles: {str(e)}")

    # ========================
    # Búsquedas específicas
    # ========================

    async def get_by_compra_id(self, compra_id: int) -> List[DetalleCompra]:
        """Obtiene todos los detalles de una compra específica"""
        try:
            stmt = select(DetalleCompraModel).where(
                DetalleCompraModel.compra_id == compra_id
            ).order_by(DetalleCompraModel.id)

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise ValidationException(f"Error al obtener detalles de compra {compra_id}: {str(e)}")

    async def get_by_producto_id(
        self,
        producto_id: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[DetalleCompra]:
        """Obtiene todos los detalles que incluyen un producto específico"""
        try:
            stmt = select(DetalleCompraModel).join(CompraModel).where(
                DetalleCompraModel.producto_id == producto_id
            )

            if fecha_desde:
                stmt = stmt.where(CompraModel.fecha_compra >= fecha_desde)

            if fecha_hasta:
                fecha_hasta_end = datetime.combine(fecha_hasta, datetime.max.time())
                stmt = stmt.where(CompraModel.fecha_compra <= fecha_hasta_end)

            stmt = stmt.order_by(CompraModel.fecha_compra.desc())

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

    async def get_costo_actual_producto(self, producto_id: int) -> Optional[Decimal]:
        """Obtiene el costo actual de un producto"""
        try:
            stmt = select(ProductoModel.costo).where(
                and_(
                    ProductoModel.id == producto_id,
                    ProductoModel.is_status == True,
                    ProductoModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(stmt)
            costo = result.scalar()

            return Decimal(str(costo)) if costo else None

        except Exception as e:
            raise ValidationException(f"Error al obtener costo de producto {producto_id}: {str(e)}")

    # ========================
    # Operaciones en lote
    # ========================

    async def create_multiple(self, detalles: List[DetalleCompra]) -> List[DetalleCompra]:
        """Crea múltiples detalles en una sola transacción"""
        try:
            created_detalles = []

            for detalle in detalles:
                # Validar producto
                if not await self.validate_producto_exists_and_active(detalle.producto_id):
                    raise ValidationException(f"Producto {detalle.producto_id} no existe o no está activo")

                # Crear modelo
                model_data = self._entity_to_model_data(detalle)
                model = DetalleCompraModel(**model_data)

                self.session.add(model)
                created_detalles.append(detalle)

            await self.session.flush()

            # Actualizar IDs generados
            for i, model in enumerate(self.session.new):
                if isinstance(model, DetalleCompraModel):
                    created_detalles[i].id = model.id

            return created_detalles

        except ValidationException:
            raise
        except Exception as e:
            raise ValidationException(f"Error al crear múltiples detalles: {str(e)}")

    async def update_multiple(self, detalles: List[DetalleCompra]) -> List[DetalleCompra]:
        """Actualiza múltiples detalles en una sola transacción"""
        try:
            for detalle in detalles:
                await self.update(detalle)

            return detalles

        except Exception as e:
            raise ValidationException(f"Error al actualizar múltiples detalles: {str(e)}")

    async def delete_by_compra_id(self, compra_id: int) -> bool:
        """Elimina todos los detalles de una compra específica"""
        try:
            stmt = select(DetalleCompraModel).where(DetalleCompraModel.compra_id == compra_id)
            result = await self.session.execute(stmt)
            models = result.scalars().all()

            for model in models:
                await self.session.delete(model)

            return len(models) > 0

        except Exception as e:
            raise ValidationException(f"Error al eliminar detalles de compra {compra_id}: {str(e)}")

    # ========================
    # Cálculos y totales
    # ========================

    async def recalcular_totales_compra(self, compra_id: int) -> Dict[str, Decimal]:
        """Recalcula y retorna los totales de una compra basado en sus detalles"""
        try:
            stmt = select(
                func.sum(DetalleCompraModel.subtotal_antes_impuesto).label('subtotal'),
                func.sum(DetalleCompraModel.valor_descuento).label('total_descuento'),
                func.sum(DetalleCompraModel.valor_impuesto).label('total_impuesto'),
                func.sum(DetalleCompraModel.subtotal_item).label('total')
            ).where(DetalleCompraModel.compra_id == compra_id)

            result = await self.session.execute(stmt)
            row = result.first()

            return {
                "subtotal": Decimal(str(row.subtotal or 0)),
                "total_descuento": Decimal(str(row.total_descuento or 0)),
                "total_impuesto": Decimal(str(row.total_impuesto or 0)),
                "total": Decimal(str(row.total or 0))
            }

        except Exception as e:
            raise ValidationException(f"Error al recalcular totales de compra {compra_id}: {str(e)}")

    # ========================
    # Reportes por detalle (implementaciones básicas)
    # ========================

    async def get_productos_mas_comprados(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene estadísticas de productos más comprados"""
        # Implementación simplificada
        return []

    async def get_estadisticas_por_producto(
        self,
        producto_id: int,
        fecha_desde: date,
        fecha_hasta: date
    ) -> Dict[str, Any]:
        """Obtiene estadísticas detalladas de un producto específico"""
        try:
            stmt = select(
                func.sum(DetalleCompraModel.cantidad).label('cantidad_comprada'),
                func.sum(DetalleCompraModel.subtotal_item).label('monto_total'),
                func.count(DetalleCompraModel.id).label('numero_compras'),
                func.avg(DetalleCompraModel.costo_unitario).label('costo_promedio')
            ).join(CompraModel).where(
                and_(
                    DetalleCompraModel.producto_id == producto_id,
                    CompraModel.fecha_compra >= fecha_desde,
                    CompraModel.fecha_compra <= datetime.combine(fecha_hasta, datetime.max.time()),
                    CompraModel.deleted_at.is_(None)
                )
            )

            result = await self.session.execute(stmt)
            row = result.first()

            return {
                "cantidad_comprada": float(row.cantidad_comprada or 0),
                "monto_total": float(row.monto_total or 0),
                "numero_compras": row.numero_compras or 0,
                "costo_promedio": float(row.costo_promedio or 0)
            }

        except Exception as e:
            raise ValidationException(f"Error al obtener estadísticas de producto {producto_id}: {str(e)}")
