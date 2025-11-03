"""
API endpoints para reportes en PDF.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import date
from pydantic import BaseModel, Field
import io

from app.core.database import get_database
from app.core.dependencies import get_current_user, require_permission
from app.domain.entities.user import User
from app.infrastructure.repositories.cliente_repository_impl import ClienteRepositoryImpl
from app.infrastructure.repositories.venta_repository_impl import VentaRepositoryImpl
from app.infrastructure.repositories.branch_repository_impl import BranchRepositoryImpl
from app.infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from app.infrastructure.services.pdf_service import PDFService
from app.use_cases.configuracion_use_cases import ConfiguracionUseCases
from app.use_cases.reporte_use_cases import ReporteClientesUseCases, ReporteVentasUseCases
from app.schemas.cliente import (
    ReporteClientesFiltros,
    ReporteClientesResponse
)
from app.schemas.venta import (
    ReporteVentasFiltros,
    ReporteVentasResponse
)
from app.schemas.caja import (
    ReporteCajasFiltros,
    ReporteCajasResponse
)
from app.schemas.inventario import (
    ReporteInventarioFiltros,
    ReporteInventarioResponse
)
from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl


router = APIRouter(prefix="/reportes", tags=["reportes"])


# ============================================
# Schemas para productos más vendidos
# ============================================

class ProductosMasVendidosFiltros(BaseModel):
    """Filtros para el reporte de productos más vendidos"""
    fecha_desde: date = Field(..., description="Fecha de inicio")
    fecha_hasta: date = Field(..., description="Fecha de fin")
    sucursal_id: Optional[int] = Field(None, description="ID de sucursal")
    origen_venta: Optional[str] = Field(None, description="Origen de venta (ONLINE, TIENDA, etc.)")
    limit: int = Field(10, ge=1, le=50, description="Límite de productos a retornar")


class ProductoMasVendidoResponse(BaseModel):
    """Respuesta de producto más vendido"""
    producto_id: int
    descripcion_producto: str
    cantidad_vendida: float
    monto_total: float
    numero_ventas: int

    class Config:
        from_attributes = True


@router.post("/clientes", response_model=ReporteClientesResponse)
async def generar_reporte_clientes(
    filtros: ReporteClientesFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el reporte de clientes con los filtros especificados.
    Retorna los datos estructurados para visualización o procesamiento.
    """
    # Inicializar repositorios y servicios
    cliente_repo = ClienteRepositoryImpl(db)
    branch_repo = BranchRepositoryImpl(db)
    user_repo = UserRepositoryImpl(db)
    pdf_service = PDFService()
    config_repo = ConfiguracionRepositoryImpl(db)
    config_use_cases = ConfiguracionUseCases(config_repo)

    # Inicializar use cases
    reporte_use_cases = ReporteClientesUseCases(
        cliente_repo=cliente_repo,
        branch_repo=branch_repo,
        user_repo=user_repo,
        pdf_service=pdf_service,
        config_use_cases=config_use_cases
    )

    # Generar reporte
    reporte = await reporte_use_cases.generar_reporte_clientes(
        filtros=filtros,
        usuario_id=current_user.id
    )

    return reporte


