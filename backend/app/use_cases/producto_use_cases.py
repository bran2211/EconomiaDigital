from typing import List, Optional, Dict, Any
from decimal import Decimal
from datetime import datetime

from fastapi import HTTPException, UploadFile

from app.domain.entities.producto import Producto, ProductoImagen
from app.domain.repositories.producto_repository import ProductoRepository
from app.domain.repositories.branch_repository import BranchRepository
from app.domain.repositories.producto_stock_repository import ProductoStockRepository
from app.domain.entities.producto_stock import ProductoStock
from app.infrastructure.s3_storage import get_s3_storage
from app.schemas.producto import (
    ProductoCreate,
    ProductoUpdate, 
    ProductoResponse,
    ProductoDetailResponse,
    ProductoFilter,
    ProductoImagenResponse,
    ProductoListResponse
)


class ProductoUseCases:
    """
    Casos de uso para la gestión de productos.
    
    Esta clase contiene toda la lógica de negocio relacionada con productos,
    siguiendo los principios de Clean Architecture.
    """
    
    def __init__(
        self, 
        producto_repository: ProductoRepository,
        branch_repository: BranchRepository,
        producto_stock_repository: ProductoStockRepository
    ):
        self.producto_repository = producto_repository
        self.branch_repository = branch_repository
        self.producto_stock_repository = producto_stock_repository

    async def create_producto(
        self, 
        producto_data: ProductoCreate,
        imagenes: Optional[List[UploadFile]] = None
    ) -> ProductoDetailResponse:
        """
        Crear un nuevo producto con validaciones de negocio.
        
        Args:
            producto_data: Datos del producto a crear
            imagenes: Lista opcional de archivos de imagen
            
        Returns:
            ProductoDetailResponse: Producto creado con detalles completos
            
        Raises:
            HTTPException: Si hay errores de validación o negocio
        """
        # Validar que el código no exista
        if await self.producto_repository.exists_by_codigo(producto_data.codigo):
            raise HTTPException(
                status_code=400,
                detail=f"Ya existe un producto con código '{producto_data.codigo}'"
            )
        
        # Validar consistencia tipo-clase
        if not await self.producto_repository.validate_tipo_clase_consistency(
            producto_data.tipo_id, 
            producto_data.clase_id
        ):
            raise HTTPException(
                status_code=400,
                detail="La clase especificada no pertenece al tipo seleccionado"
            )
        
        # Crear entidad de producto
        producto_entity = Producto.from_create_data(producto_data)
        
        # Subir imágenes a S3 si existen
        urls_imagenes = []
        if imagenes:
            try:
                urls_imagenes = await get_s3_storage().upload_multiple_files(
                    imagenes, 
                    producto_data.codigo
                )
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error al subir imágenes: {str(e)}"
                )
        
        # Crear producto en la base de datos
        producto_creado = await self.producto_repository.create(producto_entity)
        
        # Crear registros de stock para todas las bodegas
        await self._create_stock_records(producto_creado.id, producto_data.saldo)
        
        # Crear imágenes asociadas si existen URLs
        imagenes_creadas = []
        if urls_imagenes:
            for i, url in enumerate(urls_imagenes):
                imagen_entity = ProductoImagen(
                    producto_id=producto_creado.id,
                    url=url,
                    es_principal=(i == 0),  # Primera imagen es principal
                    orden=i + 1
                )
                imagen_creada = await self.producto_repository.add_imagen(imagen_entity)
                imagenes_creadas.append(imagen_creada)
        
        # Obtener producto completo con relaciones
        producto_completo = await self.producto_repository.get_by_id_with_relations(
            producto_creado.id
        )
        
        if not producto_completo:
            raise HTTPException(
                status_code=500,
                detail="Error al obtener el producto creado"
            )
        
        return ProductoDetailResponse.from_entity(producto_completo)

    async def get_producto_by_id(self, producto_id: int) -> ProductoDetailResponse:
        """
        Obtener producto por ID con validaciones.
        
        Args:
            producto_id: ID del producto
            
        Returns:
            ProductoDetailResponse: Producto con detalles completos
            
        Raises:
            HTTPException: Si el producto no existe
        """
        producto = await self.producto_repository.get_by_id_with_relations(producto_id)
        
        if not producto or producto.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        return ProductoDetailResponse.from_entity(producto)

    async def get_producto_by_codigo(self, codigo: str) -> ProductoDetailResponse:
        """
        Obtener producto por código con validaciones.
        
        Args:
            codigo: Código del producto
            
        Returns:
            ProductoDetailResponse: Producto con detalles completos
            
        Raises:
            HTTPException: Si el producto no existe
        """
        producto = await self.producto_repository.get_by_codigo_with_relations(codigo)
        
        if not producto or producto.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con código '{codigo}' no encontrado"
            )
        
        return ProductoDetailResponse.from_entity(producto)

    async def get_productos_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        filtros: Optional[ProductoFilter] = None
    ) -> ProductoListResponse:
        """
        Obtener productos paginados con filtros.
        
        Args:
            page: Número de página (1-based)
            limit: Elementos por página
            filtros: Filtros opcionales de búsqueda
            
        Returns:
            ProductoListResponse: Lista paginada de productos
        """
        # Validar parámetros de paginación
        if page < 1:
            raise HTTPException(
                status_code=400,
                detail="El número de página debe ser mayor a 0"
            )
        
        if limit < 1 or limit > 100:
            raise HTTPException(
                status_code=400,
                detail="El límite debe estar entre 1 y 100"
            )
        
        # Construir parámetros de filtrado
        filter_params = {}
        if filtros:
            if filtros.tipo_id:
                filter_params['tipo_id'] = filtros.tipo_id
            if filtros.clase_id:
                filter_params['clase_id'] = filtros.clase_id
            if filtros.marca:
                filter_params['marca'] = filtros.marca
            if filtros.modelo:
                filter_params['modelo'] = filtros.modelo
            if filtros.precio_min is not None:
                filter_params['precio_min'] = filtros.precio_min
            if filtros.precio_max is not None:
                filter_params['precio_max'] = filtros.precio_max
            if filtros.saldo_min is not None:
                filter_params['saldo_min'] = filtros.saldo_min
            if filtros.is_status is not None:
                filter_params['is_status'] = filtros.is_status
            if filtros.search:
                filter_params['search'] = filtros.search
        
        # Obtener productos paginados
        result = await self.producto_repository.get_paginated(
            page=page,
            limit=limit,
            **filter_params
        )
        
        productos = result["items"]
        total = result["total"]
        
        # Convertir a DTOs
        productos_response = [
            ProductoResponse.from_entity(p) for p in productos
        ]
        
        return ProductoListResponse(
            productos=productos_response,
            total=total,
            page=page,
            limit=limit,
            pages=result["pages"]
        )

    async def update_producto(
        self, 
        producto_id: int, 
        producto_data: ProductoUpdate
    ) -> ProductoDetailResponse:
        """
        Actualizar producto existente con validaciones.
        
        Args:
            producto_id: ID del producto a actualizar
            producto_data: Datos de actualización
            
        Returns:
            ProductoDetailResponse: Producto actualizado
            
        Raises:
            HTTPException: Si hay errores de validación
        """
        # Verificar que el producto existe
        producto_actual = await self.producto_repository.get_by_id(producto_id)
        
        if not producto_actual or producto_actual.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        # Validar código único si se está cambiando
        nuevo_codigo = getattr(producto_data, 'codigo', None)
        if (nuevo_codigo and nuevo_codigo != producto_actual.codigo):
            if await self.producto_repository.exists_by_codigo(nuevo_codigo):
                raise HTTPException(
                    status_code=400,
                    detail=f"Ya existe otro producto con código '{nuevo_codigo}'"
                )
        
        # Validar consistencia tipo-clase si se están cambiando
        if producto_data.tipo_id or producto_data.clase_id:
            tipo_id = producto_data.tipo_id or producto_actual.tipo_id
            clase_id = producto_data.clase_id or producto_actual.clase_id
            
            if not await self.producto_repository.validate_tipo_clase_consistency(
                tipo_id, clase_id
            ):
                raise HTTPException(
                    status_code=400,
                    detail="La clase especificada no pertenece al tipo seleccionado"
                )
        
        # Actualizar producto
        update_data = producto_data.model_dump(exclude_unset=True)

        producto_actualizado = await self.producto_repository.update_dict(
            producto_id,
            update_data
        )
        
        if not producto_actualizado:
            raise HTTPException(
                status_code=500,
                detail="Error al actualizar el producto"
            )
        
        # Obtener producto completo actualizado
        producto_completo = await self.producto_repository.get_by_id_with_relations(
            producto_id
        )
        
        return ProductoDetailResponse.from_entity(producto_completo)

    async def delete_producto(self, producto_id: int) -> Dict[str, Any]:
        """
        Eliminar producto (soft delete) con validaciones.
        
        Args:
            producto_id: ID del producto a eliminar
            
        Returns:
            Dict con información del resultado
            
        Raises:
            HTTPException: Si el producto no existe
        """
        producto = await self.producto_repository.get_by_id(producto_id)
        
        if not producto or producto.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        # Realizar soft delete
        eliminado = await self.producto_repository.soft_delete(producto_id)
        
        if not eliminado:
            raise HTTPException(
                status_code=500,
                detail="Error al eliminar el producto"
            )
        
        return {
            "mensaje": "Producto eliminado exitosamente",
            "producto_id": producto_id,
            "codigo": producto.codigo,
            "eliminado_en": datetime.utcnow().isoformat()
        }

    async def restore_producto(self, producto_id: int) -> ProductoDetailResponse:
        """
        Restaurar producto eliminado.
        
        Args:
            producto_id: ID del producto a restaurar
            
        Returns:
            ProductoDetailResponse: Producto restaurado
            
        Raises:
            HTTPException: Si el producto no existe o no está eliminado
        """
        producto = await self.producto_repository.get_by_id(producto_id, include_deleted=True)
        
        if not producto:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        if not producto.is_deleted:
            raise HTTPException(
                status_code=400,
                detail="El producto no está eliminado"
            )
        
        # Restaurar producto
        restaurado = await self.producto_repository.restore(producto_id)
        
        if not restaurado:
            raise HTTPException(
                status_code=500,
                detail="Error al restaurar el producto"
            )
        
        # Obtener producto completo restaurado
        producto_completo = await self.producto_repository.get_by_id_with_relations(
            producto_id
        )
        
        return ProductoDetailResponse.from_entity(producto_completo)

    async def toggle_status_producto(
        self, 
        producto_id: int, 
        nuevo_status: bool
    ) -> ProductoDetailResponse:
        """
        Activar/desactivar producto.
        
        Args:
            producto_id: ID del producto
            nuevo_status: True para activar, False para desactivar
            
        Returns:
            ProductoDetailResponse: Producto con nuevo status
            
        Raises:
            HTTPException: Si el producto no existe
        """
        producto = await self.producto_repository.get_by_id(producto_id)
        
        if not producto or producto.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        if producto.is_status == nuevo_status:
            status_text = "activo" if nuevo_status else "inactivo"
            raise HTTPException(
                status_code=400,
                detail=f"El producto ya está {status_text}"
            )
        
        # Actualizar status usando métodos específicos del repositorio
        if nuevo_status:
            success = await self.producto_repository.activate(producto_id)
        else:
            success = await self.producto_repository.deactivate(producto_id)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Error al actualizar el status del producto"
            )
        
        # Obtener producto actualizado
        producto_completo = await self.producto_repository.get_by_id_with_relations(
            producto_id
        )
        
        return ProductoDetailResponse.from_entity(producto_completo)

    async def add_imagenes_producto(
        self,
        producto_id: int,
        imagenes: List[UploadFile]
    ) -> List[ProductoImagenResponse]:
        """
        Agregar nuevas imágenes a un producto existente.
        
        Args:
            producto_id: ID del producto
            imagenes: Lista de archivos de imagen
            
        Returns:
            Lista de imágenes agregadas
            
        Raises:
            HTTPException: Si el producto no existe o hay errores
        """
        # Verificar que el producto existe
        producto = await self.producto_repository.get_by_id(producto_id)
        
        if not producto or producto.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        if not imagenes:
            raise HTTPException(
                status_code=400,
                detail="No se proporcionaron imágenes"
            )
        
        # Subir imágenes a S3
        try:
            urls_imagenes = await get_s3_storage().upload_multiple_files(
                imagenes, 
                producto.codigo
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error al subir imágenes: {str(e)}"
            )
        
        # Obtener el último orden de imagen existente
        imagenes_existentes = await self.producto_repository.get_imagenes_by_producto_id(
            producto_id
        )
        ultimo_orden = max([img.orden for img in imagenes_existentes], default=0)
        
        # Crear imágenes usando el método add_images del repositorio
        imagenes_creadas = await self.producto_repository.add_images(
            producto_id=producto_id,
            urls=urls_imagenes
        )
        
        return [
            ProductoImagenResponse(
                id=img.id,
                producto_id=img.producto_id,
                url=img.url,
                es_principal=img.es_principal,
                orden=img.orden
            ) for img in imagenes_creadas
        ]

    async def remove_imagen_producto(
        self,
        producto_id: int,
        imagen_id: int
    ) -> Dict[str, Any]:
        """
        Eliminar imagen de un producto.
        
        Args:
            producto_id: ID del producto
            imagen_id: ID de la imagen a eliminar
            
        Returns:
            Dict con información del resultado
            
        Raises:
            HTTPException: Si no se encuentra el producto o imagen
        """
        # Verificar que el producto existe
        producto = await self.producto_repository.get_by_id(producto_id)
        
        if not producto or producto.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        # Verificar que la imagen existe y pertenece al producto
        imagen = await self.producto_repository.get_image_by_id(imagen_id)
        
        if not imagen or imagen.producto_id != producto_id:
            raise HTTPException(
                status_code=404,
                detail=f"Imagen con ID {imagen_id} no encontrada para este producto"
            )
        
        # Eliminar imagen de S3
        try:
            await get_s3_storage().delete_file_by_url(imagen.url)
        except Exception as e:
            # Log del error pero continuar con eliminación de BD
            pass
        
        # Eliminar imagen de la base de datos
        eliminada = await self.producto_repository.remove_image(producto_id, imagen_id)
        
        if not eliminada:
            raise HTTPException(
                status_code=500,
                detail="Error al eliminar la imagen"
            )
        
        return {
            "mensaje": "Imagen eliminada exitosamente",
            "imagen_id": imagen_id,
            "url": imagen.url
        }

    async def set_imagen_principal(
        self,
        producto_id: int,
        imagen_id: int
    ) -> ProductoDetailResponse:
        """
        Establecer imagen como principal para un producto.
        
        Args:
            producto_id: ID del producto
            imagen_id: ID de la imagen a establecer como principal
            
        Returns:
            ProductoDetailResponse: Producto actualizado
            
        Raises:
            HTTPException: Si no se encuentra el producto o imagen
        """
        # Verificar que el producto existe
        producto = await self.producto_repository.get_by_id(producto_id)
        
        if not producto or producto.is_deleted:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )
        
        # Verificar que la imagen existe y pertenece al producto
        imagen = await self.producto_repository.get_image_by_id(imagen_id)
        
        if not imagen or imagen.producto_id != producto_id:
            raise HTTPException(
                status_code=404,
                detail=f"Imagen con ID {imagen_id} no encontrada para este producto"
            )
        
        # Establecer como imagen principal
        actualizada = await self.producto_repository.set_main_image(
            producto_id, 
            imagen_id
        )
        
        if not actualizada:
            raise HTTPException(
                status_code=500,
                detail="Error al establecer imagen principal"
            )
        
        # Obtener producto actualizado
        producto_completo = await self.producto_repository.get_by_id_with_relations(
            producto_id
        )
        
        return ProductoDetailResponse.from_entity(producto_completo)

    async def get_productos_by_tipo(self, tipo_id: int) -> List[ProductoResponse]:
        """
        Obtener todos los productos de un tipo específico.
        
        Args:
            tipo_id: ID del tipo de producto
            
        Returns:
            Lista de productos del tipo especificado
        """
        productos = await self.producto_repository.get_by_tipo(tipo_id)
        return [ProductoResponse.from_entity(p) for p in productos]

    async def get_productos_by_clase(self, clase_id: int) -> List[ProductoResponse]:
        """
        Obtener todos los productos de una clase específica.
        
        Args:
            clase_id: ID de la clase de producto
            
        Returns:
            Lista de productos de la clase especificada
        """
        productos = await self.producto_repository.get_by_clase(clase_id)
        return [ProductoResponse.from_entity(p) for p in productos]

    async def search_productos(
        self, 
        search_term: str, 
        limit: int = 20
    ) -> List[ProductoResponse]:
        """
        Buscar productos por término de búsqueda.
        
        Args:
            search_term: Término a buscar
            limit: Límite de resultados
            
        Returns:
            Lista de productos que coinciden con la búsqueda
        """
        if not search_term or len(search_term.strip()) < 2:
            raise HTTPException(
                status_code=400,
                detail="El término de búsqueda debe tener al menos 2 caracteres"
            )
        
        productos = await self.producto_repository.search_productos(
            search_term.strip(), 
            limit
        )
        return [ProductoResponse.from_entity(p) for p in productos]

    async def get_productos_stats(self) -> Dict[str, Any]:
        """
        Obtener estadísticas generales de productos.
        
        Returns:
            Diccionario con estadísticas
        """
        total_productos = await self.producto_repository.count_all()
        productos_activos = await self.producto_repository.count_by_status(True)
        productos_inactivos = await self.producto_repository.count_by_status(False)
        productos_eliminados = await self.producto_repository.count_deleted()
        
        return {
            "total_productos": total_productos,
            "productos_activos": productos_activos,
            "productos_inactivos": productos_inactivos,
            "productos_eliminados": productos_eliminados,
            "porcentaje_activos": (productos_activos / total_productos * 100) if total_productos > 0 else 0
        }

    async def _create_stock_records(self, producto_id: int, saldo: int) -> None:
        """
        Crear registros de stock para todas las bodegas.
        
        - Obtiene todas las bodegas activas
        - Valida que exista al menos una bodega principal
        - Crea registros con stock_minimo=0, stock_maximo=999999
        - Asigna el saldo solo a la bodega principal
        
        Args:
            producto_id: ID del producto creado
            saldo: Cantidad de stock inicial
            
        Raises:
            HTTPException: Si no hay bodega principal
        """
        # Obtener todas las bodegas activas
        branches = await self.branch_repository.get_all(is_active=True)
        
        if not branches:
            raise HTTPException(
                status_code=400,
                detail="No hay bodegas activas disponibles"
            )
        
        # Buscar la bodega principal
        main_branch = None
        for branch in branches:
            if branch.is_main:
                main_branch = branch
                break
        
        if not main_branch:
            raise HTTPException(
                status_code=400,
                detail="Primero deben asignar una bodega principal antes de crear productos"
            )
        
        # Crear registros de stock para todas las bodegas
        for branch in branches:
            cantidad = saldo if branch.id == main_branch.id else 0
            
            stock_record = ProductoStock(
                producto_id=producto_id,
                branch_id=branch.id,
                cantidad=cantidad,
                stock_minimo=0,
                stock_maximo=999999
            )
            
            await self.producto_stock_repository.create(stock_record)

    async def get_productos_en_oferta(
        self,
        page: int = 1,
        limit: int = 20,
        solo_vigentes: bool = True,
        tipo_id: Optional[int] = None,
        clase_id: Optional[int] = None,
        precio_min: Optional[float] = None,
        precio_max: Optional[float] = None
    ) -> ProductoListResponse:
        """
        Obtener productos en oferta con filtros y paginación.

        Args:
            page: Número de página (1-based)
            limit: Elementos por página
            solo_vigentes: Solo ofertas vigentes en la fecha actual
            tipo_id: Filtrar por tipo de producto
            clase_id: Filtrar por clase de producto
            precio_min: Precio mínimo de oferta
            precio_max: Precio máximo de oferta

        Returns:
            ProductoListResponse: Lista paginada de productos en oferta
        """
        from datetime import datetime

        # Validar parámetros
        if page < 1:
            raise HTTPException(status_code=400, detail="La página debe ser mayor a 0")
        if limit < 1 or limit > 100:
            raise HTTPException(status_code=400, detail="El límite debe estar entre 1 y 100")

        # Crear filtros específicos para ofertas
        filtros = {
            'en_oferta': True,
            'tipo_id': tipo_id,
            'clase_id': clase_id,
            'is_status': True  # Solo productos activos
        }

        # Filtros de fecha si solo_vigentes=True
        if solo_vigentes:
            ahora = datetime.now()
            filtros['fecha_oferta_vigente'] = ahora

        # Filtros de precio de oferta
        if precio_min is not None:
            filtros['precio_oferta_min'] = Decimal(str(precio_min))
        if precio_max is not None:
            filtros['precio_oferta_max'] = Decimal(str(precio_max))

        # Obtener productos con ofertas del repositorio
        productos, total = await self.producto_repository.get_productos_en_oferta(
            page=page,
            limit=limit,
            filtros=filtros
        )

        # Convertir a schemas de respuesta usando from_entity
        productos_response = [
            ProductoResponse.from_entity(producto)
            for producto in productos
        ]

        # Calcular metadatos de paginación
        total_pages = (total + limit - 1) // limit
        has_next = page < total_pages
        has_prev = page > 1

        return ProductoListResponse(
            productos=productos_response,
            total=total,
            page=page,
            limit=limit,
            pages=total_pages
        )