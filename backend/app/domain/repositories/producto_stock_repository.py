from abc import abstractmethod
from typing import Optional, List, Dict, Any
from decimal import Decimal

from app.domain.entities.producto_stock import ProductoStock, MovimientoStock
from app.domain.repositories.base import BaseRepository


class ProductoStockRepository(BaseRepository[ProductoStock]):
    """
    Repositorio interface para el manejo de stock de productos por sucursal.
    
    Extiende BaseRepository y define operaciones específicas para:
    - Gestión de stock por sucursal
    - Transferencias entre sucursales
    - Movimientos de inventario
    - Consultas y reportes de stock
    """
    
    # ========================
    # Operaciones básicas de stock
    # ========================
    
    @abstractmethod
    async def get_by_producto_branch(
        self, 
        producto_id: int, 
        branch_id: int
    ) -> Optional[ProductoStock]:
        """Obtiene el stock de un producto en una sucursal específica"""
        pass

    @abstractmethod
    async def create_or_update_stock(
        self, 
        producto_id: int, 
        branch_id: int, 
        cantidad: int,
        stock_minimo: Optional[int] = None,
        stock_maximo: Optional[int] = None,
        created_by: Optional[int] = None
    ) -> ProductoStock:
        """Crea o actualiza el stock de un producto en una sucursal"""
        pass

    @abstractmethod
    async def get_stock_by_producto(self, producto_id: int) -> List[ProductoStock]:
        """Obtiene el stock de un producto en todas las sucursales"""
        pass

    @abstractmethod
    async def get_stock_by_branch(self, branch_id: int) -> List[ProductoStock]:
        """Obtiene todo el stock de una sucursal"""
        pass

    @abstractmethod
    async def get_stock_total_producto(self, producto_id: int) -> int:
        """Obtiene el stock total de un producto sumando todas las sucursales"""
        pass

    # ========================
    # Operaciones de movimientos
    # ========================

    @abstractmethod
    async def ajustar_stock(
        self,
        producto_id: int,
        branch_id: int,
        nueva_cantidad: int,
        motivo: str,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> ProductoStock:
        """
        Ajusta el stock de un producto en una sucursal a una cantidad específica.
        Registra el movimiento correspondiente.
        """
        pass

    @abstractmethod
    async def incrementar_stock(
        self,
        producto_id: int,
        branch_id: int,
        cantidad: int,
        tipo_movimiento: str = 'ENTRADA',
        motivo: Optional[str] = None,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> ProductoStock:
        """
        Incrementa el stock de un producto en una sucursal.
        Registra el movimiento de entrada.
        """
        pass

    @abstractmethod
    async def decrementar_stock(
        self,
        producto_id: int,
        branch_id: int,
        cantidad: int,
        tipo_movimiento: str = 'SALIDA',
        motivo: Optional[str] = None,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> ProductoStock:
        """
        Decrementa el stock de un producto en una sucursal.
        Registra el movimiento de salida.
        """
        pass

    # ========================
    # Transferencias entre sucursales
    # ========================

    @abstractmethod
    async def transferir_stock(
        self,
        producto_id: int,
        branch_origen_id: int,
        branch_destino_id: int,
        cantidad: int,
        motivo: Optional[str] = None,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> Dict[str, ProductoStock]:
        """
        Transfiere stock de un producto entre sucursales.
        
        Returns:
            Dict con 'origen' y 'destino' conteniendo los ProductoStock actualizados
        """
        pass

    @abstractmethod
    async def puede_transferir(
        self,
        producto_id: int,
        branch_origen_id: int,
        cantidad: int
    ) -> bool:
        """Verifica si se puede realizar una transferencia"""
        pass

    # ========================
    # Consultas de disponibilidad
    # ========================

    @abstractmethod
    async def verificar_disponibilidad(
        self,
        producto_id: int,
        branch_id: int,
        cantidad_requerida: int
    ) -> bool:
        """Verifica si hay suficiente stock disponible"""
        pass

    @abstractmethod
    async def get_productos_sin_stock(
        self,
        branch_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Obtiene productos sin stock (cantidad = 0).
        
        Args:
            branch_id: ID de sucursal específica (opcional)
            page: Número de página
            limit: Elementos por página
        """
        pass

    @abstractmethod
    async def get_productos_stock_bajo(
        self,
        branch_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Obtiene productos con stock por debajo del mínimo.
        
        Args:
            branch_id: ID de sucursal específica (opcional)
            page: Número de página  
            limit: Elementos por página
        """
        pass

    @abstractmethod
    async def get_productos_disponibles(
        self,
        branch_id: int,
        cantidad_minima: int = 1,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene productos disponibles en una sucursal"""
        pass

    # ========================
    # Historial de movimientos
    # ========================

    @abstractmethod
    async def registrar_movimiento(
        self,
        movimiento: MovimientoStock
    ) -> MovimientoStock:
        """Registra un movimiento de stock"""
        pass

    @abstractmethod
    async def get_movimientos_producto(
        self,
        producto_id: int,
        branch_id: Optional[int] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        page: int = 1,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Obtiene el historial de movimientos de un producto"""
        pass

    @abstractmethod
    async def get_movimientos_branch(
        self,
        branch_id: int,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        tipo_movimiento: Optional[str] = None,
        page: int = 1,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Obtiene el historial de movimientos de una sucursal"""
        pass

    # ========================
    # Reportes y estadísticas
    # ========================

    @abstractmethod
    async def get_resumen_stock_producto(self, producto_id: int) -> Dict[str, Any]:
        """
        Obtiene resumen de stock de un producto en todas las sucursales.
        
        Returns:
            Dict con información consolidada del stock
        """
        pass

    @abstractmethod
    async def get_resumen_stock_branch(self, branch_id: int) -> Dict[str, Any]:
        """
        Obtiene resumen de stock de una sucursal.
        
        Returns:
            Dict con estadísticas de inventario de la sucursal
        """
        pass

    @abstractmethod
    async def get_valor_inventario_branch(self, branch_id: int) -> Decimal:
        """Calcula el valor total del inventario en una sucursal"""
        pass

    @abstractmethod
    async def get_productos_mas_movidos(
        self,
        branch_id: Optional[int] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos con más movimientos de stock"""
        pass

    @abstractmethod
    async def get_inventario_para_reporte(
        self,
        sucursal_id: Optional[int] = None,
        tipo_id: Optional[int] = None,
        clase_id: Optional[int] = None,
        stock_minimo: Optional[int] = None,
        stock_maximo: Optional[int] = None,
        solo_stock_bajo: bool = False,
        solo_sin_stock: bool = False,
        estado: Optional[bool] = None,
        busqueda: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Obtiene datos de inventario para reportes con múltiples filtros.

        Args:
            sucursal_id: Filtrar por sucursal específica
            tipo_id: Filtrar por tipo de producto
            clase_id: Filtrar por clase de producto
            stock_minimo: Filtrar por stock mínimo
            stock_maximo: Filtrar por stock máximo
            solo_stock_bajo: Solo productos con stock por debajo del mínimo
            solo_sin_stock: Solo productos sin stock
            estado: Filtrar por estado del producto (activo/inactivo)
            busqueda: Búsqueda por código, nombre, marca o modelo

        Returns:
            Lista de diccionarios con información completa del inventario
        """
        pass

    # ========================
    # Validaciones de integridad
    # ========================

    @abstractmethod
    async def existe_producto(self, producto_id: int) -> bool:
        """Verifica si existe el producto"""
        pass

    @abstractmethod
    async def existe_branch(self, branch_id: int) -> bool:
        """Verifica si existe la sucursal"""
        pass

    @abstractmethod
    async def validar_transferencia(
        self,
        producto_id: int,
        branch_origen_id: int,
        branch_destino_id: int,
        cantidad: int
    ) -> Dict[str, Any]:
        """
        Valida si una transferencia es posible.
        
        Returns:
            Dict con validaciones: es_valida, errores, warnings
        """
        pass