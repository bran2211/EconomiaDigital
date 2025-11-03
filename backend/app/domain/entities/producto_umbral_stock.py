from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ProductoUmbralStock:
    """
    Entidad de dominio para umbrales de stock parametrizables por producto.

    Permite configurar alertas personalizadas por producto:
    - Producto A: alertar cuando stock <= 10 unidades (warning)
    - Producto A: alertar cuando stock <= 2 unidades (crítico)
    - Producto B: alertar cuando stock <= 50 unidades (warning)
    - Producto B: alertar cuando stock <= 5 unidades (crítico)

    Características:
    - Evita spam: solo notifica cuando se cruza el umbral (no en cada cambio)
    - Guarda timestamp de última notificación
    - Se puede activar/desactivar el monitoreo por producto
    """
    producto_id: int
    umbral_minimo: int  # Stock mínimo antes de notificar (warning)
    umbral_critico: int  # Stock crítico que requiere acción inmediata
    id: Optional[int] = None
    notificar_al_llegar: bool = True
    ultima_notificacion: Optional[datetime] = None
    activo: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validar que los umbrales sean lógicos"""
        if self.umbral_critico >= self.umbral_minimo:
            raise ValueError(
                f"El umbral crítico ({self.umbral_critico}) debe ser menor "
                f"que el umbral mínimo ({self.umbral_minimo})"
            )
        if self.umbral_minimo <= 0:
            raise ValueError("El umbral mínimo debe ser mayor a 0")
        if self.umbral_critico < 0:
            raise ValueError("El umbral crítico debe ser mayor o igual a 0")

    def debe_notificar_stock_bajo(self, stock_actual: int) -> bool:
        """
        Retorna True si el stock actual está por debajo del umbral mínimo
        y el monitoreo está activo.

        Args:
            stock_actual: Stock actual del producto

        Returns:
            True si debe generar notificación de stock bajo
        """
        return (
            self.activo and
            self.notificar_al_llegar and
            stock_actual <= self.umbral_minimo and
            stock_actual > self.umbral_critico
        )

    def debe_notificar_stock_critico(self, stock_actual: int) -> bool:
        """
        Retorna True si el stock actual está por debajo del umbral crítico
        y el monitoreo está activo.

        Args:
            stock_actual: Stock actual del producto

        Returns:
            True si debe generar notificación de stock crítico
        """
        return (
            self.activo and
            self.notificar_al_llegar and
            stock_actual <= self.umbral_critico
        )

    def actualizar_ultima_notificacion(self) -> None:
        """Actualiza el timestamp de última notificación a la fecha actual"""
        self.ultima_notificacion = datetime.now()

    def activar_monitoreo(self) -> None:
        """Activa el monitoreo de stock para este producto"""
        self.activo = True

    def desactivar_monitoreo(self) -> None:
        """Desactiva el monitoreo de stock para este producto"""
        self.activo = False

    def actualizar_umbrales(self, umbral_minimo: int, umbral_critico: int) -> None:
        """
        Actualiza los umbrales de stock con validación.

        Args:
            umbral_minimo: Nuevo umbral mínimo
            umbral_critico: Nuevo umbral crítico

        Raises:
            ValueError: Si los umbrales no son válidos
        """
        if umbral_critico >= umbral_minimo:
            raise ValueError(
                f"El umbral crítico ({umbral_critico}) debe ser menor "
                f"que el umbral mínimo ({umbral_minimo})"
            )
        if umbral_minimo <= 0:
            raise ValueError("El umbral mínimo debe ser mayor a 0")
        if umbral_critico < 0:
            raise ValueError("El umbral crítico debe ser mayor o igual a 0")

        self.umbral_minimo = umbral_minimo
        self.umbral_critico = umbral_critico

    def __eq__(self, other) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id and self.id is not None

    def __repr__(self) -> str:
        return (
            f"ProductoUmbralStock(id={self.id}, producto_id={self.producto_id}, "
            f"umbral_minimo={self.umbral_minimo}, umbral_critico={self.umbral_critico}, "
            f"activo={self.activo})"
        )