@router.post("/clientes/pdf")
async def generar_pdf_reporte_clientes(
    filtros: ReporteClientesFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el PDF del reporte de clientes.
    Retorna el archivo PDF para descarga.
    """
    try:
        # Inicializar repositorios y servicios
        cliente_repo = ClienteRepositoryImpl(db)
        branch_repo = BranchRepositoryImpl(db)
        user_repo = UserRepositoryImpl(db)
        pdf_service = PDFService()
        config_repo = ConfiguracionRepositoryImpl(db)
        config_use_cases = ConfiguracionUseCases(config_repo)

        # Inicializar use cases
        reporte_use_cases = ReporteClientesUseCases(
            cliente_repo=cliente_repo,
            branch_repo=branch_repo,
            user_repo=user_repo,
            pdf_service=pdf_service,
            config_use_cases=config_use_cases
        )

        # Generar PDF
        pdf_bytes = await reporte_use_cases.generar_pdf_reporte_clientes(
            filtros=filtros,
            usuario_id=current_user.id
        )

        # Retornar como respuesta streaming
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=reporte_clientes.pdf"
            }
        )
    except Exception as e:
        import traceback
        print(f"Error generando PDF: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error al generar PDF: {str(e)}")


@router.post("/ventas", response_model=ReporteVentasResponse)
async def generar_reporte_ventas(
    filtros: ReporteVentasFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el reporte de ventas con los filtros especificados.
    Retorna los datos estructurados para visualización o procesamiento.
    """
    # Inicializar repositorios y servicios
    venta_repo = VentaRepositoryImpl(db)
    branch_repo = BranchRepositoryImpl(db)
    user_repo = UserRepositoryImpl(db)
    pdf_service = PDFService()
    config_repo = ConfiguracionRepositoryImpl(db)
    config_use_cases = ConfiguracionUseCases(config_repo)

    # Inicializar use cases
    reporte_use_cases = ReporteVentasUseCases(
        venta_repo=venta_repo,
        branch_repo=branch_repo,
        user_repo=user_repo,
        pdf_service=pdf_service,
        config_use_cases=config_use_cases
    )

    # Generar reporte
    reporte = await reporte_use_cases.generar_reporte_ventas(
        filtros=filtros,
        usuario_id=current_user.id
    )

    return reporte


@router.post("/ventas/pdf")
async def generar_pdf_reporte_ventas(
    filtros: ReporteVentasFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el PDF del reporte de ventas.
    Retorna el archivo PDF para descarga.
    """
    try:
        # Inicializar repositorios y servicios
        venta_repo = VentaRepositoryImpl(db)
        branch_repo = BranchRepositoryImpl(db)
        user_repo = UserRepositoryImpl(db)
        pdf_service = PDFService()
        config_repo = ConfiguracionRepositoryImpl(db)
        config_use_cases = ConfiguracionUseCases(config_repo)

        # Inicializar use cases
        reporte_use_cases = ReporteVentasUseCases(
            venta_repo=venta_repo,
            branch_repo=branch_repo,
            user_repo=user_repo,
            pdf_service=pdf_service,
            config_use_cases=config_use_cases
        )

        # Generar PDF
        pdf_bytes = await reporte_use_cases.generar_pdf_reporte_ventas(
            filtros=filtros,
            usuario_id=current_user.id
        )

        # Retornar como respuesta streaming
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=reporte_ventas.pdf"
            }
        )
    except Exception as e:
        import traceback
        print(f"Error generando PDF: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error al generar PDF: {str(e)}")


@router.post("/productos-mas-vendidos", response_model=List[ProductoMasVendidoResponse])
async def generar_reporte_productos_mas_vendidos(
    filtros: ProductosMasVendidosFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el reporte de productos más vendidos con los filtros especificados.
    Retorna una lista de productos ordenados por cantidad vendida.
    """
    try:
        # Inicializar repositorio
        from app.infrastructure.repositories.venta_repository_impl import DetalleVentaRepositoryImpl
        detalle_venta_repo = DetalleVentaRepositoryImpl(db)

        # Obtener productos más vendidos
        productos = await detalle_venta_repo.get_productos_mas_vendidos(
            fecha_desde=filtros.fecha_desde,
            fecha_hasta=filtros.fecha_hasta,
            sucursal_id=filtros.sucursal_id,
            origen_venta=filtros.origen_venta,
            limit=filtros.limit
        )

        # Convertir a respuesta
        return [ProductoMasVendidoResponse(**producto) for producto in productos]

    except Exception as e:
        import traceback
        print(f"Error generando reporte de productos: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error al generar reporte: {str(e)}")


# ============================================
# Reporte de Cajas
# ============================================

@router.post("/cajas", response_model=ReporteCajasResponse)
async def generar_reporte_cajas(
    filtros: ReporteCajasFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el reporte de cajas con los filtros especificados.
    Retorna los datos estructurados del reporte de movimientos de caja.
    """
    try:
        from app.infrastructure.repositories.caja_repository_impl import CajaRepositoryImpl

        # Inicializar repositorio
        caja_repo = CajaRepositoryImpl(db)

        # Generar reporte
        reporte = await caja_repo.generar_reporte_cajas(
            fecha_desde=filtros.fecha_desde,
            fecha_hasta=filtros.fecha_hasta,
            sucursal_id=filtros.sucursal_id,
            caja_id=filtros.caja_id,
            tipo_movimiento=filtros.tipo_movimiento,
            origen=filtros.origen,
            incluir_movimientos=filtros.incluir_movimientos
        )

        return reporte

    except Exception as e:
        import traceback
        print(f"Error generando reporte de cajas: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error al generar reporte: {str(e)}")


@router.post("/cajas/pdf")
async def generar_pdf_reporte_cajas(
    filtros: ReporteCajasFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el PDF del reporte de cajas.
    Retorna el archivo PDF para descarga.
    """
    try:
        from app.infrastructure.repositories.caja_repository_impl import CajaRepositoryImpl

        # Inicializar repositorios y servicios
        caja_repo = CajaRepositoryImpl(db)
        pdf_service = PDFService()
        config_repo = ConfiguracionRepositoryImpl(db)
        config_use_cases = ConfiguracionUseCases(config_repo)

        # Obtener configuración
        config = await config_use_cases.get_configuracion()

        # Generar reporte de datos
        reporte = await caja_repo.generar_reporte_cajas(
            fecha_desde=filtros.fecha_desde,
            fecha_hasta=filtros.fecha_hasta,
            sucursal_id=filtros.sucursal_id,
            caja_id=filtros.caja_id,
            tipo_movimiento=filtros.tipo_movimiento,
            origen=filtros.origen,
            incluir_movimientos=True  # Siempre incluir para PDF
        )

        # Generar PDF
        pdf_bytes = await pdf_service.generar_reporte_cajas_pdf(
            reporte_data=reporte,
            filtros=filtros,
            config=config
        )

        # Retornar como respuesta streaming
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=reporte_cajas_{filtros.fecha_desde}_{filtros.fecha_hasta}.pdf"
            }
        )

    except Exception as e:
        import traceback
        print(f"Error generando PDF de cajas: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error al generar PDF: {str(e)}")


# ============================================
# Reporte de Inventarios
# ============================================

@router.post("/inventario", response_model=ReporteInventarioResponse)
async def generar_reporte_inventario(
    filtros: ReporteInventarioFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el reporte de inventario con los filtros especificados.
    Retorna los datos estructurados del reporte de productos en stock.
    """
    try:
        from app.infrastructure.repositories.producto_stock_repository_impl import ProductoStockRepositoryImpl
        from app.use_cases.reporte_use_cases import ReporteInventarioUseCases

        # Inicializar repositorios y servicios
        producto_stock_repo = ProductoStockRepositoryImpl(db)
        branch_repo = BranchRepositoryImpl(db)
        user_repo = UserRepositoryImpl(db)
        pdf_service = PDFService()
        config_repo = ConfiguracionRepositoryImpl(db)
        config_use_cases = ConfiguracionUseCases(config_repo)

        # Inicializar use cases
        reporte_use_cases = ReporteInventarioUseCases(
            producto_stock_repo=producto_stock_repo,
            branch_repo=branch_repo,
            user_repo=user_repo,
            pdf_service=pdf_service,
            config_use_cases=config_use_cases
        )

        # Generar reporte
        reporte = await reporte_use_cases.generar_reporte_inventario(
            filtros=filtros,
            usuario_id=current_user.id
        )

        return reporte

    except Exception as e:
        import traceback
        print(f"Error generando reporte de inventario: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error al generar reporte: {str(e)}")


@router.post("/inventario/pdf")
async def generar_pdf_reporte_inventario(
    filtros: ReporteInventarioFiltros,
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    """
    Genera el PDF del reporte de inventario.
    Retorna el archivo PDF para descarga.
    """
    try:
        from app.infrastructure.repositories.producto_stock_repository_impl import ProductoStockRepositoryImpl
        from app.use_cases.reporte_use_cases import ReporteInventarioUseCases

        # Inicializar repositorios y servicios
        producto_stock_repo = ProductoStockRepositoryImpl(db)
        branch_repo = BranchRepositoryImpl(db)
        user_repo = UserRepositoryImpl(db)
        pdf_service = PDFService()
        config_repo = ConfiguracionRepositoryImpl(db)
        config_use_cases = ConfiguracionUseCases(config_repo)

        # Inicializar use cases
        reporte_use_cases = ReporteInventarioUseCases(
            producto_stock_repo=producto_stock_repo,
            branch_repo=branch_repo,
            user_repo=user_repo,
            pdf_service=pdf_service,
            config_use_cases=config_use_cases
        )

        # Generar PDF
        pdf_bytes = await reporte_use_cases.generar_pdf_reporte_inventario(
            filtros=filtros,
            usuario_id=current_user.id
        )

        # Retornar como respuesta streaming
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=reporte_inventario.pdf"
            }
        )

    except Exception as e:
        import traceback
        print(f"Error generando PDF de inventario: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error al generar PDF: {str(e)}")
