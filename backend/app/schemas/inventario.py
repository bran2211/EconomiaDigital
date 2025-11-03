"""
Schemas para reportes de inventario.
"""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field, validator


class ReporteInventarioFiltros(BaseModel):
    """Filtros para el reporte de inventario"""

    # Filtros de sucursal
    sucursal_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID de sucursal específica"
    )

    # Filtros de categoría
    tipo_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID del tipo de categoría"
    )
    clase_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID de la clase de categoría"
    )

    # Filtros de stock
    stock_minimo: Optional[int] = Field(
        None,
        ge=0,
        description="Mostrar solo productos con stock >= a este valor"
    )
    stock_maximo: Optional[int] = Field(
        None,
        ge=0,
        description="Mostrar solo productos con stock <= a este valor"
    )
    solo_stock_bajo: bool = Field(
        False,
        description="Mostrar solo productos con stock por debajo del mínimo"
    )
    solo_sin_stock: bool = Field(
        False,
        description="Mostrar solo productos sin stock (cantidad = 0)"
    )

    # Filtros de estado
    estado: Optional[bool] = Field(
        None,
        description="Estado del producto (activo/inactivo)"
    )

    # Búsqueda
    busqueda: Optional[str] = Field(
        None,
        max_length=100,
        description="Búsqueda por código, nombre, marca o modelo"
    )

    # Agrupación
    agrupar_por: str = Field(
        "sucursal",
        description="Criterio de agrupación: sucursal, tipo, clase, estado_stock, ninguno",
        pattern="^(sucursal|tipo|clase|estado_stock|ninguno)$"
    )

    # Opciones de visualización
    incluir_valorizado: bool = Field(
        True,
        description="Incluir valores de inventario (precio * cantidad)"
    )

    @validator('stock_maximo')
    def validate_stock_range(cls, v, values):
        """Valida que stock_maximo sea mayor a stock_minimo"""
        if v is not None and 'stock_minimo' in values and values['stock_minimo'] is not None:
            if v < values['stock_minimo']:
                raise ValueError("stock_maximo debe ser mayor o igual a stock_minimo")
        return v

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "sucursal_id": 1,
                "tipo_id": None,
                "clase_id": None,
                "stock_minimo": None,
                "stock_maximo": None,
                "solo_stock_bajo": False,
                "solo_sin_stock": False,
                "estado": True,
                "busqueda": "",
                "agrupar_por": "sucursal",
                "incluir_valorizado": True
            }
        }


class ProductoInventarioItem(BaseModel):
    """Item de producto para el reporte de inventario"""

    producto_id: int
    codigo: str
    nombre: str
    marca: Optional[str]
    modelo: Optional[str]
    tipo_nombre: str
    clase_nombre: str

    # Información de stock
    cantidad: int
    stock_minimo: Optional[int]
    stock_maximo: Optional[int]
    estado_stock: str  # "NORMAL", "BAJO", "SIN_STOCK", "EXCESO"

    # Valorización
    precio_unitario: Decimal
    valor_total: Optional[Decimal] = None

    # Sucursal
    sucursal_id: int
    sucursal_nombre: str

    # Estado
    is_status: bool

    class Config:
        from_attributes = True


class ReporteInventarioEstadisticas(BaseModel):
    """Estadísticas del reporte de inventario"""

    total_productos: int
    total_unidades: int
    valor_total_inventario: Decimal

    # Estadísticas por estado de stock
    productos_sin_stock: int
    productos_stock_bajo: int
    productos_stock_normal: int
    productos_stock_exceso: int

    # Estadísticas por estado
    productos_activos: int
    productos_inactivos: int

    # Fecha de generación
    fecha_generacion: datetime

    class Config:
        from_attributes = True


class ReporteInventarioGrupo(BaseModel):
    """Grupo de productos en el reporte de inventario"""

    nombre_grupo: str
    total_productos: int
    total_unidades: int
    valor_total: Optional[Decimal] = None
    productos: List[ProductoInventarioItem]

    class Config:
        from_attributes = True


class ReporteInventarioResponse(BaseModel):
    """Respuesta completa del reporte de inventario"""

    filtros_aplicados: ReporteInventarioFiltros
    estadisticas: ReporteInventarioEstadisticas
    grupos: List[ReporteInventarioGrupo]

    class Config:
        from_attributes = True


# ========================
# Schemas para movimientos de inventario (kardex)
# ========================

class ReporteMovimientosInventarioFiltros(BaseModel):
    """Filtros para el reporte de movimientos de inventario (kardex)"""

    # Rango de fechas
    fecha_desde: date = Field(
        ...,
        description="Fecha de inicio"
    )
    fecha_hasta: date = Field(
        ...,
        description="Fecha de fin"
    )

    # Filtros específicos
    producto_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID del producto específico"
    )
    sucursal_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID de sucursal (bodega origen/destino)"
    )
    tipo_movimiento: Optional[str] = Field(
        None,
        description="Tipo de movimiento: ENTRADA, SALIDA, AJUSTE, TRANSFERENCIA, VENTA, COMPRA",
        pattern="^(ENTRADA|SALIDA|AJUSTE|TRANSFERENCIA|VENTA|COMPRA)$"
    )
    doc_tipo: Optional[str] = Field(
        None,
        description="Tipo de documento"
    )

    # Búsqueda
    busqueda: Optional[str] = Field(
        None,
        max_length=100,
        description="Búsqueda en doc_ref, observaciones"
    )

    @validator('fecha_hasta')
    def validate_fecha_hasta(cls, v, values):
        """Valida que fecha_hasta sea posterior a fecha_desde"""
        if 'fecha_desde' in values and v < values['fecha_desde']:
            raise ValueError("fecha_hasta debe ser posterior o igual a fecha_desde")
        return v

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "fecha_desde": "2025-01-01",
                "fecha_hasta": "2025-10-11",
                "producto_id": None,
                "sucursal_id": 1,
                "tipo_movimiento": None,
                "doc_tipo": None,
                "busqueda": ""
            }
        }


class MovimientoInventarioItem(BaseModel):
    """Item de movimiento de inventario para reportes"""

    id: int
    fecha: datetime
    producto_codigo: str
    producto_nombre: str
    tipo: str
    doc_tipo: str
    doc_ref: str
    cantidad_in: int
    cantidad_out: int
    cantidad_neta: int
    costo_unitario: Decimal
    valor_total: Decimal
    saldo_anterior: Optional[int]
    saldo_nuevo: Optional[int]
    bodega_origen: Optional[str]
    bodega_destino: Optional[str]
    observaciones: Optional[str]
    usuario_nombre: str

    class Config:
        from_attributes = True


class ReporteMovimientosInventarioEstadisticas(BaseModel):
    """Estadísticas del reporte de movimientos"""

    total_movimientos: int
    total_entradas: int
    total_salidas: int
    total_valor_entradas: Decimal
    total_valor_salidas: Decimal
    fecha_generacion: datetime

    class Config:
        from_attributes = True


class ReporteMovimientosInventarioResponse(BaseModel):
    """Respuesta completa del reporte de movimientos de inventario"""

    filtros_aplicados: ReporteMovimientosInventarioFiltros
    estadisticas: ReporteMovimientosInventarioEstadisticas
    movimientos: List[MovimientoInventarioItem]

    class Config:
        from_attributes = True
