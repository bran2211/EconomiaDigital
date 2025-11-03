from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ProductoStock:
    """
    Entidad de dominio para el stock de productos por sucursal.
    
    Permite manejar inventario independiente en cada sucursal,
    con capacidad de transferencias y ajustes de inventario.
    """
    producto_id: int
    branch_id: int
    cantidad: int
    
    # Campos opcionales
    id: Optional[int] = None
    stock_minimo: Optional[int] = None
    stock_maximo: Optional[int] = None
    
    # Metadatos de auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    def __post_init__(self):
        """Validaciones post-inicialización"""
        if self.cantidad < 0:
            raise ValueError("La cantidad no puede ser negativa")
        
        if self.stock_minimo is not None and self.stock_minimo < 0:
            raise ValueError("El stock mínimo no puede ser negativo")
            
        if self.stock_maximo is not None:
            if self.stock_maximo < 0:
                raise ValueError("El stock máximo no puede ser negativo")
            if self.stock_minimo is not None and self.stock_maximo < self.stock_minimo:
                raise ValueError("El stock máximo debe ser mayor al stock mínimo")

    @property
    def tiene_stock_bajo(self) -> bool:
        """Verifica si el stock está por debajo del mínimo"""
        if self.stock_minimo is None:
            return False
        return self.cantidad <= self.stock_minimo

    @property
    def esta_sin_stock(self) -> bool:
        """Verifica si no hay stock disponible"""
        return self.cantidad == 0

    @property
    def tiene_stock_alto(self) -> bool:
        """Verifica si el stock está por encima del máximo"""
        if self.stock_maximo is None:
            return False
        return self.cantidad > self.stock_maximo

    def ajustar_stock(self, nueva_cantidad: int, motivo: str = None) -> None:
        """
        Ajusta el stock a una cantidad específica.
        
        Args:
            nueva_cantidad: Nueva cantidad de stock
            motivo: Motivo del ajuste (opcional)
        """
        if nueva_cantidad < 0:
            raise ValueError("La nueva cantidad no puede ser negativa")
        
        cantidad_anterior = self.cantidad
        self.cantidad = nueva_cantidad
        
        # En un sistema completo, aquí se registraría el movimiento

    def incrementar_stock(self, cantidad: int, motivo: str = None) -> None:
        """
        Incrementa el stock en la cantidad especificada.
        
        Args:
            cantidad: Cantidad a incrementar
            motivo: Motivo del incremento (entrada, transferencia, etc.)
        """
        if cantidad <= 0:
            raise ValueError("La cantidad a incrementar debe ser positiva")
        
        self.cantidad += cantidad

    def decrementar_stock(self, cantidad: int, motivo: str = None) -> None:
        """
        Decrementa el stock en la cantidad especificada.
        
        Args:
            cantidad: Cantidad a decrementar
            motivo: Motivo del decremento (venta, transferencia, etc.)
        """
        if cantidad <= 0:
            raise ValueError("La cantidad a decrementar debe ser positiva")
        
        if cantidad > self.cantidad:
            raise ValueError(
                f"No hay suficiente stock. Disponible: {self.cantidad}, Solicitado: {cantidad}"
            )
        
        self.cantidad -= cantidad

    def puede_reservar(self, cantidad: int) -> bool:
        """
        Verifica si se puede reservar la cantidad solicitada.
        
        Args:
            cantidad: Cantidad a reservar
            
        Returns:
            True si hay suficiente stock disponible
        """
        return cantidad <= self.cantidad

    def __str__(self) -> str:
        return f"ProductoStock(producto_id={self.producto_id}, branch_id={self.branch_id}, cantidad={self.cantidad})"

    def __repr__(self) -> str:
        return (f"ProductoStock(id={self.id}, producto_id={self.producto_id}, "
                f"branch_id={self.branch_id}, cantidad={self.cantidad})")


@dataclass
class MovimientoStock:
    """
    Entidad para registrar movimientos de stock (entradas, salidas, transferencias).
    
    Permite trazabilidad completa de todos los cambios de inventario.
    """
    producto_id: int
    branch_id: int
    tipo_movimiento: str  # 'ENTRADA', 'SALIDA', 'TRANSFERENCIA_OUT', 'TRANSFERENCIA_IN', 'AJUSTE'
    cantidad: int
    cantidad_anterior: int
    cantidad_nueva: int
    
    # Campos opcionales
    id: Optional[int] = None
    motivo: Optional[str] = None
    referencia: Optional[str] = None  # Número de factura, orden de compra, etc.
    branch_destino_id: Optional[int] = None  # Para transferencias
    observaciones: Optional[str] = None
    
    # Metadatos de auditoría
    created_at: Optional[datetime] = None
    created_by: Optional[int] = None

    def __post_init__(self):
        """Validaciones post-inicialización"""
        tipos_validos = {
            'ENTRADA', 'SALIDA', 'TRANSFERENCIA_OUT', 
            'TRANSFERENCIA_IN', 'AJUSTE', 'DEVOLUCION'
        }
        
        if self.tipo_movimiento not in tipos_validos:
            raise ValueError(f"Tipo de movimiento inválido: {self.tipo_movimiento}")
        
        if self.cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a cero")
        
        # Validar transferencias
        if self.tipo_movimiento in ('TRANSFERENCIA_OUT', 'TRANSFERENCIA_IN'):
            if self.branch_destino_id is None:
                raise ValueError("Las transferencias requieren sucursal destino")
            if self.branch_destino_id == self.branch_id:
                raise ValueError("No se puede transferir a la misma sucursal")

    @property
    def es_entrada(self) -> bool:
        """Verifica si el movimiento incrementa el stock"""
        return self.tipo_movimiento in ('ENTRADA', 'TRANSFERENCIA_IN', 'DEVOLUCION')

    @property
    def es_salida(self) -> bool:
        """Verifica si el movimiento decrementa el stock"""
        return self.tipo_movimiento in ('SALIDA', 'TRANSFERENCIA_OUT')

    @property
    def es_transferencia(self) -> bool:
        """Verifica si el movimiento es una transferencia"""
        return self.tipo_movimiento in ('TRANSFERENCIA_OUT', 'TRANSFERENCIA_IN')

    def __str__(self) -> str:
        return (f"MovimientoStock({self.tipo_movimiento}: {self.cantidad} "
                f"del producto {self.producto_id} en sucursal {self.branch_id})")