"""
APIs públicas para la tienda - Sin autenticación requerida
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from fastapi.responses import JSONResponse

from app.use_cases.producto_use_cases import ProductoUseCases
from app.use_cases.producto_stock_use_cases import ProductoStockUseCases
from app.use_cases.clase_categoria_use_cases import ClaseCategoriaUseCase
from app.use_cases.tipo_categoria_use_cases import TipoCategoriaUseCase
from app.core.dependencies import (
    get_producto_use_cases,
    get_producto_stock_use_cases,
    get_clase_categoria_repository,
    get_tipo_categoria_repository
)
from app.domain.repositories.clase_categoria_repository import ClaseCategoriaRepository
from app.domain.repositories.tipo_categoria_repository import TipoCategoriaRepository
from app.schemas.producto import ProductoResponse, ProductoDetailResponse, ProductoFilter
from app.schemas.clase_categoria import ClaseCategoriaResponse, ClaseCategoriaListParams
from app.schemas.tipo_categoria import TipoCategoriaResponse


router = APIRouter(prefix="/public", tags=["Catálogo Público"])


def get_clase_categoria_use_case(
    clase_categoria_repository: ClaseCategoriaRepository = Depends(get_clase_categoria_repository),
    tipo_categoria_repository: TipoCategoriaRepository = Depends(get_tipo_categoria_repository),
) -> ClaseCategoriaUseCase:
    return ClaseCategoriaUseCase(clase_categoria_repository, tipo_categoria_repository)


def get_tipo_categoria_use_case(
    tipo_categoria_repository: TipoCategoriaRepository = Depends(get_tipo_categoria_repository),
) -> TipoCategoriaUseCase:
    return TipoCategoriaUseCase(tipo_categoria_repository)


# ========================
# CATÁLOGO DE PRODUCTOS
# ========================

@router.get("/productos",
    response_model=dict,
    summary="Catálogo público de productos",
    description="Obtiene productos disponibles para la tienda pública con stock disponible"
)
async def get_catalogo_productos(
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(24, ge=1, le=100, description="Productos por página"),
    search: Optional[str] = Query(None, description="Término de búsqueda"),
    clase_id: Optional[int] = Query(None, description="Filtrar por clase/categoría"),
    tipo_id: Optional[int] = Query(None, description="Filtrar por tipo"),
    precio_min: Optional[float] = Query(None, ge=0, description="Precio mínimo"),
    precio_max: Optional[float] = Query(None, gt=0, description="Precio máximo"),
    solo_disponibles: bool = Query(True, description="Solo productos con stock disponible"),
    orden: str = Query("nombre", description="Campo de ordenamiento (nombre, precio, fecha)"),
    direccion: str = Query("asc", pattern="^(asc|desc)$", description="Dirección del ordenamiento"),
    producto_use_cases: ProductoUseCases = Depends(get_producto_use_cases),
    stock_use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
):
    """
    Catálogo público de productos para la tienda.

    Solo retorna productos activos y con stock disponible por defecto.
    Incluye información básica sin datos administrativos sensibles.
    """
    try:
        # Crear filtros para productos
        filtros = ProductoFilter(
            search=search,
            clase_id=clase_id,
            tipo_id=tipo_id,
            precio_min=precio_min,
            precio_max=precio_max,
            is_status=True  # Solo productos activos para tienda
        )

        # Obtener productos con filtros
        response = await producto_use_cases.get_productos_paginated(
            page=page,
            limit=limit,
            filtros=filtros
        )

        # Si solo queremos productos disponibles, filtrar por stock
        if solo_disponibles and response.productos:
            productos_con_stock = []
            for producto in response.productos:
                # Usar el campo 'saldo' del producto como stock disponible
                # Este es el mismo campo que se usa para descontar en pedidos
                stock_disponible = producto.saldo if hasattr(producto, 'saldo') else 0

                if stock_disponible and stock_disponible > 0:
                    # Agregar información de stock al producto
                    producto_dict = producto.dict()
                    producto_dict['stock_disponible'] = stock_disponible
                    producto_dict['en_stock'] = True
                    productos_con_stock.append(producto_dict)

            # Actualizar la respuesta
            response_dict = response.dict()
            response_dict['productos'] = productos_con_stock
            response_dict['total'] = len(productos_con_stock)
            return response_dict

        # Si no filtramos por stock, agregar info de stock a todos
        productos_con_info = []
        for producto in response.productos:
            # Usar el campo 'saldo' del producto como stock disponible
            stock_disponible = producto.saldo if hasattr(producto, 'saldo') else 0
            producto_dict = producto.dict()
            producto_dict['stock_disponible'] = stock_disponible
            producto_dict['en_stock'] = stock_disponible > 0
            productos_con_info.append(producto_dict)

        response_dict = response.dict()
        response_dict['productos'] = productos_con_info
        return response_dict

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener catálogo de productos: {str(e)}"
        )


@router.get("/productos/{producto_id}",
    response_model=dict,
    summary="Detalle público de producto",
    description="Obtiene el detalle completo de un producto para la tienda pública"
)
async def get_producto_publico(
    producto_id: int = Path(..., gt=0, description="ID del producto"),
    producto_use_cases: ProductoUseCases = Depends(get_producto_use_cases),
    stock_use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
):
    """
    Detalle completo de un producto para la tienda pública.

    Incluye información de stock, imágenes y especificaciones.
    No incluye datos administrativos sensibles.
    """
    try:
        # Obtener producto completo
        producto = await producto_use_cases.get_producto_by_id(producto_id)

        if not producto:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )

        if not producto.is_status:
            raise HTTPException(
                status_code=404,
                detail="Producto no disponible"
            )

        # Preparar respuesta pública
        producto_dict = producto.dict()

        # Usar el campo 'saldo' del producto como stock disponible
        # Este es el mismo campo que se usa para descontar en pedidos
        stock_disponible = producto.saldo if producto.saldo is not None else 0

        # Agregar información de stock
        producto_dict['stock_disponible'] = stock_disponible
        producto_dict['en_stock'] = stock_disponible > 0

        # Quitar datos administrativos sensibles
        campos_sensibles = [
            'costo_unitario', 'margen_ganancia', 'created_by', 'updated_by',
            'deleted_at', 'deleted_by'
        ]
        for campo in campos_sensibles:
            producto_dict.pop(campo, None)

        return producto_dict

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener producto: {str(e)}"
        )


# ========================
# CATEGORÍAS PÚBLICAS
# ========================

@router.get("/categorias",
    response_model=dict,
    summary="Categorías públicas",
    description="Obtiene las categorías (clases) disponibles para filtros en la tienda"
)
async def get_categorias_publicas(
    solo_con_productos: bool = Query(True, description="Solo categorías que tienen productos"),
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
    producto_use_cases: ProductoUseCases = Depends(get_producto_use_cases)
):
    """
    Categorías disponibles para la tienda pública.

    Incluye conteo de productos por categoría.
    Solo categorías activas y con productos disponibles.
    """
    try:
        # Obtener todas las clases activas
        params = ClaseCategoriaListParams(
            page=1,
            limit=100,  # Obtener todas
            is_active=True,
            include_deleted=False
        )
        clases_response = await clase_use_case.get_clases_categoria_paginated(params)

        categorias_publicas = []

        for clase in clases_response.clases:
            # Si solo queremos categorías con productos, contar productos
            if solo_con_productos:
                # Obtener productos de esta categoría usando filtros
                filtros_productos = ProductoFilter(
                    clase_id=clase.id_clase,
                    is_status=True
                )
                productos_response = await producto_use_cases.get_productos_paginated(
                    page=1,
                    limit=1,  # Solo necesitamos saber si hay productos
                    filtros=filtros_productos
                )

                # Si no hay productos, saltar esta categoría
                if productos_response.total == 0:
                    continue

                categoria_info = {
                    'id': clase.id_clase,
                    'nombre': clase.nombre,
                    'descripcion': clase.descripcion,
                    'total_productos': productos_response.total
                }
            else:
                categoria_info = {
                    'id': clase.id_clase,
                    'nombre': clase.nombre,
                    'descripcion': clase.descripcion
                }

            categorias_publicas.append(categoria_info)

        return {
            'categorias': categorias_publicas,
            'total': len(categorias_publicas)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener categorías: {str(e)}"
        )


@router.get("/categorias/{slug}",
    response_model=dict,
    summary="Categoría por slug",
    description="Obtiene una categoría específica por su slug/nombre"
)
async def get_categoria_por_slug(
    slug: str = Path(..., description="Slug o nombre de la categoría"),
    clase_use_case: ClaseCategoriaUseCase = Depends(get_clase_categoria_use_case),
    producto_use_cases: ProductoUseCases = Depends(get_producto_use_cases)
):
    """
    Obtiene una categoría específica por slug.

    Busca por slug generado (nombre en minúsculas) o por nombre exacto.
    Incluye conteo de productos de la categoría.
    """
    try:
        # Obtener todas las categorías activas
        params = ClaseCategoriaListParams(
            page=1,
            limit=100,
            is_active=True
        )
        clases_response = await clase_use_case.get_clases_categoria_paginated(params)

        # Buscar categoría que coincida con el slug
        categoria_encontrada = None

        for clase in clases_response.clases:
            # Generar slug del nombre para comparar
            nombre_slug = clase.nombre.lower().replace(' ', '-').replace('ñ', 'n')

            # Comparar con slug original, slug generado, o nombre exacto
            if (slug.lower() == nombre_slug or
                slug.lower() == clase.nombre.lower() or
                slug == clase.nombre):
                categoria_encontrada = clase
                break

        if not categoria_encontrada:
            raise HTTPException(
                status_code=404,
                detail=f"Categoría '{slug}' no encontrada"
            )

        # Contar productos de esta categoría
        filtros_productos = ProductoFilter(
            clase_id=categoria_encontrada.id_clase,
            is_status=True
        )
        productos_response = await producto_use_cases.get_productos_paginated(
            page=1,
            limit=1,  # Solo necesitamos el total
            filtros=filtros_productos
        )

        return {
            'id': categoria_encontrada.id_clase,
            'nombre': categoria_encontrada.nombre,
            'descripcion': categoria_encontrada.descripcion,
            'slug': categoria_encontrada.nombre.lower().replace(' ', '-').replace('ñ', 'n'),
            'total_productos': productos_response.total
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener categoría: {str(e)}"
        )


@router.get("/tipos",
    response_model=dict,
    summary="Tipos públicos",
    description="Obtiene los tipos disponibles para filtros en la tienda"
)
async def get_tipos_publicos(
    clase_id: Optional[int] = Query(None, description="Filtrar tipos por clase"),
    solo_con_productos: bool = Query(True, description="Solo tipos que tienen productos"),
    tipo_use_case: TipoCategoriaUseCase = Depends(get_tipo_categoria_use_case),
    producto_use_cases: ProductoUseCases = Depends(get_producto_use_cases)
):
    """
    Tipos disponibles para filtros en la tienda pública.

    Puede filtrar por clase y solo incluir tipos con productos.
    """
    try:
        # Obtener tipos activos
        tipos_response = await tipo_use_case.get_tipos_categoria_paginated(
            page=1,
            limit=100,  # Obtener todos
            clase_id=clase_id,
            solo_activos=True
        )

        tipos_publicos = []

        for tipo in tipos_response.tipos:
            # Si solo queremos tipos con productos, contar productos
            if solo_con_productos:
                productos_response = await producto_use_cases.get_productos_paginated(
                    page=1,
                    limit=1,
                    tipo_id=tipo.id,
                    solo_activos=True
                )

                if productos_response.total == 0:
                    continue

                tipo_info = {
                    'id': tipo.id,
                    'nombre': tipo.nombre,
                    'descripcion': tipo.descripcion,
                    'clase_id': tipo.clase_categoria_id,
                    'total_productos': productos_response.total
                }
            else:
                tipo_info = {
                    'id': tipo.id,
                    'nombre': tipo.nombre,
                    'descripcion': tipo.descripcion,
                    'clase_id': tipo.clase_categoria_id
                }

            tipos_publicos.append(tipo_info)

        return {
            'tipos': tipos_publicos,
            'total': len(tipos_publicos)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener tipos: {str(e)}"
        )


# ========================
# BÚSQUEDA PÚBLICA
# ========================

@router.get("/buscar",
    response_model=dict,
    summary="Búsqueda pública de productos",
    description="Búsqueda rápida de productos para la tienda"
)
async def buscar_productos_publico(
    q: str = Query(..., min_length=2, description="Término de búsqueda"),
    limit: int = Query(10, ge=1, le=50, description="Límite de resultados"),
    producto_use_cases: ProductoUseCases = Depends(get_producto_use_cases),
    stock_use_cases: ProductoStockUseCases = Depends(get_producto_stock_use_cases)
):
    """
    Búsqueda rápida de productos para autocompletado o resultados rápidos.

    Solo productos activos y con stock disponible.
    """
    try:
        # Usar el endpoint principal con búsqueda
        filtros = ProductoFilter(
            search=q,
            is_status=True  # Solo productos activos
        )

        response = await producto_use_cases.get_productos_paginated(
            page=1,
            limit=limit,
            filtros=filtros
        )

        # Agregar información de stock y formatear para búsqueda
        resultados = []
        for producto in response.productos:
            # Usar el campo 'saldo' del producto como stock disponible
            stock_disponible = producto.saldo if hasattr(producto, 'saldo') and producto.saldo is not None else 0

            # Solo incluir productos con stock
            if stock_disponible > 0:
                resultado = {
                    'id': producto.id,
                    'nombre': producto.nombre,
                    'codigo': producto.codigo,
                    'precio_unitario': float(producto.precio_unitario),
                    'stock_disponible': stock_disponible,
                    'imagen_principal': None
                }

                # Agregar imagen principal si existe
                if hasattr(producto, 'imagenes') and producto.imagenes:
                    for imagen in producto.imagenes:
                        if getattr(imagen, 'es_principal', False):
                            resultado['imagen_principal'] = imagen.url
                            break
                    # Si no hay imagen principal, usar la primera
                    if not resultado['imagen_principal'] and producto.imagenes:
                        resultado['imagen_principal'] = producto.imagenes[0].url

                resultados.append(resultado)

        return {
            'resultados': resultados,
            'total': len(resultados),
            'termino_busqueda': q
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error en búsqueda: {str(e)}"
        )