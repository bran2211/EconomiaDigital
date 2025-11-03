from typing import Optional, List, Dict, Any, Tuple
from decimal import Decimal
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy import func, and_, or_, text, desc, asc
from sqlalchemy.exc import IntegrityError

from app.domain.entities.proveedor import (
    Proveedor,
    ProveedorContacto,
    ProveedorDireccion,
    ProveedorBanco,
    TipoPersonaEnum,
    CategoriaProveedorEnum,
    TerminoPagoEnum,
    MetodoPagoPreferidoEnum
)
from app.domain.repositories.proveedor_repository import (
    ProveedorRepository,
    EstadoCuentaDTO
)
from app.infrastructure.orm.models import (
    ProveedorModel,
    ProveedorContactoModel,
    ProveedorDireccionModel,
    ProveedorBancoModel,
    BranchModel,
    UserModel,
    proveedor_sucursales,
    TipoPersonaEnum as TipoPersonaModelEnum,
    CategoriaProveedorEnum as CategoriaProveedorModelEnum,
    TerminoPagoEnum as TerminoPagoModelEnum,
    MetodoPagoPreferidoEnum as MetodoPagoPreferidoModelEnum
)
from app.core.exceptions import (
    NotFoundException,
    ValidationException,
    ConflictException
)


class ProveedorRepositoryImpl(ProveedorRepository):
    """
    Implementación del repositorio de Proveedor.
    
    Maneja todas las operaciones de persistencia para proveedores,
    incluyendo validaciones de unicidad, soft delete, activación,
    bloqueo, gestión de crédito y búsquedas con filtros complejos.
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Conversores Entity <-> Model
    # ========================
    
    def _model_to_entity(self, model: ProveedorModel) -> Proveedor:
        """Convierte un modelo ORM a entidad de dominio"""
        # Convertir contactos
        contactos = []
        for contacto_model in model.contactos:
            contactos.append(ProveedorContacto(
                id=contacto_model.id,
                nombre=contacto_model.nombre,
                cargo=contacto_model.cargo,
                email=contacto_model.email,
                telefono=contacto_model.telefono,
                whatsapp=contacto_model.whatsapp,
                notas=contacto_model.notas,
                principal=contacto_model.principal,
                proveedor_id=contacto_model.proveedor_id
            ))
        
        # Convertir direcciones
        direcciones = []
        for direccion_model in model.direcciones:
            direcciones.append(ProveedorDireccion(
                id=direccion_model.id,
                etiqueta=direccion_model.etiqueta,
                pais=direccion_model.pais,
                departamento=direccion_model.departamento,
                municipio=direccion_model.municipio,
                linea1=direccion_model.linea1,
                linea2=direccion_model.linea2,
                codigo_postal=direccion_model.codigo_postal,
                es_facturacion=direccion_model.es_facturacion,
                es_envio=direccion_model.es_envio,
                proveedor_id=direccion_model.proveedor_id
            ))
        
        # Convertir bancos
        bancos = []
        for banco_model in model.bancos:
            bancos.append(ProveedorBanco(
                id=banco_model.id,
                banco=banco_model.banco,
                tipo_cuenta=banco_model.tipo_cuenta,
                numero_cuenta=banco_model.numero_cuenta,
                titular=banco_model.titular,
                moneda=banco_model.moneda,
                swift_aba=banco_model.swift_aba,
                proveedor_id=banco_model.proveedor_id
            ))
        
        return Proveedor(
            id=model.id,
            codigo=model.codigo,
            nombre_legal=model.nombre_legal,
            nombre_comercial=model.nombre_comercial,
            nit=model.nit,
            tipo_persona=TipoPersonaEnum(model.tipo_persona.value),
            email=model.email,
            telefono=model.telefono,
            website=model.website,
            categoria=CategoriaProveedorEnum(model.categoria.value),
            pais=model.pais,
            departamento=model.departamento,
            municipio=model.municipio,
            direccion=model.direccion,
            observaciones=model.observaciones,
            activo=model.activo,
            bloqueado=model.bloqueado,
            credito_habilitado=model.credito_habilitado,
            dias_credito=model.dias_credito,
            limite_credito=Decimal(str(model.limite_credito)) if model.limite_credito else None,
            saldo_actual=Decimal(str(model.saldo_actual)),
            termino_pago=TerminoPagoEnum(model.termino_pago.value),
            metodo_pago_preferido=MetodoPagoPreferidoEnum(model.metodo_pago_preferido.value) if model.metodo_pago_preferido else None,
            rating=model.rating,
            on_time_pct=float(model.on_time_pct),
            defect_rate_pct=float(model.defect_rate_pct),
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
            created_by=model.created_by,
            updated_by=model.updated_by,
            deleted_by=model.deleted_by,
            contactos=contactos,
            direcciones=direcciones,
            bancos=bancos
        )

    def _entity_to_model_data(self, entity: Proveedor) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        return {
            "codigo": entity.codigo,
            "nombre_legal": entity.nombre_legal,
            "nombre_comercial": entity.nombre_comercial,
            "nit": entity.nit,
            "tipo_persona": TipoPersonaModelEnum(entity.tipo_persona.value),
            "email": entity.email,
            "telefono": entity.telefono,
            "website": entity.website,
            "categoria": CategoriaProveedorModelEnum(entity.categoria.value),
            "pais": entity.pais,
            "departamento": entity.departamento,
            "municipio": entity.municipio,
            "direccion": entity.direccion,
            "observaciones": entity.observaciones,
            "activo": entity.activo,
            "bloqueado": entity.bloqueado,
            "credito_habilitado": entity.credito_habilitado,
            "dias_credito": entity.dias_credito,
            "limite_credito": float(entity.limite_credito) if entity.limite_credito else None,
            "saldo_actual": float(entity.saldo_actual),
            "termino_pago": TerminoPagoModelEnum(entity.termino_pago.value),
            "metodo_pago_preferido": MetodoPagoPreferidoModelEnum(entity.metodo_pago_preferido.value) if entity.metodo_pago_preferido else None,
            "rating": entity.rating,
            "on_time_pct": entity.on_time_pct,
            "defect_rate_pct": entity.defect_rate_pct,
            "created_by": entity.created_by,
            "updated_by": entity.updated_by,
            "deleted_by": entity.deleted_by
        }

    # ========================
    # Operaciones básicas
    # ========================

    async def get_by_id(self, id: int) -> Optional[Proveedor]:
        """Obtiene un proveedor por ID (excluye eliminados)"""
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(
                and_(
                    ProveedorModel.id == id,
                    ProveedorModel.deleted_at.is_(None)
                )
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_id_include_deleted(self, proveedor_id: int) -> Optional[Proveedor]:
        """Busca un proveedor por ID incluyendo los eliminados (para restore)"""
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(ProveedorModel.id == proveedor_id)
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def create(self, entity: Proveedor) -> Proveedor:
        """Crea un nuevo proveedor"""
        try:
            # Generar código automáticamente si no se proporcionó
            if not entity.codigo:
                entity.codigo = await self.generate_codigo()
            
            model_data = self._entity_to_model_data(entity)
            model = ProveedorModel(**model_data)
            
            self.session.add(model)
            await self.session.flush()
            
            # Agregar contactos, direcciones y bancos si existen
            for contacto in entity.contactos:
                contacto.proveedor_id = model.id
                contacto_model = ProveedorContactoModel(
                    proveedor_id=model.id,
                    nombre=contacto.nombre,
                    cargo=contacto.cargo,
                    email=contacto.email,
                    telefono=contacto.telefono,
                    whatsapp=contacto.whatsapp,
                    notas=contacto.notas,
                    principal=contacto.principal
                )
                self.session.add(contacto_model)
            
            for direccion in entity.direcciones:
                direccion.proveedor_id = model.id
                direccion_model = ProveedorDireccionModel(
                    proveedor_id=model.id,
                    etiqueta=direccion.etiqueta,
                    pais=direccion.pais,
                    departamento=direccion.departamento,
                    municipio=direccion.municipio,
                    linea1=direccion.linea1,
                    linea2=direccion.linea2,
                    codigo_postal=direccion.codigo_postal,
                    es_facturacion=direccion.es_facturacion,
                    es_envio=direccion.es_envio
                )
                self.session.add(direccion_model)
            
            for banco in entity.bancos:
                banco.proveedor_id = model.id
                banco_model = ProveedorBancoModel(
                    proveedor_id=model.id,
                    banco=banco.banco,
                    tipo_cuenta=banco.tipo_cuenta,
                    numero_cuenta=banco.numero_cuenta,
                    titular=banco.titular,
                    moneda=banco.moneda,
                    swift_aba=banco.swift_aba
                )
                self.session.add(banco_model)
            
            await self.session.commit()
            
            # Recargar el modelo con las relaciones
            await self.session.refresh(model)
            return await self.get_by_id(model.id)
            
        except IntegrityError as e:
            await self.session.rollback()
            if "nit" in str(e).lower():
                raise ConflictException(f"Ya existe un proveedor con el NIT: {entity.nit}")
            elif "email" in str(e).lower():
                raise ConflictException(f"Ya existe un proveedor con el email: {entity.email}")
            elif "codigo" in str(e).lower():
                raise ConflictException(f"Ya existe un proveedor con el código: {entity.codigo}")
            else:
                raise ValidationException(f"Error de integridad: {str(e)}")

    async def update(self, id: int, entity: Proveedor) -> Optional[Proveedor]:
        """Actualiza un proveedor existente"""
        try:
            query = select(ProveedorModel).where(
                and_(
                    ProveedorModel.id == id,
                    ProveedorModel.deleted_at.is_(None)
                )
            )
            result = await self.session.execute(query)
            model = result.scalar_one_or_none()
            
            if not model:
                raise NotFoundException(f"Proveedor con ID {id} no encontrado")
            
            # Actualizar campos
            model_data = self._entity_to_model_data(entity)
            for key, value in model_data.items():
                if hasattr(model, key):
                    setattr(model, key, value)
            
            model.updated_at = datetime.utcnow()
            
            await self.session.commit()
            return await self.get_by_id(id)
            
        except IntegrityError as e:
            await self.session.rollback()
            if "nit" in str(e).lower():
                raise ConflictException(f"Ya existe otro proveedor con el NIT: {entity.nit}")
            elif "email" in str(e).lower():
                raise ConflictException(f"Ya existe otro proveedor con el email: {entity.email}")
            else:
                raise ValidationException(f"Error de integridad: {str(e)}")

    async def delete(self, id: int) -> bool:
        """Elimina un proveedor (implementado como soft delete)"""
        return await self.soft_delete(id)

    async def get_all(self) -> List[Proveedor]:
        """Obtiene todos los proveedores activos"""
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(ProveedorModel.deleted_at.is_(None))
            .order_by(ProveedorModel.nombre_legal)
        )
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    # ========================
    # Búsquedas por campos únicos
    # ========================

    async def get_by_codigo(self, codigo: str) -> Optional[Proveedor]:
        """Busca un proveedor por su código único"""
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(
                and_(
                    ProveedorModel.codigo == codigo,
                    ProveedorModel.deleted_at.is_(None)
                )
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> Optional[Proveedor]:
        """Busca un proveedor por NIT. exclude_id para validaciones de actualización"""
        conditions = [
            ProveedorModel.nit == nit,
            ProveedorModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ProveedorModel.id != exclude_id)
        
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(and_(*conditions))
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_email(self, email: str, exclude_id: Optional[int] = None) -> Optional[Proveedor]:
        """Busca un proveedor por email. exclude_id para validaciones de actualización"""
        conditions = [
            ProveedorModel.email == email,
            ProveedorModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ProveedorModel.id != exclude_id)
        
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(and_(*conditions))
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    # ========================
    # Validaciones de unicidad
    # ========================

    async def exists_by_codigo(self, codigo: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un proveedor con el código dado"""
        conditions = [
            ProveedorModel.codigo == codigo,
            ProveedorModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ProveedorModel.id != exclude_id)
        
        query = select(func.count(ProveedorModel.id)).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar() > 0

    async def exists_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un proveedor con el NIT dado"""
        conditions = [
            ProveedorModel.nit == nit,
            ProveedorModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ProveedorModel.id != exclude_id)
        
        query = select(func.count(ProveedorModel.id)).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar() > 0

    async def exists_by_email(self, email: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un proveedor con el email dado"""
        conditions = [
            ProveedorModel.email == email,
            ProveedorModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ProveedorModel.id != exclude_id)
        
        query = select(func.count(ProveedorModel.id)).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar() > 0

    # ========================
    # Generación automática de códigos
    # ========================

    async def generate_codigo(self) -> str:
        """
        Genera automáticamente un código único para el proveedor.
        Formato: PROV-YYYYMM-#### (ej: PROV-202409-0001)
        """
        from datetime import datetime
        
        # Obtener año y mes actuales
        now = datetime.utcnow()
        prefix = f"PROV-{now.year:04d}{now.month:02d}"
        
        # Buscar el último número de secuencia para este prefijo
        query = select(ProveedorModel.codigo).where(
            ProveedorModel.codigo.like(f"{prefix}-%")
        ).order_by(desc(ProveedorModel.codigo))
        
        result = await self.session.execute(query)
        last_codigo = result.scalar_one_or_none()
        
        if last_codigo:
            # Extraer el número de secuencia del último código
            try:
                last_number = int(last_codigo.split('-')[-1])
                next_number = last_number + 1
            except (ValueError, IndexError):
                next_number = 1
        else:
            next_number = 1
        
        # Generar el nuevo código
        new_codigo = f"{prefix}-{next_number:04d}"
        
        # Verificar que el código no exista (por seguridad)
        if await self.exists_by_codigo(new_codigo):
            # Si existe, buscar el siguiente disponible
            for i in range(next_number + 1, next_number + 1000):
                candidate = f"{prefix}-{i:04d}"
                if not await self.exists_by_codigo(candidate):
                    return candidate
            raise ValidationException("No se pudo generar un código único")
        
        return new_codigo

    # ========================
    # Búsqueda avanzada y filtros
    # ========================

    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        activo: Optional[bool] = None,
        bloqueado: Optional[bool] = None,
        categoria: Optional[CategoriaProveedorEnum] = None,
        termino_pago: Optional[TerminoPagoEnum] = None,
        credito_habilitado: Optional[bool] = None,
        tipo_persona: Optional[TipoPersonaEnum] = None,
        dias_credito_min: Optional[int] = None,
        dias_credito_max: Optional[int] = None,
        limite_credito_min: Optional[Decimal] = None,
        limite_credito_max: Optional[Decimal] = None,
        rating_min: Optional[int] = None,
        rating_max: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        pais: Optional[str] = None,
        departamento: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "asc"
    ) -> Tuple[List[Proveedor], int, bool, bool]:
        """Búsqueda paginada de proveedores con filtros múltiples"""
        
        # Construir condiciones base
        conditions = [ProveedorModel.deleted_at.is_(None)]
        
        # Búsqueda por texto
        if search:
            search_pattern = f"%{search.lower()}%"
            search_conditions = or_(
                func.lower(ProveedorModel.codigo).like(search_pattern),
                func.lower(ProveedorModel.nombre_legal).like(search_pattern),
                func.lower(ProveedorModel.nombre_comercial).like(search_pattern),
                func.lower(ProveedorModel.nit).like(search_pattern),
                func.lower(ProveedorModel.email).like(search_pattern),
                func.lower(ProveedorModel.telefono).like(search_pattern)
            )
            conditions.append(search_conditions)
        
        # Filtros específicos
        if activo is not None:
            conditions.append(ProveedorModel.activo == activo)
        
        if bloqueado is not None:
            conditions.append(ProveedorModel.bloqueado == bloqueado)
        
        if categoria:
            conditions.append(ProveedorModel.categoria == categoria.value)
        
        if termino_pago:
            conditions.append(ProveedorModel.termino_pago == termino_pago.value)
        
        if credito_habilitado is not None:
            conditions.append(ProveedorModel.credito_habilitado == credito_habilitado)
        
        if tipo_persona:
            conditions.append(ProveedorModel.tipo_persona == tipo_persona.value)
        
        if dias_credito_min is not None:
            conditions.append(ProveedorModel.dias_credito >= dias_credito_min)
        
        if dias_credito_max is not None:
            conditions.append(ProveedorModel.dias_credito <= dias_credito_max)
        
        if limite_credito_min is not None:
            conditions.append(ProveedorModel.limite_credito >= float(limite_credito_min))
        
        if limite_credito_max is not None:
            conditions.append(ProveedorModel.limite_credito <= float(limite_credito_max))
        
        if rating_min is not None:
            conditions.append(ProveedorModel.rating >= rating_min)
        
        if rating_max is not None:
            conditions.append(ProveedorModel.rating <= rating_max)
        
        if pais:
            conditions.append(func.lower(ProveedorModel.pais).like(f"%{pais.lower()}%"))
        
        if departamento:
            conditions.append(func.lower(ProveedorModel.departamento).like(f"%{departamento.lower()}%"))
        
        # Ordenamiento
        order_by = ProveedorModel.nombre_legal  # Por defecto
        if sort_by:
            if sort_by == "codigo":
                order_by = ProveedorModel.codigo
            elif sort_by == "nombre_legal":
                order_by = ProveedorModel.nombre_legal
            elif sort_by == "rating":
                order_by = ProveedorModel.rating
            elif sort_by == "saldo_actual":
                order_by = ProveedorModel.saldo_actual
            elif sort_by == "created_at":
                order_by = ProveedorModel.created_at
        
        if sort_order == "desc":
            order_by = desc(order_by)
        else:
            order_by = asc(order_by)
        
        # Query principal
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(and_(*conditions))
            .order_by(order_by)
        )
        
        # Contar total
        count_query = select(func.count(ProveedorModel.id)).where(and_(*conditions))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar()
        
        # Paginación
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        proveedores = [self._model_to_entity(model) for model in models]
        
        # Calcular has_next y has_prev
        has_next = (offset + limit) < total
        has_prev = page > 1
        
        return proveedores, total, has_next, has_prev

    async def search_proveedores(
        self,
        query: str,
        limit: int = 10,
        include_contactos: bool = True
    ) -> List[Proveedor]:
        """Búsqueda rápida de proveedores por texto"""
        search_pattern = f"%{query.lower()}%"
        
        conditions = [
            ProveedorModel.deleted_at.is_(None),
            or_(
                func.lower(ProveedorModel.codigo).like(search_pattern),
                func.lower(ProveedorModel.nombre_legal).like(search_pattern),
                func.lower(ProveedorModel.nombre_comercial).like(search_pattern),
                func.lower(ProveedorModel.nit).like(search_pattern),
                func.lower(ProveedorModel.email).like(search_pattern),
                func.lower(ProveedorModel.telefono).like(search_pattern)
            )
        ]
        
        query_obj = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(and_(*conditions))
            .order_by(ProveedorModel.nombre_legal)
            .limit(limit)
        )
        
        result = await self.session.execute(query_obj)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    # ========================
    # Soft delete y restore
    # ========================

    async def soft_delete(self, proveedor_id: int, deleted_by: Optional[int] = None) -> bool:
        """Marca el proveedor como eliminado (soft delete)"""
        # Verificar si puede ser eliminado
        can_delete, reason = await self.can_be_deleted(proveedor_id)
        if not can_delete:
            raise ValidationException(f"No se puede eliminar el proveedor: {reason}")
        
        query = select(ProveedorModel).where(
            and_(
                ProveedorModel.id == proveedor_id,
                ProveedorModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            raise NotFoundException(f"Proveedor con ID {proveedor_id} no encontrado")
        
        model.deleted_at = datetime.utcnow()
        model.deleted_by = deleted_by
        
        await self.session.commit()
        return True

    async def restore(self, proveedor_id: int, updated_by: Optional[int] = None) -> bool:
        """Restaura un proveedor eliminado"""
        query = select(ProveedorModel).where(
            and_(
                ProveedorModel.id == proveedor_id,
                ProveedorModel.deleted_at.is_not(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            raise NotFoundException(f"Proveedor eliminado con ID {proveedor_id} no encontrado")
        
        model.deleted_at = None
        model.deleted_by = None
        model.updated_at = datetime.utcnow()
        model.updated_by = updated_by
        
        await self.session.commit()
        return True

    async def get_deleted_proveedores(
        self,
        page: int = 1,
        limit: int = 20
    ) -> Tuple[List[Proveedor], int]:
        """Lista proveedores eliminados para posible restauración"""
        offset = (page - 1) * limit
        
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .where(ProveedorModel.deleted_at.is_not(None))
            .order_by(desc(ProveedorModel.deleted_at))
            .offset(offset)
            .limit(limit)
        )
        
        count_query = select(func.count(ProveedorModel.id)).where(
            ProveedorModel.deleted_at.is_not(None)
        )
        
        result = await self.session.execute(query)
        count_result = await self.session.execute(count_query)
        
        models = result.scalars().all()
        total = count_result.scalar()
        
        proveedores = [self._model_to_entity(model) for model in models]
        
        return proveedores, total

    # ========================
    # Activación/Desactivación y Bloqueo/Desbloqueo
    # ========================

    async def set_activo(
        self,
        proveedor_id: int,
        activo: bool,
        updated_by: Optional[int] = None
    ) -> bool:
        """Activa o desactiva un proveedor"""
        query = select(ProveedorModel).where(
            and_(
                ProveedorModel.id == proveedor_id,
                ProveedorModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            raise NotFoundException(f"Proveedor con ID {proveedor_id} no encontrado")
        
        model.activo = activo
        model.updated_at = datetime.utcnow()
        model.updated_by = updated_by
        
        await self.session.commit()
        return True

    async def set_bloqueado(
        self,
        proveedor_id: int,
        bloqueado: bool,
        updated_by: Optional[int] = None
    ) -> bool:
        """Bloquea o desbloquea un proveedor para nuevas operaciones"""
        query = select(ProveedorModel).where(
            and_(
                ProveedorModel.id == proveedor_id,
                ProveedorModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            raise NotFoundException(f"Proveedor con ID {proveedor_id} no encontrado")
        
        model.bloqueado = bloqueado
        model.updated_at = datetime.utcnow()
        model.updated_by = updated_by
        
        await self.session.commit()
        return True

    # ========================
    # Validaciones de negocio
    # ========================

    async def has_open_invoices(self, proveedor_id: int) -> bool:
        """Verifica si el proveedor tiene facturas abiertas"""
        # TODO: Implementar cuando se tenga el módulo de CxP
        # Por ahora retornamos False
        return False

    async def get_saldo_actual(self, proveedor_id: int) -> Decimal:
        """Obtiene el saldo actual del proveedor"""
        query = select(ProveedorModel.saldo_actual).where(
            ProveedorModel.id == proveedor_id
        )
        result = await self.session.execute(query)
        saldo = result.scalar_one_or_none()
        return Decimal(str(saldo)) if saldo else Decimal('0.00')

    async def can_be_deleted(self, proveedor_id: int) -> Tuple[bool, str]:
        """Verifica si el proveedor puede ser eliminado"""
        # Verificar saldo pendiente
        saldo = await self.get_saldo_actual(proveedor_id)
        if saldo > 0:
            return False, f"El proveedor tiene saldo pendiente: Q{saldo}"
        
        # Verificar facturas abiertas
        if await self.has_open_invoices(proveedor_id):
            return False, "El proveedor tiene facturas abiertas pendientes"
        
        return True, ""

    # ========================
    # Estado de cuenta
    # ========================

    async def get_estado_cuenta(self, proveedor_id: int) -> Optional[EstadoCuentaDTO]:
        """Obtiene el estado de cuenta completo del proveedor"""
        query = select(ProveedorModel).where(
            and_(
                ProveedorModel.id == proveedor_id,
                ProveedorModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return None
        
        # TODO: Implementar cálculos reales cuando se tengan los módulos de CxP y Compras
        saldo_actual = Decimal(str(model.saldo_actual))
        limite_credito = Decimal(str(model.limite_credito)) if model.limite_credito else Decimal('0.00')
        disponible = limite_credito - saldo_actual if model.credito_habilitado else Decimal('0.00')
        
        return EstadoCuentaDTO(
            proveedor_id=proveedor_id,
            saldo_actual=saldo_actual,
            limite_credito=limite_credito,
            disponible=disponible,
            facturas_abiertas=0,  # TODO: Calcular desde CxP
            facturas_vencidas=0,  # TODO: Calcular desde CxP
            dias_promedio_pago=0.0,  # TODO: Calcular desde historial
            total_comprado_mes=Decimal('0.00'),  # TODO: Calcular desde Compras
            total_comprado_anio=Decimal('0.00')  # TODO: Calcular desde Compras
        )

    # ========================
    # Gestión de contactos
    # ========================

    async def ensure_single_contacto_principal(self, proveedor_id: int) -> None:
        """Garantiza que solo hay un contacto principal por proveedor"""
        # Obtener todos los contactos principales
        query = select(ProveedorContactoModel).where(
            and_(
                ProveedorContactoModel.proveedor_id == proveedor_id,
                ProveedorContactoModel.principal == True
            )
        ).order_by(ProveedorContactoModel.id)
        
        result = await self.session.execute(query)
        principals = result.scalars().all()
        
        if len(principals) > 1:
            # Dejar solo el primero como principal
            for i, contacto in enumerate(principals):
                if i > 0:
                    contacto.principal = False
            await self.session.commit()

    async def validate_contacto_email_unique(
        self,
        proveedor_id: int,
        email: str,
        exclude_contacto_id: Optional[int] = None
    ) -> bool:
        """Valida que el email del contacto sea único dentro del proveedor"""
        conditions = [
            ProveedorContactoModel.proveedor_id == proveedor_id,
            ProveedorContactoModel.email == email
        ]
        
        if exclude_contacto_id:
            conditions.append(ProveedorContactoModel.id != exclude_contacto_id)
        
        query = select(func.count(ProveedorContactoModel.id)).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar() == 0

    # ========================
    # Relaciones con sucursales
    # ========================

    async def link_to_sucursal(
        self,
        proveedor_id: int,
        sucursal_id: int,
        condiciones_especiales: Optional[str] = None,
        dias_visita: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Asocia un proveedor a una sucursal con condiciones especiales"""
        try:
            # Verificar que no exista la relación
            query = select(proveedor_sucursales).where(
                and_(
                    proveedor_sucursales.c.proveedor_id == proveedor_id,
                    proveedor_sucursales.c.branch_id == sucursal_id
                )
            )
            result = await self.session.execute(query)
            existing = result.fetchone()
            
            if existing:
                return False  # Ya existe la relación
            
            # Crear la relación
            stmt = proveedor_sucursales.insert().values(
                proveedor_id=proveedor_id,
                branch_id=sucursal_id,
                condiciones_especiales=condiciones_especiales,
                dias_visita=dias_visita
            )
            await self.session.execute(stmt)
            await self.session.commit()
            return True
            
        except IntegrityError:
            await self.session.rollback()
            return False

    async def unlink_from_sucursal(
        self,
        proveedor_id: int,
        sucursal_id: int
    ) -> bool:
        """Desasocia un proveedor de una sucursal"""
        stmt = proveedor_sucursales.delete().where(
            and_(
                proveedor_sucursales.c.proveedor_id == proveedor_id,
                proveedor_sucursales.c.branch_id == sucursal_id
            )
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0

    async def get_sucursales_by_proveedor(self, proveedor_id: int) -> List[Dict[str, Any]]:
        """Obtiene las sucursales asociadas al proveedor"""
        query = (
            select(
                BranchModel,
                proveedor_sucursales.c.condiciones_especiales,
                proveedor_sucursales.c.dias_visita
            )
            .select_from(
                proveedor_sucursales.join(BranchModel)
            )
            .where(proveedor_sucursales.c.proveedor_id == proveedor_id)
        )
        
        result = await self.session.execute(query)
        rows = result.all()
        
        sucursales = []
        for row in rows:
            sucursal, condiciones, dias_visita = row
            sucursales.append({
                "id": sucursal.id,
                "name": sucursal.name,
                "address": sucursal.address,
                "is_active": sucursal.is_active,
                "condiciones_especiales": condiciones,
                "dias_visita": dias_visita
            })
        
        return sucursales

    async def get_proveedores_by_sucursal(self, sucursal_id: int) -> List[Proveedor]:
        """Obtiene los proveedores que atienden una sucursal"""
        query = (
            select(ProveedorModel)
            .options(
                selectinload(ProveedorModel.contactos),
                selectinload(ProveedorModel.direcciones),
                selectinload(ProveedorModel.bancos)
            )
            .select_from(
                proveedor_sucursales.join(ProveedorModel)
            )
            .where(
                and_(
                    proveedor_sucursales.c.branch_id == sucursal_id,
                    ProveedorModel.deleted_at.is_(None)
                )
            )
        )
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    # ========================
    # Gestión de subentidades - Contactos
    # ========================

    async def add_contacto(
        self,
        proveedor_id: int,
        contacto: ProveedorContacto
    ) -> ProveedorContacto:
        """Agrega un contacto al proveedor"""
        # Si es principal, desactivar otros principales
        if contacto.principal:
            await self.ensure_single_contacto_principal(proveedor_id)
        
        # Validar email único por proveedor
        if contacto.email:
            if not await self.validate_contacto_email_unique(proveedor_id, contacto.email):
                raise ConflictException(f"Ya existe un contacto con el email {contacto.email} para este proveedor")
        
        model = ProveedorContactoModel(
            proveedor_id=proveedor_id,
            nombre=contacto.nombre,
            cargo=contacto.cargo,
            email=contacto.email,
            telefono=contacto.telefono,
            whatsapp=contacto.whatsapp,
            notas=contacto.notas,
            principal=contacto.principal
        )
        
        self.session.add(model)
        await self.session.commit()
        await self.session.refresh(model)
        
        return ProveedorContacto(
            id=model.id,
            nombre=model.nombre,
            cargo=model.cargo,
            email=model.email,
            telefono=model.telefono,
            whatsapp=model.whatsapp,
            notas=model.notas,
            principal=model.principal,
            proveedor_id=model.proveedor_id
        )

    async def update_contacto(
        self,
        contacto_id: int,
        contacto_data: Dict[str, Any]
    ) -> Optional[ProveedorContacto]:
        """Actualiza un contacto"""
        query = select(ProveedorContactoModel).where(
            ProveedorContactoModel.id == contacto_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return None
        
        # Validar email único si se está cambiando
        if "email" in contacto_data and contacto_data["email"]:
            if not await self.validate_contacto_email_unique(
                model.proveedor_id, 
                contacto_data["email"], 
                contacto_id
            ):
                raise ConflictException(f"Ya existe un contacto con el email {contacto_data['email']} para este proveedor")
        
        # Si se está marcando como principal, desactivar otros
        if contacto_data.get("principal", False):
            await self.ensure_single_contacto_principal(model.proveedor_id)
        
        # Actualizar campos
        for key, value in contacto_data.items():
            if hasattr(model, key):
                setattr(model, key, value)
        
        await self.session.commit()
        await self.session.refresh(model)
        
        return ProveedorContacto(
            id=model.id,
            nombre=model.nombre,
            cargo=model.cargo,
            email=model.email,
            telefono=model.telefono,
            whatsapp=model.whatsapp,
            notas=model.notas,
            principal=model.principal,
            proveedor_id=model.proveedor_id
        )

    async def delete_contacto(self, contacto_id: int) -> bool:
        """Elimina un contacto"""
        query = select(ProveedorContactoModel).where(
            ProveedorContactoModel.id == contacto_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        await self.session.delete(model)
        await self.session.commit()
        return True

    # ========================
    # Gestión de subentidades - Direcciones
    # ========================

    async def add_direccion(
        self,
        proveedor_id: int,
        direccion: ProveedorDireccion
    ) -> ProveedorDireccion:
        """Agrega una dirección al proveedor"""
        model = ProveedorDireccionModel(
            proveedor_id=proveedor_id,
            etiqueta=direccion.etiqueta,
            pais=direccion.pais,
            departamento=direccion.departamento,
            municipio=direccion.municipio,
            linea1=direccion.linea1,
            linea2=direccion.linea2,
            codigo_postal=direccion.codigo_postal,
            es_facturacion=direccion.es_facturacion,
            es_envio=direccion.es_envio
        )
        
        self.session.add(model)
        await self.session.commit()
        await self.session.refresh(model)
        
        return ProveedorDireccion(
            id=model.id,
            etiqueta=model.etiqueta,
            pais=model.pais,
            departamento=model.departamento,
            municipio=model.municipio,
            linea1=model.linea1,
            linea2=model.linea2,
            codigo_postal=model.codigo_postal,
            es_facturacion=model.es_facturacion,
            es_envio=model.es_envio,
            proveedor_id=model.proveedor_id
        )

    async def update_direccion(
        self,
        direccion_id: int,
        direccion_data: Dict[str, Any]
    ) -> Optional[ProveedorDireccion]:
        """Actualiza una dirección"""
        query = select(ProveedorDireccionModel).where(
            ProveedorDireccionModel.id == direccion_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return None
        
        # Actualizar campos
        for key, value in direccion_data.items():
            if hasattr(model, key):
                setattr(model, key, value)
        
        await self.session.commit()
        await self.session.refresh(model)
        
        return ProveedorDireccion(
            id=model.id,
            etiqueta=model.etiqueta,
            pais=model.pais,
            departamento=model.departamento,
            municipio=model.municipio,
            linea1=model.linea1,
            linea2=model.linea2,
            codigo_postal=model.codigo_postal,
            es_facturacion=model.es_facturacion,
            es_envio=model.es_envio,
            proveedor_id=model.proveedor_id
        )

    async def delete_direccion(self, direccion_id: int) -> bool:
        """Elimina una dirección"""
        query = select(ProveedorDireccionModel).where(
            ProveedorDireccionModel.id == direccion_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        await self.session.delete(model)
        await self.session.commit()
        return True

    # ========================
    # Gestión de subentidades - Bancos
    # ========================

    async def add_banco(
        self,
        proveedor_id: int,
        banco: ProveedorBanco
    ) -> ProveedorBanco:
        """Agrega una cuenta bancaria al proveedor"""
        model = ProveedorBancoModel(
            proveedor_id=proveedor_id,
            banco=banco.banco,
            tipo_cuenta=banco.tipo_cuenta,
            numero_cuenta=banco.numero_cuenta,
            titular=banco.titular,
            moneda=banco.moneda,
            swift_aba=banco.swift_aba
        )
        
        self.session.add(model)
        await self.session.commit()
        await self.session.refresh(model)
        
        return ProveedorBanco(
            id=model.id,
            banco=model.banco,
            tipo_cuenta=model.tipo_cuenta,
            numero_cuenta=model.numero_cuenta,
            titular=model.titular,
            moneda=model.moneda,
            swift_aba=model.swift_aba,
            proveedor_id=model.proveedor_id
        )

    async def update_banco(
        self,
        banco_id: int,
        banco_data: Dict[str, Any]
    ) -> Optional[ProveedorBanco]:
        """Actualiza una cuenta bancaria"""
        query = select(ProveedorBancoModel).where(
            ProveedorBancoModel.id == banco_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return None
        
        # Actualizar campos
        for key, value in banco_data.items():
            if hasattr(model, key):
                setattr(model, key, value)
        
        await self.session.commit()
        await self.session.refresh(model)
        
        return ProveedorBanco(
            id=model.id,
            banco=model.banco,
            tipo_cuenta=model.tipo_cuenta,
            numero_cuenta=model.numero_cuenta,
            titular=model.titular,
            moneda=model.moneda,
            swift_aba=model.swift_aba,
            proveedor_id=model.proveedor_id
        )

    async def delete_banco(self, banco_id: int) -> bool:
        """Elimina una cuenta bancaria"""
        query = select(ProveedorBancoModel).where(
            ProveedorBancoModel.id == banco_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        await self.session.delete(model)
        await self.session.commit()
        return True

    # ========================
    # Importación y exportación
    # ========================

    async def validate_import_data(
        self,
        import_data: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Valida datos para importación masiva"""
        valid_data = []
        errors = []
        
        for i, row in enumerate(import_data):
            row_errors = []
            
            # Validaciones básicas
            if not row.get("nombre_legal"):
                row_errors.append("nombre_legal es requerido")
            
            if not row.get("nit"):
                row_errors.append("nit es requerido")
            elif await self.exists_by_nit(row["nit"]):
                row_errors.append(f"El NIT {row['nit']} ya existe")
            
            if not row.get("email"):
                row_errors.append("email es requerido")
            elif await self.exists_by_email(row["email"]):
                row_errors.append(f"El email {row['email']} ya existe")
            
            if row_errors:
                errors.append({
                    "row": i + 1,
                    "data": row,
                    "errors": row_errors
                })
            else:
                valid_data.append(row)
        
        return valid_data, errors

    async def bulk_import(
        self,
        validated_data: List[Dict[str, Any]],
        created_by: Optional[int] = None
    ) -> Tuple[int, List[str]]:
        """Importación masiva de proveedores"""
        imported_count = 0
        errors = []
        
        for row in validated_data:
            try:
                # Crear entidad desde los datos
                entity = Proveedor.create_new(
                    nombre_legal=row["nombre_legal"],
                    nit=row["nit"],
                    email=row["email"],
                    telefono=row.get("telefono", "+50200000000"),
                    categoria=CategoriaProveedorEnum(row.get("categoria", "otro")),
                    tipo_persona=TipoPersonaEnum(row.get("tipo_persona", "juridica")),
                    nombre_comercial=row.get("nombre_comercial"),
                    website=row.get("website"),
                    departamento=row.get("departamento"),
                    municipio=row.get("municipio"),
                    direccion=row.get("direccion"),
                    observaciones=row.get("observaciones"),
                    created_by=created_by
                )
                
                await self.create(entity)
                imported_count += 1
                
            except Exception as e:
                errors.append(f"Error en fila con NIT {row['nit']}: {str(e)}")
        
        return imported_count, errors

    # ========================
    # Estadísticas y reportes
    # ========================

    async def get_proveedores_stats(self) -> Dict[str, Any]:
        """Obtiene estadísticas generales de proveedores"""
        # Total activos/inactivos
        total_query = select(func.count(ProveedorModel.id)).where(
            ProveedorModel.deleted_at.is_(None)
        )
        activos_query = select(func.count(ProveedorModel.id)).where(
            and_(
                ProveedorModel.deleted_at.is_(None),
                ProveedorModel.activo == True
            )
        )
        
        # Por categoría
        categoria_query = (
            select(
                ProveedorModel.categoria,
                func.count(ProveedorModel.id).label('count')
            )
            .where(ProveedorModel.deleted_at.is_(None))
            .group_by(ProveedorModel.categoria)
        )
        
        # Con crédito
        credito_query = select(func.count(ProveedorModel.id)).where(
            and_(
                ProveedorModel.deleted_at.is_(None),
                ProveedorModel.credito_habilitado == True
            )
        )
        
        # Promedios
        avg_rating_query = select(func.avg(ProveedorModel.rating)).where(
            ProveedorModel.deleted_at.is_(None)
        )
        avg_ontime_query = select(func.avg(ProveedorModel.on_time_pct)).where(
            ProveedorModel.deleted_at.is_(None)
        )
        avg_defect_query = select(func.avg(ProveedorModel.defect_rate_pct)).where(
            ProveedorModel.deleted_at.is_(None)
        )
        
        # Ejecutar queries
        total_result = await self.session.execute(total_query)
        activos_result = await self.session.execute(activos_query)
        categoria_result = await self.session.execute(categoria_query)
        credito_result = await self.session.execute(credito_query)
        avg_rating_result = await self.session.execute(avg_rating_query)
        avg_ontime_result = await self.session.execute(avg_ontime_query)
        avg_defect_result = await self.session.execute(avg_defect_query)
        
        total = total_result.scalar()
        activos = activos_result.scalar()
        credito = credito_result.scalar()
        
        por_categoria = {}
        for row in categoria_result:
            por_categoria[row.categoria.value] = row.count
        
        return {
            "total": total,
            "activos": activos,
            "inactivos": total - activos,
            "con_credito": credito,
            "por_categoria": por_categoria,
            "promedio_rating": float(avg_rating_result.scalar() or 0),
            "promedio_on_time_pct": float(avg_ontime_result.scalar() or 0),
            "promedio_defect_rate_pct": float(avg_defect_result.scalar() or 0)
        }

    async def get_top_proveedores_by_compras(
        self,
        limit: int = 10,
        periodo_meses: int = 12
    ) -> List[Dict[str, Any]]:
        """Obtiene los top proveedores por volumen de compras"""
        # TODO: Implementar cuando se tenga el módulo de Compras
        # Por ahora devolvemos una lista vacía
        return []