import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_database, get_current_user
from app.core.permissions import require_permission
from app.domain.entities.user import User
from app.schemas.producto_umbral_stock import (
    ProductoUmbralStockCreate,
    ProductoUmbralStockUpdate,
    ProductoUmbralStockOut,
    ProductoUmbralStockListResponse,
    ProductoStockBajoInfo,
    ProductosStockBajoResponse
)
from app.infrastructure.repositories.producto_umbral_stock_repository_impl import ProductoUmbralStockRepositoryImpl
from app.services.stock_monitor_service import run_stock_monitor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/umbrales-stock", tags=["umbrales-stock"])


def get_umbral_repository(db: AsyncSession = Depends(get_database)):
    """Dependency para obtener el repositorio de umbrales de stock"""
    return ProductoUmbralStockRepositoryImpl(db)


@router.get("/", response_model=ProductoUmbralStockListResponse)
@require_permission("umbrales_stock.read", "inventario.manage")
async def get_umbrales_stock(
    solo_activos: bool = Query(True, description="Solo mostrar umbrales activos"),
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository)
):
    """
    Obtener todos los umbrales de stock configurados.

    Requiere permiso: umbrales_stock.read o inventario.manage
    """
    try:
        if solo_activos:
            umbrales = await umbral_repo.get_all_activos()
        else:
            umbrales = await umbral_repo.get_all()

        return ProductoUmbralStockListResponse(
            umbrales=[ProductoUmbralStockOut.model_validate(u) for u in umbrales],
            total=len(umbrales)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener umbrales de stock: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener umbrales de stock")


@router.get("/producto/{producto_id}", response_model=ProductoUmbralStockOut)
@require_permission("umbrales_stock.read", "inventario.manage")
async def get_umbral_por_producto(
    producto_id: int,
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository)
):
    """
    Obtener el umbral de stock configurado para un producto específico.

    Requiere permiso: umbrales_stock.read o inventario.manage
    """
    try:
        umbral = await umbral_repo.get_by_producto(producto_id)

        if not umbral:
            raise HTTPException(
                status_code=404,
                detail=f"No hay umbral configurado para el producto {producto_id}"
            )

        return ProductoUmbralStockOut.model_validate(umbral)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener umbral del producto {producto_id}: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener umbral")


