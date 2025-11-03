from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy import func, and_, or_, text, desc, asc
from sqlalchemy.exc import IntegrityError

from app.domain.entities.cliente import Cliente, GeneroEnum
from app.domain.repositories.cliente_repository import ClienteRepository
from app.infrastructure.orm.models import (
    ClienteModel, 
    BranchModel, 
    UserModel,
    GeneroEnum as GeneroModelEnum
)
from app.core.exceptions import (
    NotFoundException,
    ValidationException,
    ConflictException
)
from app.infrastructure.repositories.exceptions import RepositoryException


class ClienteRepositoryImpl(ClienteRepository):
    """
    Implementación del repositorio de Cliente.
    
    Maneja todas las operaciones de persistencia para clientes,
    incluyendo validaciones de unicidad, soft delete, activación
    y búsquedas con filtros complejos.
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Conversores Entity <-> Model
    # ========================
    
    def _model_to_entity(self, model: ClienteModel) -> Cliente:
        """Convierte un modelo ORM a entidad de dominio"""
        return Cliente(
            id=model.id,
            codigo=model.codigo,
            nombres=model.nombres,
            apellidos=model.apellidos,
            nombre_completo=model.nombre_completo,
            email=model.email,
            telefono=model.telefono,
            nit=model.nit,
            dpi=model.dpi,
            fecha_nacimiento=model.fecha_nacimiento,
            genero=GeneroEnum(model.genero.value) if model.genero else None,
            tiene_credito=model.tiene_credito,
            limite_credito=Decimal(str(model.limite_credito)),
            plazo_max_meses=model.plazo_max_meses,
            score_riesgo=model.score_riesgo,
            lista_negra=model.lista_negra,
            sucursal_id=model.sucursal_id,
            # Campos de autenticación
            password_hash=model.password_hash,
            email_verified=model.email_verified,
            email_verification_token=model.email_verification_token,
            password_reset_token=model.password_reset_token,
            password_reset_expires=model.password_reset_expires,
            last_login=model.last_login,
            login_attempts=model.login_attempts,
            locked_until=model.locked_until,
            # Estado y auditoría
            is_status=model.is_status,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
            created_by=model.created_by,
            updated_by=model.updated_by,
            deleted_by=model.deleted_by
        )

    def _entity_to_model_data(self, entity: Cliente) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        return {
            "codigo": entity.codigo,
            "nombres": entity.nombres,
            "apellidos": entity.apellidos,
            "nombre_completo": entity.nombre_completo,
            "email": entity.email,
            "telefono": entity.telefono,
            "nit": entity.nit,
            "dpi": entity.dpi,
            "fecha_nacimiento": entity.fecha_nacimiento,
            "genero": GeneroModelEnum(entity.genero.value if hasattr(entity.genero, 'value') else entity.genero) if entity.genero else None,
            "tiene_credito": entity.tiene_credito,
            "limite_credito": float(entity.limite_credito),
            "plazo_max_meses": entity.plazo_max_meses,
            "score_riesgo": entity.score_riesgo,
            "lista_negra": entity.lista_negra,
            "sucursal_id": entity.sucursal_id,
            # Campos de autenticación
            "password_hash": entity.password_hash,
            "email_verified": entity.email_verified,
            "email_verification_token": entity.email_verification_token,
            "password_reset_token": entity.password_reset_token,
            "password_reset_expires": entity.password_reset_expires,
            "last_login": entity.last_login,
            "login_attempts": entity.login_attempts,
            "locked_until": entity.locked_until,
            # Estado y auditoría
            "is_status": entity.is_status,
            "created_by": entity.created_by,
            "updated_by": entity.updated_by,
            "deleted_by": entity.deleted_by
        }

    # ========================
    # Operaciones básicas (BaseRepository)
    # ========================
    
    async def get_by_id(self, cliente_id: int) -> Optional[Cliente]:
        """Obtiene un cliente por ID"""
        query = select(ClienteModel).where(
            and_(
                ClienteModel.id == cliente_id,
                ClienteModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_id_include_deleted(self, cliente_id: int) -> Optional[Cliente]:
        """Obtiene un cliente por ID incluyendo eliminados"""
        query = select(ClienteModel).where(ClienteModel.id == cliente_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def create(self, entity: Cliente) -> Cliente:
        """Crea un nuevo cliente"""
        # Generar código si no existe
        if not entity.codigo:
            entity.codigo = await self.generate_codigo()
        
        # Validar unicidades antes de crear
        await self._validate_unique_fields(entity)
        
        model_data = self._entity_to_model_data(entity)
        model = ClienteModel(**model_data)
        
        self.session.add(model)
        try:
            await self.session.commit()
            await self.session.refresh(model)
            return self._model_to_entity(model)
        except IntegrityError as e:
            await self.session.rollback()
            raise ConflictException(f"Error de integridad al crear cliente: {str(e)}")

    async def update(self, entity: Cliente) -> Cliente:
        """Actualiza un cliente existente"""
        if not entity.id:
            raise ValidationException("ID es requerido para actualizar")
            
        # Validar unicidades excluyendo el ID actual
        await self._validate_unique_fields(entity, exclude_id=entity.id)
        
        query = select(ClienteModel).where(
            and_(
                ClienteModel.id == entity.id,
                ClienteModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            raise NotFoundException(f"Cliente con ID {entity.id} no encontrado")
        
        # Actualizar campos
        model_data = self._entity_to_model_data(entity)
        for key, value in model_data.items():
            if hasattr(model, key):
                setattr(model, key, value)
        
        model.updated_at = func.now()
        
        try:
            await self.session.commit()
            await self.session.refresh(model)
            return self._model_to_entity(model)
        except IntegrityError as e:
            await self.session.rollback()
            raise ConflictException(f"Error de integridad al actualizar cliente: {str(e)}")

    async def delete(self, cliente_id: int) -> bool:
        """Eliminación física (no recomendada, usar soft_delete)"""
        query = select(ClienteModel).where(ClienteModel.id == cliente_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        await self.session.delete(model)
        await self.session.commit()
        return True

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Cliente]:
        """Obtiene todos los clientes activos"""
        query = select(ClienteModel).where(
            ClienteModel.deleted_at.is_(None)
        ).offset(skip).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    # ========================
    # Búsquedas por campos únicos
    # ========================
    
    async def get_by_codigo(self, codigo: str) -> Optional[Cliente]:
        """Busca un cliente por su código único"""
        query = select(ClienteModel).where(
            and_(
                ClienteModel.codigo == codigo,
                ClienteModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_email(self, email: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por email"""
        conditions = [
            ClienteModel.email == email.lower(),
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel).where(and_(*conditions))
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_telefono(self, telefono: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por teléfono"""
        conditions = [
            ClienteModel.telefono == telefono,
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel).where(and_(*conditions))
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por NIT"""
        conditions = [
            ClienteModel.nit == nit,
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel).where(and_(*conditions))
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    async def get_by_dpi(self, dpi: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por DPI"""
        conditions = [
            ClienteModel.dpi == dpi,
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel).where(and_(*conditions))
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None

    # ========================
    # Validaciones de existencia y unicidad
    # ========================
    
    async def exists_by_codigo(self, codigo: str) -> bool:
        """Verifica si existe un cliente con el código dado"""
        query = select(ClienteModel.id).where(
            and_(
                ClienteModel.codigo == codigo,
                ClienteModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def exists_by_email(self, email: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el email dado"""
        conditions = [
            ClienteModel.email == email.lower(),
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel.id).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def exists_by_telefono(self, telefono: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el teléfono dado"""
        conditions = [
            ClienteModel.telefono == telefono,
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel.id).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def exists_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el NIT dado"""
        conditions = [
            ClienteModel.nit == nit,
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel.id).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def exists_by_dpi(self, dpi: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el DPI dado"""
        conditions = [
            ClienteModel.dpi == dpi,
            ClienteModel.deleted_at.is_(None)
        ]
        
        if exclude_id:
            conditions.append(ClienteModel.id != exclude_id)
        
        query = select(ClienteModel.id).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    # ========================
    # Generación de código único
    # ========================
    
    async def generate_codigo(self) -> str:
        """Genera un código único en formato CLI-YYYYMM-####"""
        now = datetime.now()
        prefix = f"CLI-{now.year:04d}{now.month:02d}"
        
        # Buscar el último número para el prefijo actual
        query = select(ClienteModel.codigo).where(
            ClienteModel.codigo.like(f"{prefix}-%")
        ).order_by(desc(ClienteModel.codigo))
        
        result = await self.session.execute(query)
        last_codigo = result.scalar()
        
        if last_codigo:
            # Extraer el número y sumarle 1
            try:
                last_number = int(last_codigo.split('-')[-1])
                next_number = last_number + 1
            except (ValueError, IndexError):
                next_number = 1
        else:
            next_number = 1
        
        return f"{prefix}-{next_number:04d}"

    # ========================
    # Consultas paginadas con filtros
    # ========================
    
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        is_status: Optional[bool] = None,
        tiene_credito: Optional[bool] = None,
        lista_negra: Optional[bool] = None,
        sucursal_id: Optional[int] = None,
        score_min: Optional[int] = None,
        score_max: Optional[int] = None,
        plazo_max_meses: Optional[int] = None,
        created_from: Optional[date] = None,
        created_to: Optional[date] = None,
        sort_by: str = "nombre_completo",
        order: str = "asc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene clientes paginados con filtros opcionales"""
        
        # Calcular offset
        offset = (page - 1) * limit
        
        # Query base
        query = select(ClienteModel).options(
            selectinload(ClienteModel.sucursal)
        )
        
        # Query para contar total
        count_query = select(func.count(ClienteModel.id))
        
        # Condiciones base
        conditions = []
        
        # Incluir/excluir eliminados
        if not include_deleted:
            conditions.append(ClienteModel.deleted_at.is_(None))
        
        # Filtro de búsqueda
        if search:
            search_term = f"%{search.lower()}%"
            search_conditions = [
                ClienteModel.nombre_completo.ilike(search_term),
                ClienteModel.nombres.ilike(search_term),
                ClienteModel.apellidos.ilike(search_term),
                ClienteModel.codigo.ilike(search_term),
                ClienteModel.email.ilike(search_term),
                ClienteModel.telefono.ilike(search_term),
                ClienteModel.nit.ilike(search_term),
                ClienteModel.dpi.ilike(search_term),
            ]
            conditions.append(or_(*search_conditions))
        
        # Filtros específicos
        if is_status is not None:
            conditions.append(ClienteModel.is_status == is_status)
        
        if tiene_credito is not None:
            conditions.append(ClienteModel.tiene_credito == tiene_credito)
        
        if lista_negra is not None:
            conditions.append(ClienteModel.lista_negra == lista_negra)
        
        if sucursal_id is not None:
            conditions.append(ClienteModel.sucursal_id == sucursal_id)
        
        if score_min is not None:
            conditions.append(ClienteModel.score_riesgo >= score_min)
        
        if score_max is not None:
            conditions.append(ClienteModel.score_riesgo <= score_max)
        
        if plazo_max_meses is not None:
            conditions.append(ClienteModel.plazo_max_meses == plazo_max_meses)
        
        if created_from:
            conditions.append(ClienteModel.created_at >= created_from)
        
        if created_to:
            # Incluir todo el día
            created_to_end = datetime.combine(created_to, datetime.max.time())
            conditions.append(ClienteModel.created_at <= created_to_end)
        
        # Aplicar condiciones
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Ordenamiento
        sort_column = self._get_sort_column(sort_by)
        if order.lower() == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))
        
        # Aplicar paginación
        query = query.offset(offset).limit(limit)
        
        # Ejecutar queries
        result = await self.session.execute(query)
        count_result = await self.session.execute(count_query)
        
        models = result.scalars().all()
        total = count_result.scalar()
        
        # Calcular metadatos de paginación
        pages = (total + limit - 1) // limit if total > 0 else 1
        has_next = page < pages
        has_prev = page > 1
        
        return {
            "items": [self._model_to_entity(model) for model in models],
            "total": total,
            "page": page,
            "limit": limit,
            "pages": pages,
            "has_next": has_next,
            "has_prev": has_prev
        }

    def _get_sort_column(self, sort_by: str):
        """Obtiene la columna de ordenamiento válida"""
        valid_sorts = {
            "nombre_completo": ClienteModel.nombre_completo,
            "created_at": ClienteModel.created_at,
            "score_riesgo": ClienteModel.score_riesgo,
            "limite_credito": ClienteModel.limite_credito,
            "codigo": ClienteModel.codigo,
            "email": ClienteModel.email,
            "telefono": ClienteModel.telefono
        }
        return valid_sorts.get(sort_by, ClienteModel.nombre_completo)

    # ========================
    # Operaciones de estado (soft delete y activación)
    # ========================
    
    async def soft_delete(self, cliente_id: int, deleted_by: Optional[int] = None) -> bool:
        """Marca un cliente como eliminado (soft delete)"""
        query = select(ClienteModel).where(
            and_(
                ClienteModel.id == cliente_id,
                ClienteModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        model.deleted_at = func.now()
        model.deleted_by = deleted_by
        
        await self.session.commit()
        return True

    async def restore(self, cliente_id: int, updated_by: Optional[int] = None) -> bool:
        """Restaura un cliente eliminado"""
        query = select(ClienteModel).where(
            and_(
                ClienteModel.id == cliente_id,
                ClienteModel.deleted_at.is_not(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        model.deleted_at = None
        model.deleted_by = None
        model.updated_by = updated_by
        model.updated_at = func.now()
        
        await self.session.commit()
        return True

    async def activate(self, cliente_id: int, updated_by: Optional[int] = None) -> bool:
        """Activa un cliente"""
        query = select(ClienteModel).where(
            and_(
                ClienteModel.id == cliente_id,
                ClienteModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        model.is_status = True
        model.updated_by = updated_by
        model.updated_at = func.now()
        
        await self.session.commit()
        return True

    async def deactivate(self, cliente_id: int, updated_by: Optional[int] = None) -> bool:
        """Desactiva un cliente y su crédito si lo tiene"""
        query = select(ClienteModel).where(
            and_(
                ClienteModel.id == cliente_id,
                ClienteModel.deleted_at.is_(None)
            )
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        model.is_status = False
        model.updated_by = updated_by
        model.updated_at = func.now()
        
        # Si tiene crédito, desactivarlo
        if model.tiene_credito:
            model.tiene_credito = False
            model.limite_credito = 0.00
            model.plazo_max_meses = 0
        
        await self.session.commit()
        return True

    # ========================
    # Consultas específicas de negocio
    # ========================
    
    async def get_clientes_con_credito(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene clientes que tienen crédito activo"""
        conditions = [
            ClienteModel.deleted_at.is_(None),
            ClienteModel.is_status == True,
            ClienteModel.tiene_credito == True
        ]
        
        if sucursal_id:
            conditions.append(ClienteModel.sucursal_id == sucursal_id)
        
        return await self.get_paginated(
            page=page,
            limit=limit,
            tiene_credito=True,
            is_status=True,
            sucursal_id=sucursal_id
        )

    async def get_clientes_lista_negra(
        self,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene clientes en lista negra"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            lista_negra=True
        )

    async def get_clientes_sin_actividad(
        self,
        dias: int = 90,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene clientes sin actividad en los últimos N días"""
        # Esta implementación es básica, en un sistema real consultaríamos
        # tabla de pedidos o actividades del cliente
        from_date = datetime.now().date()
        from_date = date(from_date.year, from_date.month, from_date.day - dias)
        
        return await self.get_paginated(
            page=page,
            limit=limit,
            created_to=from_date
        )

    async def get_estadisticas_credito(self) -> Dict[str, Any]:
        """Obtiene estadísticas generales de crédito"""
        # Clientes con crédito
        query_con_credito = select(func.count(ClienteModel.id)).where(
            and_(
                ClienteModel.deleted_at.is_(None),
                ClienteModel.is_status == True,
                ClienteModel.tiene_credito == True
            )
        )
        
        # Límite total
        query_limite_total = select(func.sum(ClienteModel.limite_credito)).where(
            and_(
                ClienteModel.deleted_at.is_(None),
                ClienteModel.is_status == True,
                ClienteModel.tiene_credito == True
            )
        )
        
        # Promedio de score
        query_promedio_score = select(func.avg(ClienteModel.score_riesgo)).where(
            and_(
                ClienteModel.deleted_at.is_(None),
                ClienteModel.is_status == True
            )
        )
        
        # Lista negra
        query_lista_negra = select(func.count(ClienteModel.id)).where(
            and_(
                ClienteModel.deleted_at.is_(None),
                ClienteModel.lista_negra == True
            )
        )
        
        # Ejecutar queries
        result_con_credito = await self.session.execute(query_con_credito)
        result_limite_total = await self.session.execute(query_limite_total)
        result_promedio_score = await self.session.execute(query_promedio_score)
        result_lista_negra = await self.session.execute(query_lista_negra)
        
        return {
            "total_con_credito": result_con_credito.scalar() or 0,
            "limite_total": result_limite_total.scalar() or 0,
            "promedio_score": round(result_promedio_score.scalar() or 0, 2),
            "en_lista_negra": result_lista_negra.scalar() or 0
        }

    # ========================
    # Validaciones de integridad referencial
    # ========================
    
    async def validate_sucursal_exists_and_active(self, sucursal_id: int) -> bool:
        """Valida que la sucursal exista y esté activa"""
        query = select(BranchModel.id).where(
            and_(
                BranchModel.id == sucursal_id,
                BranchModel.is_active == True
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    # ========================
    # Métodos de apoyo
    # ========================
    
    async def _validate_unique_fields(self, entity: Cliente, exclude_id: Optional[int] = None):
        """Valida que los campos únicos no estén duplicados"""
        errors = []
        
        # Validar email si existe
        if entity.email and await self.exists_by_email(entity.email, exclude_id):
            errors.append(f"Ya existe un cliente con el email {entity.email}")
        
        # Validar teléfono
        if await self.exists_by_telefono(entity.telefono, exclude_id):
            errors.append(f"Ya existe un cliente con el teléfono {entity.telefono}")
        
        # Validar NIT si existe
        if entity.nit and await self.exists_by_nit(entity.nit, exclude_id):
            errors.append(f"Ya existe un cliente con el NIT {entity.nit}")
        
        # Validar DPI si existe
        if entity.dpi and await self.exists_by_dpi(entity.dpi, exclude_id):
            errors.append(f"Ya existe un cliente con el DPI {entity.dpi}")
        
        # Validar código
        if entity.codigo and await self.exists_by_codigo(entity.codigo):
            if not exclude_id or entity.codigo != (await self.get_by_id(exclude_id)).codigo:
                errors.append(f"Ya existe un cliente con el código {entity.codigo}")
        
        if errors:
            raise ConflictException("; ".join(errors))

    # ========================
    # Métodos para autenticación
    # ========================

    async def get_by_verification_token(self, token: str) -> Optional[Cliente]:
        """Busca un cliente por token de verificación de email"""
        try:
            result = await self.db.execute(
                select(ClienteModel)
                .where(
                    ClienteModel.email_verification_token == token,
                    ClienteModel.deleted_at.is_(None)
                )
            )
            cliente_model = result.scalars().first()

            if not cliente_model:
                return None

            return self._model_to_entity(cliente_model)

        except Exception as e:
            raise RepositoryException(f"Error buscando cliente por token de verificación: {str(e)}")

    async def get_by_reset_token(self, token: str) -> Optional[Cliente]:
        """Busca un cliente por token de reset de contraseña"""
        try:
            result = await self.db.execute(
                select(ClienteModel)
                .where(
                    ClienteModel.password_reset_token == token,
                    ClienteModel.deleted_at.is_(None)
                )
            )
            cliente_model = result.scalars().first()

            if not cliente_model:
                return None

            return self._model_to_entity(cliente_model)

        except Exception as e:
            raise RepositoryException(f"Error buscando cliente por token de reset: {str(e)}")

    # ========================
    # Métodos para reportes
    # ========================

    async def get_clientes_para_reporte(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        estado: Optional[bool] = None,
        busqueda: Optional[str] = None
    ) -> List[Cliente]:
        """Obtiene clientes para reporte con filtros"""
        try:
            # Construir query base con join para obtener sucursal
            query = select(ClienteModel).options(
                joinedload(ClienteModel.sucursal)
            ).where(ClienteModel.deleted_at.is_(None))

            # Aplicar filtros
            conditions = []

            if fecha_desde is not None:
                conditions.append(
                    func.date(ClienteModel.created_at) >= fecha_desde
                )

            if fecha_hasta is not None:
                conditions.append(
                    func.date(ClienteModel.created_at) <= fecha_hasta
                )

            if estado is not None:
                conditions.append(ClienteModel.is_status == estado)

            if busqueda:
                search_pattern = f"%{busqueda}%"
                conditions.append(
                    or_(
                        ClienteModel.nombre_completo.ilike(search_pattern),
                        ClienteModel.email.ilike(search_pattern),
                        ClienteModel.nombres.ilike(search_pattern),
                        ClienteModel.apellidos.ilike(search_pattern)
                    )
                )

            if conditions:
                query = query.where(and_(*conditions))

            # Ordenar por nombre
            query = query.order_by(ClienteModel.nombre_completo.asc())

            # Ejecutar query
            result = await self.session.execute(query)
            clientes_models = result.unique().scalars().all()

            # Convertir a entidades
            return [self._model_to_entity(model) for model in clientes_models]

        except Exception as e:
            raise RepositoryException(f"Error obteniendo clientes para reporte: {str(e)}")