from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional, List


@dataclass
class CarritoItem:
    """
    Representa un item del carrito temporal.
    """
    id: Optional[int]
    carrito_id: int
    producto_id: int
    nombre_producto: str
    precio_unitario: Decimal
    cantidad: int
    subtotal: Decimal
    # Información adicional del producto para mostrar en frontend
    imagen_url: Optional[str] = None
    codigo_producto: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones y cálculos automáticos"""
        if self.cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        if self.precio_unitario < 0:
            raise ValueError("El precio unitario no puede ser negativo")

        # Calcular subtotal
        self.subtotal = self.precio_unitario * Decimal(str(self.cantidad))


@dataclass
class Carrito:
    """
    Entidad de dominio para Carrito temporal.

    Representa un carrito de compras temporal asociado a un cliente
    que se convertirá en una venta al finalizar la compra.
    """
    id: Optional[int]
    cliente_id: int
    items: List[CarritoItem]
    subtotal: Decimal
    impuestos: Decimal
    descuentos: Decimal
    total: Decimal
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    expires_at: Optional[datetime]

    def __post_init__(self):
        """Validaciones y cálculos automáticos"""
        self._recalcular_totales()

    def _recalcular_totales(self):
        """Recalcula todos los totales del carrito"""
        # Calcular subtotal de todos los items
        self.subtotal = sum(item.subtotal for item in self.items)

        # Por ahora sin impuestos ni descuentos (se pueden agregar luego)
        self.impuestos = Decimal('0.00')
        self.descuentos = Decimal('0.00')

        # Total = subtotal + impuestos - descuentos
        self.total = self.subtotal + self.impuestos - self.descuentos

    def agregar_item(self, producto_id: int, nombre_producto: str, precio_unitario: Decimal,
                    cantidad: int, imagen_url: Optional[str] = None,
                    codigo_producto: Optional[str] = None) -> None:
        """Agrega un item al carrito o actualiza cantidad si ya existe"""

        # Buscar si el producto ya existe en el carrito
        item_existente = None
        for item in self.items:
            if item.producto_id == producto_id:
                item_existente = item
                break

        if item_existente:
            # Actualizar cantidad del item existente
            item_existente.cantidad += cantidad
            item_existente.__post_init__()  # Recalcular subtotal
        else:
            # Crear nuevo item
            nuevo_item = CarritoItem(
                id=None,
                carrito_id=self.id or 0,
                producto_id=producto_id,
                nombre_producto=nombre_producto,
                precio_unitario=precio_unitario,
                cantidad=cantidad,
                subtotal=Decimal('0.00'),  # Se calculará en __post_init__
                imagen_url=imagen_url,
                codigo_producto=codigo_producto
            )
            self.items.append(nuevo_item)

        # Recalcular totales del carrito
        self._recalcular_totales()

    def actualizar_cantidad_item(self, producto_id: int, nueva_cantidad: int) -> bool:
        """Actualiza la cantidad de un item específico"""
        for item in self.items:
            if item.producto_id == producto_id:
                if nueva_cantidad <= 0:
                    # Remover item si cantidad es 0 o menor
                    self.items.remove(item)
                else:
                    item.cantidad = nueva_cantidad
                    item.__post_init__()  # Recalcular subtotal

                self._recalcular_totales()
                return True
        return False

    def remover_item(self, producto_id: int) -> bool:
        """Remueve un item del carrito"""
        for item in self.items:
            if item.producto_id == producto_id:
                self.items.remove(item)
                self._recalcular_totales()
                return True
        return False

    def limpiar(self) -> None:
        """Limpia todos los items del carrito"""
        self.items.clear()
        self._recalcular_totales()

    @property
    def cantidad_total_items(self) -> int:
        """Obtiene la cantidad total de items en el carrito"""
        return sum(item.cantidad for item in self.items)

    def esta_vacio(self) -> bool:
        """Verifica si el carrito está vacío"""
        return len(self.items) == 0

    def validar_para_checkout(self) -> List[str]:
        """Valida que el carrito esté listo para checkout"""
        errores = []

        if self.esta_vacio():
            errores.append("El carrito está vacío")

        if self.total <= 0:
            errores.append("El total del carrito debe ser mayor a 0")

        # Verificar que todos los items tengan datos válidos
        for item in self.items:
            if item.cantidad <= 0:
                errores.append(f"Cantidad inválida para {item.nombre_producto}")
            if item.precio_unitario <= 0:
                errores.append(f"Precio inválido para {item.nombre_producto}")

        return errores

    @classmethod
    def crear_nuevo(cls, cliente_id: int) -> 'Carrito':
        """Factory method para crear un nuevo carrito"""
        from datetime import timedelta

        return cls(
            id=None,
            cliente_id=cliente_id,
            items=[],
            subtotal=Decimal('0.00'),
            impuestos=Decimal('0.00'),
            descuentos=Decimal('0.00'),
            total=Decimal('0.00'),
            created_at=None,
            updated_at=None,
            expires_at=datetime.now() + timedelta(days=7)  # Expira en 7 días
        )