@router.post("/", response_model=ProductoUmbralStockOut)
@require_permission("umbrales_stock.create", "inventario.manage")
async def crear_umbral_stock(
    umbral_data: ProductoUmbralStockCreate,
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Crear un nuevo umbral de stock para un producto.

    Requiere permiso: umbrales_stock.create o inventario.manage
    """
    try:

        # Verificar que no exista ya un umbral ACTIVO para este producto
        umbral_existente = await umbral_repo.get_by_producto(umbral_data.producto_id)
        if umbral_existente and umbral_existente.activo:
            raise HTTPException(
                status_code=400,
                detail=f"Ya existe un umbral activo para el producto {umbral_data.producto_id}. Desactívelo primero o edítelo."
            )

        # Si existe un umbral inactivo, reactivarlo en lugar de crear uno nuevo
        if umbral_existente and not umbral_existente.activo:
            # Actualizar el umbral existente
            umbral_existente.umbral_minimo = umbral_data.umbral_minimo
            umbral_existente.umbral_critico = umbral_data.umbral_critico
            umbral_existente.notificar_al_llegar = umbral_data.notificar_al_llegar
            umbral_existente.activo = umbral_data.activo

            umbral_actualizado = await umbral_repo.update(umbral_existente)
            await db.commit()

            logger.info(
                f"Umbral inactivo reactivado por {current_user.username}: "
                f"producto_id={umbral_data.producto_id}, min={umbral_data.umbral_minimo}, "
                f"crit={umbral_data.umbral_critico}"
            )

            return ProductoUmbralStockOut.model_validate(umbral_actualizado)

        # Importar entidad
        from app.domain.entities.producto_umbral_stock import ProductoUmbralStock

        # Crear entidad
        umbral = ProductoUmbralStock(
            producto_id=umbral_data.producto_id,
            umbral_minimo=umbral_data.umbral_minimo,
            umbral_critico=umbral_data.umbral_critico,
            notificar_al_llegar=umbral_data.notificar_al_llegar,
            activo=umbral_data.activo
        )

        # Crear en DB
        umbral_creado = await umbral_repo.create(umbral)
        await db.commit()

        logger.info(
            f"Umbral de stock creado por {current_user.username}: "
            f"producto_id={umbral_data.producto_id}, min={umbral_data.umbral_minimo}, "
            f"crit={umbral_data.umbral_critico}"
        )

        return ProductoUmbralStockOut.model_validate(umbral_creado)

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error al crear umbral de stock: {e}")
        raise HTTPException(status_code=500, detail="Error al crear umbral de stock")


@router.put("/{umbral_id}", response_model=ProductoUmbralStockOut)
@require_permission("umbrales_stock.update", "inventario.manage")
async def actualizar_umbral_stock(
    umbral_id: int,
    umbral_data: ProductoUmbralStockUpdate,
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Actualizar un umbral de stock existente.

    Requiere permiso: umbrales_stock.update o inventario.manage
    """
    try:

        # Obtener umbral existente
        umbral = await umbral_repo.get_by_id(umbral_id)
        if not umbral:
            raise HTTPException(status_code=404, detail="Umbral no encontrado")

        # Actualizar campos
        update_data = umbral_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(umbral, field, value)

        # Actualizar en DB
        umbral_actualizado = await umbral_repo.update(umbral)
        await db.commit()

        logger.info(f"Umbral {umbral_id} actualizado por {current_user.username}")

        return ProductoUmbralStockOut.model_validate(umbral_actualizado)

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error al actualizar umbral {umbral_id}: {e}")
        raise HTTPException(status_code=500, detail="Error al actualizar umbral")


@router.delete("/{umbral_id}")
@require_permission("umbrales_stock.delete", "inventario.manage")
async def eliminar_umbral_stock(
    umbral_id: int,
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Eliminar un umbral de stock.

    Requiere permiso: umbrales_stock.delete o inventario.manage
    """
    try:

        deleted = await umbral_repo.delete(umbral_id)
        await db.commit()

        if deleted:
            logger.info(f"Umbral {umbral_id} eliminado por {current_user.username}")
            return {"message": "Umbral eliminado exitosamente"}
        else:
            raise HTTPException(status_code=404, detail="Umbral no encontrado")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar umbral {umbral_id}: {e}")
        raise HTTPException(status_code=500, detail="Error al eliminar umbral")


@router.post("/{umbral_id}/activar", response_model=ProductoUmbralStockOut)
@require_permission("umbrales_stock.update", "inventario.manage")
async def activar_umbral(
    umbral_id: int,
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Activar el monitoreo de un umbral.

    Requiere permiso: umbrales_stock.update o inventario.manage
    """
    try:

        umbral = await umbral_repo.activar(umbral_id)
        await db.commit()

        if not umbral:
            raise HTTPException(status_code=404, detail="Umbral no encontrado")

        return ProductoUmbralStockOut.model_validate(umbral)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al activar umbral {umbral_id}: {e}")
        raise HTTPException(status_code=500, detail="Error al activar umbral")


@router.post("/{umbral_id}/desactivar", response_model=ProductoUmbralStockOut)
@require_permission("umbrales_stock.update", "inventario.manage")
async def desactivar_umbral(
    umbral_id: int,
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Desactivar el monitoreo de un umbral.

    Requiere permiso: umbrales_stock.update o inventario.manage
    """
    try:

        umbral = await umbral_repo.desactivar(umbral_id)
        await db.commit()

        if not umbral:
            raise HTTPException(status_code=404, detail="Umbral no encontrado")

        return ProductoUmbralStockOut.model_validate(umbral)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al desactivar umbral {umbral_id}: {e}")
        raise HTTPException(status_code=500, detail="Error al desactivar umbral")


@router.get("/productos-stock-bajo", response_model=ProductosStockBajoResponse)
@require_permission("umbrales_stock.read", "inventario.manage", "stock.read")
async def get_productos_stock_bajo(
    current_user: User = Depends(get_current_user),
    umbral_repo = Depends(get_umbral_repository)
):
    """
    Obtener productos con stock bajo o crítico.

    Retorna productos que tienen stock por debajo de sus umbrales configurados.
    Requiere permiso: umbrales_stock.read, inventario.manage o stock.read
    """
    try:

        # Obtener productos con stock bajo
        productos_bajo = await umbral_repo.get_productos_con_stock_bajo()

        # Obtener productos con stock crítico
        productos_critico = await umbral_repo.get_productos_con_stock_critico()

        # Convertir a DTOs
        productos_info = []

        # Agregar productos con stock crítico
        for p in productos_critico:
            productos_info.append(ProductoStockBajoInfo(
                producto_id=p[0],
                nombre_producto=p[1],
                stock_actual=p[2],
                umbral_minimo=p[3],
                umbral_critico=p[4],
                nivel="critico"
            ))

        # Agregar productos con stock bajo (que no estén ya en crítico)
        productos_critico_ids = {p[0] for p in productos_critico}
        for p in productos_bajo:
            if p[0] not in productos_critico_ids:
                productos_info.append(ProductoStockBajoInfo(
                    producto_id=p[0],
                    nombre_producto=p[1],
                    stock_actual=p[2],
                    umbral_minimo=p[3],
                    umbral_critico=p[4],
                    nivel="bajo"
                ))

        # Ordenar por nivel (crítico primero) y luego por stock actual
        productos_info.sort(key=lambda x: (0 if x.nivel == "critico" else 1, x.stock_actual))

        return ProductosStockBajoResponse(
            productos=productos_info,
            total=len(productos_info),
            stock_bajo=len(productos_bajo) - len(productos_critico),
            stock_critico=len(productos_critico)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener productos con stock bajo: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener productos con stock bajo")


@router.post("/ejecutar-monitoreo")
@require_permission("inventario.manage", "admin.access")
async def ejecutar_monitoreo_stock(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
):
    """
    Ejecutar manualmente el monitoreo de stock.

    Este endpoint ejecuta una revisión inmediata de stock y genera
    notificaciones para productos con stock bajo o crítico.

    Requiere permiso: inventario.manage o admin.access
    """
    try:

        # Ejecutar monitoreo
        stats = await run_stock_monitor(db, cooldown_minutes=60)

        logger.info(f"Monitoreo ejecutado manualmente por {current_user.username}")

        return {
            "message": "Monitoreo de stock ejecutado exitosamente",
            "stats": stats
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al ejecutar monitoreo de stock: {e}")
        raise HTTPException(status_code=500, detail="Error al ejecutar monitoreo de stock")
