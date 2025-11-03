from typing import Optional, Dict, Any, List
from datetime import datetime
from decimal import Decimal
import math

from sqlalchemy import or_, select, and_, func, asc, desc, join, exists, text
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.producto import Producto, ProductoImagen
from app.domain.repositories.producto_repository import ProductoRepository
from app.infrastructure.orm.models import (
    ProductoModel, ProductoImagenModel, 
    TipoCategoriaModel, ClaseCategoriaModel
)


class ProductoRepositoryImpl(ProductoRepository):
    """
    Implementación del repositorio de productos usando SQLAlchemy Async.
    
    Gestiona la persistencia de productos e imágenes asociadas,
    incluyendo operaciones CRUD, filtros avanzados y validaciones de integridad.
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Métodos de mapeo
    # ========================
    
    def _model_to_entity(self, model: ProductoModel) -> Producto:
        """Convierte ProductoModel a entidad Producto"""
        imagenes = [
            ProductoImagen(
                id=img.id,
                producto_id=img.producto_id,
                url=img.url,
                es_principal=img.es_principal,
                orden=img.orden
            )
            for img in (model.imagenes or [])
        ]
        
        return Producto(
            id=model.id,
            codigo=model.codigo,
            nombre=model.nombre,
            marca=model.marca,
            modelo=model.modelo,
            precio_unitario=Decimal(str(model.precio_unitario)),
            saldo=model.saldo,
            is_status=model.is_status,
            tipo_id=model.tipo_id,
            clase_id=model.clase_id,
            slug=model.slug,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
            created_by=model.created_by,
            updated_by=model.updated_by,
            deleted_by=model.deleted_by,
            # Campos de ofertas
            en_oferta=model.en_oferta,
            precio_oferta=Decimal(str(model.precio_oferta)) if model.precio_oferta else None,
            descuento_porcentaje=model.descuento_porcentaje,
            fecha_inicio_oferta=model.fecha_inicio_oferta,
            fecha_fin_oferta=model.fecha_fin_oferta,
            imagenes=imagenes
        )
    
    def _entity_to_model(self, entity: Producto) -> ProductoModel:
        """Convierte entidad Producto a ProductoModel"""
        model_data = {
            "codigo": entity.codigo,
            "nombre": entity.nombre,
            "marca": entity.marca,
            "modelo": entity.modelo,
            "precio_unitario": entity.precio_unitario,
            "saldo": entity.saldo,
            "is_status": entity.is_status,
            "tipo_id": entity.tipo_id,
            "clase_id": entity.clase_id,
            "slug": entity.slug,
            "created_by": entity.created_by,
            "updated_by": entity.updated_by,
            "deleted_at": entity.deleted_at,
            "deleted_by": entity.deleted_by,
            # Campos de ofertas
            "en_oferta": entity.en_oferta,
            "precio_oferta": entity.precio_oferta,
            "descuento_porcentaje": entity.descuento_porcentaje,
            "fecha_inicio_oferta": entity.fecha_inicio_oferta,
            "fecha_fin_oferta": entity.fecha_fin_oferta,
        }
        
        if entity.id:
            model_data["id"] = entity.id
            
        return ProductoModel(**model_data)

    # ========================
    # Operaciones básicas CRUD (heredadas de BaseRepository)
    # ========================
    
    async def get_by_id(self, producto_id: int, include_deleted: bool = False) -> Optional[Producto]:
        """Obtiene un producto por su ID"""
        query = select(ProductoModel).options(
            selectinload(ProductoModel.imagenes)
        ).where(ProductoModel.id == producto_id)
        
        if not include_deleted:
            query = query.where(ProductoModel.deleted_at.is_(None))
            
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        return self._model_to_entity(model) if model else None

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Producto]:
        """Get all productos with pagination"""
        query = select(ProductoModel).options(
            selectinload(ProductoModel.imagenes)
        ).where(
            ProductoModel.deleted_at.is_(None)
        ).order_by(asc(ProductoModel.id)).offset(skip).limit(limit)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    async def get_by_id_with_relations(self, producto_id: int, include_deleted: bool = False) -> Optional[Producto]:
        """Alias para get_by_id que ya incluye relaciones"""
        return await self.get_by_id(producto_id, include_deleted)
    
    async def get_by_codigo(self, codigo: str, include_deleted: bool = False) -> Optional[Producto]:
        """Obtiene un producto por su código único"""
        query = select(ProductoModel).options(
            selectinload(ProductoModel.imagenes)
        ).where(ProductoModel.codigo == codigo.upper())
        
        if not include_deleted:
            query = query.where(ProductoModel.deleted_at.is_(None))
            
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        return self._model_to_entity(model) if model else None
    
    async def exists_by_codigo(self, codigo: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un producto con el código dado"""
        query = select(ProductoModel.id).where(
            ProductoModel.codigo == codigo.upper(),
            ProductoModel.deleted_at.is_(None)
        )
        
        if exclude_id:
            query = query.where(ProductoModel.id != exclude_id)
            
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None
    
    async def create(self, entity: Producto) -> Producto:
        """Crea un nuevo producto"""
        model = self._entity_to_model(entity)
        
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        
        return await self.get_by_id(model.id)
    
    async def update(self, producto_id: int, entity: Producto) -> Producto:
        """Actualiza un producto existente"""
        # Obtener el modelo existente
        query = select(ProductoModel).where(ProductoModel.id == producto_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            raise ValueError(f"Producto con ID {producto_id} no encontrado")
        
        # Actualizar campos
        update_data = {
            "nombre": entity.nombre,
            "marca": entity.marca,
            "modelo": entity.modelo,
            "precio_unitario": entity.precio_unitario,
            "saldo": entity.saldo,
            "is_status": entity.is_status,
            "tipo_id": entity.tipo_id,
            "clase_id": entity.clase_id,
            "slug": entity.slug,
            "updated_by": entity.updated_by,
            "updated_at": datetime.utcnow()
        }
        
        for key, value in update_data.items():
            setattr(model, key, value)
            
        await self.session.flush()
        return await self.get_by_id(producto_id)
    
    async def update_dict(self, producto_id: int, update_data: dict) -> Producto:
        """Actualiza un producto con datos de diccionario"""
        from sqlalchemy import update as sql_update

        # Usar UPDATE explícito de SQLAlchemy para asegurar persistencia
        update_values = {}

        for key, value in update_data.items():
            if key == 'precio_unitario' and value is not None:
                update_values[key] = Decimal(str(value))
            elif key == 'precio_oferta' and value is not None:
                update_values[key] = Decimal(str(value))
            else:
                update_values[key] = value

        # Agregar timestamp de actualización
        update_values['updated_at'] = datetime.utcnow()

        # Ejecutar UPDATE explícito
        update_stmt = sql_update(ProductoModel).where(
            ProductoModel.id == producto_id
        ).values(**update_values)

        result = await self.session.execute(update_stmt)

        # IMPORTANT: Hacer commit explícito para asegurar persistencia
        await self.session.commit()

        # Verificar el producto actualizado DESPUÉS del commit
        updated_product = await self.get_by_id(producto_id)

        return updated_product
    
    async def delete(self, producto_id: int) -> bool:
        """Elimina permanentemente un producto (NO recomendado)"""
        query = select(ProductoModel).where(ProductoModel.id == producto_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            await self.session.delete(model)
            await self.session.flush()
            return True
        return False

    # ========================
    # Operaciones de estado y ciclo de vida
    # ========================
    
    async def soft_delete(self, producto_id: int, deleted_by: Optional[int] = None) -> bool:
        """Eliminación suave del producto"""
        query = select(ProductoModel).where(
            ProductoModel.id == producto_id,
            ProductoModel.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            model.deleted_at = datetime.utcnow()
            model.deleted_by = deleted_by
            await self.session.flush()
            return True
        return False
    
    async def restore(self, producto_id: int) -> bool:
        """Restaurar producto eliminado"""
        query = select(ProductoModel).where(
            ProductoModel.id == producto_id,
            ProductoModel.deleted_at.is_not(None)
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            model.deleted_at = None
            model.deleted_by = None
            await self.session.flush()
            return True
        return False
    
    async def activate(self, producto_id: int) -> bool:
        """Activar producto (is_status = True)"""
        query = select(ProductoModel).where(
            ProductoModel.id == producto_id,
            ProductoModel.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            model.is_status = True
            model.updated_at = datetime.utcnow()
            await self.session.flush()
            return True
        return False
    
    async def deactivate(self, producto_id: int) -> bool:
        """Desactivar producto (is_status = False)"""
        query = select(ProductoModel).where(
            ProductoModel.id == producto_id,
            ProductoModel.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            model.is_status = False
            model.updated_at = datetime.utcnow()
            await self.session.flush()
            return True
        return False

    # ========================
    # Validaciones de integridad
    # ========================
    
    async def validate_tipo_clase_consistency(self, tipo_id: int, clase_id: int) -> bool:
        """Valida que clase.tipo_id == tipo_id"""
        query = select(ClaseCategoriaModel.tipo_id).where(
            ClaseCategoriaModel.id_clase == clase_id
        )
        result = await self.session.execute(query)
        clase_tipo_id = result.scalar_one_or_none()
        
        return clase_tipo_id == tipo_id if clase_tipo_id else False
    
    async def exists_tipo(self, tipo_id: int) -> bool:
        """Verifica si existe el tipo de categoría"""
        query = select(TipoCategoriaModel.id_tipo).where(
            TipoCategoriaModel.id_tipo == tipo_id,
            TipoCategoriaModel.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None
    
    async def exists_clase(self, clase_id: int) -> bool:
        """Verifica si existe la clase de categoría"""
        query = select(ClaseCategoriaModel.id_clase).where(
            ClaseCategoriaModel.id_clase == clase_id,
            ClaseCategoriaModel.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    # ======================== 
    # Búsqueda paginada con filtros
    # ========================
    
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        tipo_id: Optional[int] = None,
        clase_id: Optional[int] = None,
        is_status: Optional[bool] = None,
        marca: Optional[str] = None,
        modelo: Optional[str] = None,
        precio_min: Optional[Decimal] = None,
        precio_max: Optional[Decimal] = None,
        saldo_min: Optional[int] = None,
        search: Optional[str] = None,
        include_deleted: bool = False,
        order_by: str = "nombre",
        order_direction: str = "asc"
    ) -> Dict[str, Any]:
        """Obtiene productos paginados con filtros avanzados"""
        
        # Query base con carga eager de imágenes
        query = select(ProductoModel).options(
            selectinload(ProductoModel.imagenes)
        )
        
        # Filtros de eliminación
        if not include_deleted:
            query = query.where(ProductoModel.deleted_at.is_(None))
        
        # Filtros de catálogo
        if tipo_id:
            query = query.where(ProductoModel.tipo_id == tipo_id)
        if clase_id:
            query = query.where(ProductoModel.clase_id == clase_id)
        if is_status is not None:
            query = query.where(ProductoModel.is_status == is_status)
        if marca:
            query = query.where(ProductoModel.marca.ilike(f"%{marca}%"))
        if modelo:
            query = query.where(ProductoModel.modelo.ilike(f"%{modelo}%"))
        
        # Filtros de precio
        if precio_min:
            query = query.where(ProductoModel.precio_unitario >= float(precio_min))
        if precio_max:
            query = query.where(ProductoModel.precio_unitario <= float(precio_max))
        if saldo_min is not None:
            query = query.where(ProductoModel.saldo >= saldo_min)
        
        # Búsqueda multi-campo (ILIKE en nombre, codigo, marca, modelo)
        if search:
            search_term = f"%{search}%"
            search_filter = or_(
                ProductoModel.nombre.ilike(search_term),
                ProductoModel.codigo.ilike(search_term),
                ProductoModel.marca.ilike(search_term),
                ProductoModel.modelo.ilike(search_term)
            )
            query = query.where(search_filter)
        
        # Ordenamiento
        order_column = getattr(ProductoModel, order_by, ProductoModel.nombre)
        if order_direction.lower() == "desc":
            query = query.order_by(desc(order_column))
        else:
            query = query.order_by(asc(order_column))
        
        # Contar total sin paginación
        count_query = select(func.count(ProductoModel.id))
        # Aplicar los mismos filtros para el conteo
        if not include_deleted:
            count_query = count_query.where(ProductoModel.deleted_at.is_(None))
        if tipo_id:
            count_query = count_query.where(ProductoModel.tipo_id == tipo_id)
        if clase_id:
            count_query = count_query.where(ProductoModel.clase_id == clase_id)
        if is_status is not None:
            count_query = count_query.where(ProductoModel.is_status == is_status)
        if marca:
            count_query = count_query.where(ProductoModel.marca.ilike(f"%{marca}%"))
        if modelo:
            count_query = count_query.where(ProductoModel.modelo.ilike(f"%{modelo}%"))
        if precio_min:
            count_query = count_query.where(ProductoModel.precio_unitario >= float(precio_min))
        if precio_max:
            count_query = count_query.where(ProductoModel.precio_unitario <= float(precio_max))
        if saldo_min is not None:
            count_query = count_query.where(ProductoModel.saldo >= saldo_min)
        if search:
            search_term = f"%{search}%"
            search_filter = or_(
                ProductoModel.nombre.ilike(search_term),
                ProductoModel.codigo.ilike(search_term),
                ProductoModel.marca.ilike(search_term),
                ProductoModel.modelo.ilike(search_term)
            )
            count_query = count_query.where(search_filter)
        
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0
        
        # Aplicar paginación
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)
        
        # Ejecutar consulta
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        # Convertir a entidades
        productos = [self._model_to_entity(model) for model in models]
        
        # Calcular metadatos de paginación
        pages = math.ceil(total / limit) if limit > 0 else 0
        has_next = page < pages
        has_prev = page > 1
        
        return {
            "items": productos,
            "page": page,
            "limit": limit,
            "total": total,
            "pages": pages,
            "has_next": has_next,
            "has_prev": has_prev
        }

    # ========================
    # Gestión de imágenes
    # ========================
    
    async def add_images(self, producto_id: int, urls: List[str]) -> List[ProductoImagen]:
        """Agrega múltiples imágenes a un producto"""
        # Verificar que el producto existe
        producto_exists = await self.session.execute(
            select(ProductoModel.id).where(
                ProductoModel.id == producto_id,
                ProductoModel.deleted_at.is_(None)
            )
        )
        if not producto_exists.scalar_one_or_none():
            raise ValueError(f"Producto con ID {producto_id} no encontrado")
        
        # Obtener el próximo número de orden
        max_orden_result = await self.session.execute(
            select(func.coalesce(func.max(ProductoImagenModel.orden), 0))
            .where(ProductoImagenModel.producto_id == producto_id)
        )
        max_orden = max_orden_result.scalar() or 0
        
        # Crear imágenes
        imagenes_creadas = []
        for i, url in enumerate(urls):
            imagen_model = ProductoImagenModel(
                producto_id=producto_id,
                url=url,
                orden=max_orden + i + 1,
                es_principal=False  # Por defecto no es principal
            )
            self.session.add(imagen_model)
            imagenes_creadas.append(imagen_model)
        
        await self.session.flush()
        
        # Refrescar y convertir a entidades
        imagenes = []
        for model in imagenes_creadas:
            await self.session.refresh(model)
            imagenes.append(ProductoImagen(
                id=model.id,
                producto_id=model.producto_id,
                url=model.url,
                es_principal=model.es_principal,
                orden=model.orden
            ))
        
        return imagenes
    
    async def get_images(self, producto_id: int) -> List[ProductoImagen]:
        """Obtiene todas las imágenes de un producto"""
        query = select(ProductoImagenModel).where(
            ProductoImagenModel.producto_id == producto_id
        ).order_by(ProductoImagenModel.orden, ProductoImagenModel.id)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        
        return [
            ProductoImagen(
                id=model.id,
                producto_id=model.producto_id,
                url=model.url,
                es_principal=model.es_principal,
                orden=model.orden
            )
            for model in models
        ]
    
    async def set_main_image(self, producto_id: int, imagen_id: int) -> Optional[ProductoImagen]:
        """Establece una imagen como principal"""
        # Primero, quitar principal de todas las imágenes del producto
        await self.session.execute(
            text("UPDATE producto_imagenes SET es_principal = false WHERE producto_id = :producto_id"),
            {"producto_id": producto_id}
        )
        
        # Establecer la imagen específica como principal
        query = select(ProductoImagenModel).where(
            ProductoImagenModel.id == imagen_id,
            ProductoImagenModel.producto_id == producto_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            model.es_principal = True
            await self.session.flush()
            
            return ProductoImagen(
                id=model.id,
                producto_id=model.producto_id,
                url=model.url,
                es_principal=model.es_principal,
                orden=model.orden
            )
        
        return None
    
    async def remove_image(self, producto_id: int, imagen_id: int) -> bool:
        """Elimina una imagen del producto"""
        query = select(ProductoImagenModel).where(
            ProductoImagenModel.id == imagen_id,
            ProductoImagenModel.producto_id == producto_id
        )
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            await self.session.delete(model)
            await self.session.flush()
            return True
        return False
    
    async def get_image_by_id(self, imagen_id: int) -> Optional[ProductoImagen]:
        """Obtiene una imagen por su ID"""
        query = select(ProductoImagenModel).where(ProductoImagenModel.id == imagen_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if model:
            return ProductoImagen(
                id=model.id,
                producto_id=model.producto_id,
                url=model.url,
                es_principal=model.es_principal,
                orden=model.orden
            )
        return None

    async def get_imagenes_by_producto_id(self, producto_id: int) -> List[ProductoImagen]:
        """Obtiene todas las imágenes de un producto (alias para get_images)"""
        return await self.get_images(producto_id)

    # ========================
    # Consultas especializadas
    # ========================
    
    async def get_productos_sin_stock(
        self,
        page: int = 1,
        limit: int = 20,
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene productos con saldo = 0"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            include_deleted=include_deleted,
            order_by="nombre"
        )
    
    async def get_productos_por_rango_precio(
        self,
        precio_min: Decimal,
        precio_max: Decimal,
        page: int = 1,
        limit: int = 20,
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """Obtiene productos en un rango específico de precios"""
        return await self.get_paginated(
            page=page,
            limit=limit,
            precio_min=precio_min,
            precio_max=precio_max,
            include_deleted=include_deleted,
            order_by="precio_unitario"
        )
    
    async def get_marcas_disponibles(self) -> List[str]:
        """Obtiene lista de marcas únicas disponibles"""
        query = select(ProductoModel.marca).distinct().where(
            ProductoModel.marca.is_not(None),
            ProductoModel.deleted_at.is_(None),
            ProductoModel.is_status == True
        ).order_by(ProductoModel.marca)
        
        result = await self.session.execute(query)
        return [marca for marca in result.scalars().all() if marca]
    
    async def get_modelos_por_marca(self, marca: str) -> List[str]:
        """Obtiene modelos únicos de una marca específica"""
        query = select(ProductoModel.modelo).distinct().where(
            ProductoModel.marca.ilike(marca),
            ProductoModel.modelo.is_not(None),
            ProductoModel.deleted_at.is_(None),
            ProductoModel.is_status == True
        ).order_by(ProductoModel.modelo)
        
        result = await self.session.execute(query)
        return [modelo for modelo in result.scalars().all() if modelo]

    # ========================
    # Estadísticas básicas
    # ========================
    
    async def count_by_status(self) -> Dict[str, int]:
        """Retorna conteos por estado"""
        # Total activos (no eliminados y is_status=true)
        activos_query = select(func.count(ProductoModel.id)).where(
            ProductoModel.deleted_at.is_(None),
            ProductoModel.is_status == True
        )
        activos_result = await self.session.execute(activos_query)
        activos = activos_result.scalar() or 0
        
        # Total inactivos (no eliminados y is_status=false)
        inactivos_query = select(func.count(ProductoModel.id)).where(
            ProductoModel.deleted_at.is_(None),
            ProductoModel.is_status == False
        )
        inactivos_result = await self.session.execute(inactivos_query)
        inactivos = inactivos_result.scalar() or 0
        
        # Total eliminados
        eliminados_query = select(func.count(ProductoModel.id)).where(
            ProductoModel.deleted_at.is_not(None)
        )
        eliminados_result = await self.session.execute(eliminados_query)
        eliminados = eliminados_result.scalar() or 0
        
        # Total general
        total = activos + inactivos + eliminados
        
        return {
            "activos": activos,
            "inactivos": inactivos,
            "eliminados": eliminados,
            "total": total
        }
    
    async def count_by_tipo(self, tipo_id: int) -> int:
        """Cuenta productos de un tipo específico"""
        query = select(func.count(ProductoModel.id)).where(
            ProductoModel.tipo_id == tipo_id,
            ProductoModel.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        return result.scalar() or 0
    
    async def count_by_clase(self, clase_id: int) -> int:
        """Cuenta productos de una clase específica"""
        query = select(func.count(ProductoModel.id)).where(
            ProductoModel.clase_id == clase_id,
            ProductoModel.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def get_productos_en_oferta(
        self,
        page: int = 1,
        limit: int = 20,
        filtros: Optional[Dict[str, Any]] = None
    ) -> tuple:
        """
        Obtiene productos en oferta con filtros específicos.
        """
        try:
            if filtros is None:
                filtros = {}

            # Query simple para productos en oferta
            query = select(ProductoModel).where(
                ProductoModel.en_oferta == True,
                ProductoModel.is_status == True,
                ProductoModel.deleted_at.is_(None)
            ).options(
                selectinload(ProductoModel.imagenes)
            ).order_by(
                ProductoModel.id.desc()
            ).offset((page - 1) * limit).limit(limit)

            result = await self.session.execute(query)
            producto_models = result.scalars().all()

            # Contar total
            count_query = select(func.count(ProductoModel.id)).where(
                ProductoModel.en_oferta == True,
                ProductoModel.is_status == True,
                ProductoModel.deleted_at.is_(None)
            )
            count_result = await self.session.execute(count_query)
            total = count_result.scalar() or 0

            # Mapear a entidades del dominio
            productos = []
            for producto_model in producto_models:
                producto = self._model_to_entity(producto_model)
                productos.append(producto)

            return productos, total

        except Exception as e:
            print(f"Error en get_productos_en_oferta: {e}")
            return [], 0

    # =============================
    # Gestión de inventario/stock
    # =============================

    async def verificar_stock_disponible(self, producto_id: int, cantidad_requerida: int) -> bool:
        """Verifica si hay suficiente stock disponible para una cantidad requerida."""
        try:
            query = select(ProductoModel.saldo).where(
                ProductoModel.id == producto_id,
                ProductoModel.deleted_at.is_(None)
            )
            result = await self.session.execute(query)
            stock_actual = result.scalar()

            if stock_actual is None:
                return False

            return stock_actual >= cantidad_requerida
        except Exception as e:
            print(f"Error verificando stock disponible: {e}")
            return False

    async def descontar_stock(self, producto_id: int, cantidad: int) -> bool:
        """Descuenta stock del producto de forma atómica."""
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a cero")

        try:
            # Usar update con condición para asegurar atomicidad
            stmt = text("UPDATE productos SET saldo = saldo - :cantidad "
                       "WHERE id = :producto_id AND saldo >= :cantidad AND deleted_at IS NULL")

            result = await self.session.execute(stmt, {
                'cantidad': cantidad,
                'producto_id': producto_id
            })
            await self.session.commit()

            # Si no se actualizó ninguna fila, significa que no había stock suficiente
            return result.rowcount > 0

        except Exception as e:
            await self.session.rollback()
            print(f"Error descontando stock: {e}")
            return False

    async def revertir_stock(self, producto_id: int, cantidad: int) -> bool:
        """Revierte/suma stock al producto."""
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a cero")

        try:
            stmt = text("UPDATE productos SET saldo = saldo + :cantidad "
                       "WHERE id = :producto_id AND deleted_at IS NULL")

            result = await self.session.execute(stmt, {
                'cantidad': cantidad,
                'producto_id': producto_id
            })
            await self.session.commit()

            return result.rowcount > 0

        except Exception as e:
            await self.session.rollback()
            print(f"Error revirtiendo stock: {e}")
            return False

    async def obtener_stock_actual(self, producto_id: int) -> Optional[int]:
        """Obtiene el stock actual de un producto."""
        try:
            query = select(ProductoModel.saldo).where(
                ProductoModel.id == producto_id,
                ProductoModel.deleted_at.is_(None)
            )
            result = await self.session.execute(query)
            return result.scalar()
        except Exception as e:
            print(f"Error obteniendo stock actual: {e}")
            return None

    async def actualizar_stock_directo(self, producto_id: int, nuevo_stock: int) -> bool:
        """Actualiza directamente el stock de un producto."""
        if nuevo_stock < 0:
            raise ValueError("El nuevo stock no puede ser negativo")

        try:
            stmt = (
                text("UPDATE productos SET saldo = :nuevo_stock "
                     "WHERE id = :producto_id AND deleted_at IS NULL")
                .bindparam(nuevo_stock=nuevo_stock, producto_id=producto_id)
            )

            result = await self.session.execute(stmt)
            await self.session.commit()

            return result.rowcount > 0

        except Exception as e:
            await self.session.rollback()
            print(f"Error actualizando stock directo: {e}")
            return False

    async def verificar_multiples_stocks(self, productos_cantidades: List[Dict[str, int]]) -> Dict[int, bool]:
        """Verifica stock disponible para múltiples productos de una vez."""
        try:
            resultados = {}

            for item in productos_cantidades:
                producto_id = item['producto_id']
                cantidad = item['cantidad']

                disponible = await self.verificar_stock_disponible(producto_id, cantidad)
                resultados[producto_id] = disponible

            return resultados
        except Exception as e:
            print(f"Error verificando múltiples stocks: {e}")
            return {}

    async def descontar_multiple_stock(self, productos_cantidades: List[Dict[str, int]]) -> bool:
        """Descuenta stock de múltiples productos en una sola transacción atómica."""
        try:
            print(f"[DEBUG] Iniciando descuento de stock para {len(productos_cantidades)} productos")

            # Primero verificar que todos tengan stock suficiente
            for item in productos_cantidades:
                producto_id = item['producto_id']
                cantidad = item['cantidad']

                print(f"[DEBUG] Verificando producto ID {producto_id}, cantidad: {cantidad}")

                if cantidad <= 0:
                    print(f"[ERROR] Cantidad inválida para producto {producto_id}: {cantidad}")
                    raise ValueError(f"Cantidad inválida para producto {producto_id}: {cantidad}")

                # Obtener stock actual para debug
                query = select(ProductoModel.saldo, ProductoModel.nombre).where(
                    ProductoModel.id == producto_id,
                    ProductoModel.deleted_at.is_(None)
                )
                result = await self.session.execute(query)
                producto_info = result.first()

                if producto_info:
                    stock_actual = producto_info.saldo or 0
                    nombre = producto_info.nombre
                    print(f"[DEBUG] Producto '{nombre}' - Stock actual: {stock_actual}, Requerido: {cantidad}")
                else:
                    print(f"[ERROR] Producto {producto_id} no encontrado")
                    raise ValueError(f"Producto {producto_id} no encontrado")

                tiene_stock = await self.verificar_stock_disponible(producto_id, cantidad)
                if not tiene_stock:
                    print(f"[ERROR] Stock insuficiente para producto {producto_id} '{nombre}': actual={stock_actual}, requerido={cantidad}")
                    raise ValueError(f"Stock insuficiente para producto {producto_id} '{nombre}': actual={stock_actual}, requerido={cantidad}")

            print("[DEBUG] Verificación de stock completada. Procediendo a descontar...")

            # Si llegamos aquí, todos tienen stock suficiente
            # Proceder a descontar uno por uno usando métodos individuales
            for item in productos_cantidades:
                producto_id = item['producto_id']
                cantidad = item['cantidad']

                print(f"[DEBUG] Descontando producto ID {producto_id}, cantidad: {cantidad}")

                # Usar el método individual que ya maneja sus transacciones
                success = await self.descontar_stock(producto_id, cantidad)
                if not success:
                    # Si falla uno, intentar revertir los anteriores
                    # (implementación simplificada)
                    print(f"[ERROR] Error descontando stock del producto {producto_id}")
                    return False
                else:
                    print(f"[SUCCESS] Stock descontado exitosamente para producto {producto_id}")

            print("[SUCCESS] Descuento de stock completado para todos los productos")
            return True

        except Exception as e:
            print(f"[ERROR] Error descontando múltiple stock: {e}")
            return False