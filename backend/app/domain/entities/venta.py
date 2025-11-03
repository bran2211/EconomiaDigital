from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from enum import Enum


class EstadoVentaEnum(str, Enum):
    CREADO = "creado"
    VALIDADO = "validado"
    AUTORIZADO = "autorizado"
    EN_CAMINO = "en_camino"
    ENTREGADO = "entregado"
    CERRADO = "cerrado"
    ANULADO = "anulado"


class TipoVentaEnum(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"
    TRANSFERENCIA = "transferencia"


class OrigenVentaEnum(str, Enum):
    ONLINE = "ONLINE"
    PRESENCIAL = "PRESENCIAL"
    TELEFONO = "TELEFONO"


@dataclass
class DetalleVenta:
    """
    Entidad de dominio para DetalleVenta.

    Representa el detalle/item de una venta con validaciones de negocio
    específicas para el cálculo de precios, descuentos e impuestos.
    """
    # Campos principales requeridos
    venta_id: int
    producto_id: int
    descripcion_producto: str
    cantidad: Decimal
    precio_unitario: Decimal

    # Campos opcionales con valores por defecto
    id: Optional[int] = None
    porcentaje_descuento: Decimal = Decimal('0.00')
    porcentaje_impuesto: Decimal = Decimal('12.00')

    # Campos calculados automáticamente
    valor_descuento: Decimal = Decimal('0.00')
    subtotal_antes_impuesto: Decimal = Decimal('0.00')
    valor_impuesto: Decimal = Decimal('0.00')
    subtotal_item: Decimal = Decimal('0.00')

    def __post_init__(self):
        """Validaciones y cálculos automáticos después de la inicialización"""
        self._validar_campos_requeridos()
        self._validar_rangos()
        self._calcular_totales()

    def _validar_campos_requeridos(self):
        """Valida que los campos requeridos estén presentes"""
        if not self.descripcion_producto or len(self.descripcion_producto.strip()) < 3:
            raise ValueError("La descripción del producto es requerida y debe tener al menos 3 caracteres")

    def _validar_rangos(self):
        """Valida que los valores estén en rangos permitidos"""
        if self.cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")

        if self.precio_unitario <= 0:
            raise ValueError("El precio unitario debe ser mayor a 0")

        if not (0 <= self.porcentaje_descuento <= 100):
            raise ValueError("El porcentaje de descuento debe estar entre 0 y 100")

        if not (0 <= self.porcentaje_impuesto <= 100):
            raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")

    def _calcular_totales(self):
        """Calcula automáticamente todos los totales del detalle"""
        # Calcular valor del descuento
        self.valor_descuento = (self.precio_unitario * self.cantidad * self.porcentaje_descuento) / Decimal('100')

        # Calcular subtotal antes de impuesto
        self.subtotal_antes_impuesto = (self.precio_unitario * self.cantidad) - self.valor_descuento

        # Calcular valor del impuesto
        self.valor_impuesto = (self.subtotal_antes_impuesto * self.porcentaje_impuesto) / Decimal('100')

        # Calcular subtotal final del item
        self.subtotal_item = self.subtotal_antes_impuesto + self.valor_impuesto

    def actualizar_cantidad(self, nueva_cantidad: Decimal) -> None:
        """Actualiza la cantidad y recalcula totales"""
        if nueva_cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")

        self.cantidad = nueva_cantidad
        self._calcular_totales()

    def actualizar_precio(self, nuevo_precio: Decimal) -> None:
        """Actualiza el precio unitario y recalcula totales"""
        if nuevo_precio <= 0:
            raise ValueError("El precio unitario debe ser mayor a 0")

        self.precio_unitario = nuevo_precio
        self._calcular_totales()

    def aplicar_descuento(self, porcentaje: Decimal) -> None:
        """Aplica un descuento al item y recalcula totales"""
        if not (0 <= porcentaje <= 100):
            raise ValueError("El porcentaje de descuento debe estar entre 0 y 100")

        self.porcentaje_descuento = porcentaje
        self._calcular_totales()

    def actualizar_impuesto(self, porcentaje: Decimal) -> None:
        """Actualiza el porcentaje de impuesto y recalcula totales"""
        if not (0 <= porcentaje <= 100):
            raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")

        self.porcentaje_impuesto = porcentaje
        self._calcular_totales()


@dataclass
class Venta:
    """
    Entidad de dominio para Venta.

    Representa el encabezado de una venta con validaciones de negocio
    específicas para el control de estados, cálculos de totales y
    operaciones de procesamiento de inventario y caja.
    """
    # Campos principales requeridos
    numero_venta: str
    cliente_id: int
    vendedor_id: int
    sucursal_id: int
    caja_id: int
    fecha_venta: datetime

    # Campos opcionales
    id: Optional[int] = None
    pedido_id: Optional[int] = None  # ID del pedido origen (solo para ventas online)

    # Campos de configuración
    estado: EstadoVentaEnum = EstadoVentaEnum.CREADO
    tipo_venta: TipoVentaEnum = TipoVentaEnum.CONTADO
    origen_venta: OrigenVentaEnum = OrigenVentaEnum.PRESENCIAL
    porcentaje_impuesto: Decimal = Decimal('12.00')

    # Campos calculados automáticamente
    subtotal: Decimal = Decimal('0.00')
    total_descuento: Decimal = Decimal('0.00')
    total_impuesto: Decimal = Decimal('0.00')
    total: Decimal = Decimal('0.00')

    # Campos opcionales
    observaciones: Optional[str] = None
    serie_factura: Optional[str] = None
    numero_factura: Optional[str] = None
    uuid_factura: Optional[str] = None
    fecha_autorizacion_sat: Optional[datetime] = None

    # Campos de control de procesamiento
    procesado_inventario: bool = False
    procesado_caja: bool = False

    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None

    # Relación con detalles
    detalles: List[DetalleVenta] = field(default_factory=list)

    def __post_init__(self):
        """Validaciones automáticas después de la inicialización"""
        self._validar_campos_requeridos()
        self._validar_formato_numero_venta()
        self._validar_rangos()

    def _validar_campos_requeridos(self):
        """Valida que los campos requeridos estén presentes"""
        if not self.numero_venta:
            raise ValueError("El número de venta es requerido")

        if self.cliente_id <= 0:
            raise ValueError("El cliente_id debe ser mayor a 0")

        if self.vendedor_id <= 0:
            raise ValueError("El vendedor_id debe ser mayor a 0")

        if self.sucursal_id <= 0:
            raise ValueError("El sucursal_id debe ser mayor a 0")

        if self.caja_id <= 0:
            raise ValueError("El caja_id debe ser mayor a 0")

    def _validar_formato_numero_venta(self):
        """Valida el formato del número de venta: YYYYMM0000000001"""
        import re
        pattern = r'^\d{4}(0[1-9]|1[0-2])\d{10}$'
        if not re.match(pattern, self.numero_venta):
            raise ValueError("El número de venta debe tener formato YYYYMM0000000001")

    def _validar_rangos(self):
        """Valida que los valores estén en rangos permitidos"""
        if not (0 <= self.porcentaje_impuesto <= 100):
            raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")

    def _validar_estado_para_modificacion(self):
        """Valida que el estado permita modificaciones"""
        if self.estado != EstadoVentaEnum.CREADO:
            raise ValueError(f"No se pueden hacer modificaciones en estado {self.estado.value}")

    def _recalcular_totales(self):
        """Recalcula automáticamente todos los totales de la venta"""
        self.subtotal = sum(detalle.subtotal_antes_impuesto for detalle in self.detalles)
        self.total_descuento = sum(detalle.valor_descuento for detalle in self.detalles)
        self.total_impuesto = sum(detalle.valor_impuesto for detalle in self.detalles)
        self.total = sum(detalle.subtotal_item for detalle in self.detalles)

    # Propiedades de negocio
    @property
    def is_deleted(self) -> bool:
        """Verifica si la venta está eliminada (soft delete)"""
        return self.deleted_at is not None

    @property
    def puede_modificar(self) -> bool:
        """Verifica si la venta puede ser modificada"""
        return self.estado == EstadoVentaEnum.CREADO and not self.is_deleted

    @property
    def puede_validar(self) -> bool:
        """Verifica si la venta puede ser validada"""
        return (self.estado == EstadoVentaEnum.CREADO and
                len(self.detalles) > 0 and
                not self.is_deleted)

    @property
    def puede_autorizar(self) -> bool:
        """Verifica si la venta puede ser autorizada"""
        return (self.estado == EstadoVentaEnum.VALIDADO and
                not self.is_deleted)

    @property
    def puede_anular(self) -> bool:
        """Verifica si la venta puede ser anulada"""
        return (self.estado in [EstadoVentaEnum.CREADO, EstadoVentaEnum.VALIDADO, EstadoVentaEnum.AUTORIZADO] and
                not self.is_deleted)

    # Operaciones de gestión de detalles
    def agregar_detalle(self, detalle: DetalleVenta) -> None:
        """Agrega un detalle a la venta y recalcula totales"""
        self._validar_estado_para_modificacion()

        # Establecer la relación
        detalle.venta_id = self.id or 0

        # Heredar el porcentaje de impuesto si el detalle no lo especifica
        if detalle.porcentaje_impuesto == Decimal('12.00'):  # Valor por defecto
            detalle.porcentaje_impuesto = self.porcentaje_impuesto
            detalle._calcular_totales()

        self.detalles.append(detalle)
        self._recalcular_totales()

    def remover_detalle(self, detalle_id: int) -> bool:
        """Remueve un detalle de la venta y recalcula totales"""
        self._validar_estado_para_modificacion()

        for i, detalle in enumerate(self.detalles):
            if detalle.id == detalle_id:
                del self.detalles[i]
                self._recalcular_totales()
                return True
        return False

    def actualizar_detalle(self, detalle_id: int, cantidad: Optional[Decimal] = None,
                          precio: Optional[Decimal] = None, descuento: Optional[Decimal] = None) -> bool:
        """Actualiza un detalle específico y recalcula totales"""
        self._validar_estado_para_modificacion()

        for detalle in self.detalles:
            if detalle.id == detalle_id:
                if cantidad is not None:
                    detalle.actualizar_cantidad(cantidad)
                if precio is not None:
                    detalle.actualizar_precio(precio)
                if descuento is not None:
                    detalle.aplicar_descuento(descuento)

                self._recalcular_totales()
                return True
        return False

    # Operaciones de cambio de estado
    def validar(self, validado_por: Optional[int] = None) -> None:
        """Cambia el estado a VALIDADO"""
        if not self.puede_validar:
            raise ValueError("La venta no puede ser validada en su estado actual")

        if len(self.detalles) == 0:
            raise ValueError("No se puede validar una venta sin detalles")

        self.estado = EstadoVentaEnum.VALIDADO
        self.updated_by = validado_por
        self.updated_at = datetime.now()

    def autorizar(self, autorizado_por: Optional[int] = None) -> None:
        """Cambia el estado a AUTORIZADO"""
        if not self.puede_autorizar:
            raise ValueError("La venta no puede ser autorizada en su estado actual")

        self.estado = EstadoVentaEnum.AUTORIZADO
        self.updated_by = autorizado_por
        self.updated_at = datetime.now()

    def cambiar_a_en_camino(self, actualizado_por: Optional[int] = None) -> None:
        """Cambia el estado a EN_CAMINO"""
        if self.estado != EstadoVentaEnum.AUTORIZADO:
            raise ValueError("Solo las ventas autorizadas pueden pasar a en camino")

        self.estado = EstadoVentaEnum.EN_CAMINO
        self.updated_by = actualizado_por
        self.updated_at = datetime.now()

    def entregar(self, entregado_por: Optional[int] = None) -> None:
        """Cambia el estado a ENTREGADO"""
        if self.estado != EstadoVentaEnum.EN_CAMINO:
            raise ValueError("Solo las ventas en camino pueden ser entregadas")

        self.estado = EstadoVentaEnum.ENTREGADO
        self.updated_by = entregado_por
        self.updated_at = datetime.now()

    def cerrar(self, cerrado_por: Optional[int] = None) -> None:
        """Cambia el estado a CERRADO"""
        if self.estado != EstadoVentaEnum.ENTREGADO:
            raise ValueError("Solo las ventas entregadas pueden ser cerradas")

        self.estado = EstadoVentaEnum.CERRADO
        self.updated_by = cerrado_por
        self.updated_at = datetime.now()

    def anular(self, anulado_por: Optional[int] = None, motivo: Optional[str] = None) -> None:
        """Anula la venta"""
        if not self.puede_anular:
            raise ValueError("La venta no puede ser anulada en su estado actual")

        self.estado = EstadoVentaEnum.ANULADO
        self.updated_by = anulado_por
        self.updated_at = datetime.now()

        if motivo:
            self.observaciones = f"{self.observaciones or ''}\nAnulado: {motivo}".strip()

    # Operaciones de procesamiento
    def marcar_inventario_procesado(self) -> None:
        """Marca el inventario como procesado"""
        if self.estado != EstadoVentaEnum.VALIDADO:
            raise ValueError("Solo se puede procesar inventario en ventas validadas")

        self.procesado_inventario = True

    def marcar_caja_procesada(self) -> None:
        """Marca la caja como procesada"""
        if self.estado != EstadoVentaEnum.AUTORIZADO:
            raise ValueError("Solo se puede procesar caja en ventas autorizadas")

        self.procesado_caja = True

    def reversar_inventario(self) -> None:
        """Revierte el procesamiento de inventario"""
        self.procesado_inventario = False

    def reversar_caja(self) -> None:
        """Revierte el procesamiento de caja"""
        self.procesado_caja = False

    # Factory methods
    @classmethod
    def create_new(
        cls,
        numero_venta: str,
        cliente_id: int,
        vendedor_id: int,
        sucursal_id: int,
        caja_id: int,
        tipo_venta: TipoVentaEnum = TipoVentaEnum.CONTADO,
        origen_venta: OrigenVentaEnum = OrigenVentaEnum.PRESENCIAL,
        porcentaje_impuesto: Decimal = Decimal('12.00'),
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None,
        pedido_id: Optional[int] = None
    ) -> 'Venta':
        """Factory method para crear una nueva venta"""
        return cls(
            id=None,
            numero_venta=numero_venta,
            cliente_id=cliente_id,
            vendedor_id=vendedor_id,
            sucursal_id=sucursal_id,
            caja_id=caja_id,
            fecha_venta=datetime.utcnow(),
            estado=EstadoVentaEnum.CREADO,
            tipo_venta=tipo_venta,
            origen_venta=origen_venta,
            porcentaje_impuesto=porcentaje_impuesto,
            observaciones=observaciones,
            created_by=created_by,
            created_at=datetime.now(),
            pedido_id=pedido_id
        )

    def __str__(self) -> str:
        return f"Venta({self.numero_venta}: {self.estado.value} - Q{self.total})"

    def __repr__(self) -> str:
        return (f"Venta(id={self.id}, numero='{self.numero_venta}', "
                f"estado={self.estado.value}, total={self.total})")