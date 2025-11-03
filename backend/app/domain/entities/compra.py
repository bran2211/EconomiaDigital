from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from enum import Enum


class EstadoCompraEnum(str, Enum):
    CREADO = "creado"
    VALIDADO = "validado"
    AUTORIZADO = "autorizado"
    RECIBIDO = "recibido"
    CERRADO = "cerrado"
    ANULADO = "anulado"


class TipoCompraEnum(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"
    TRANSFERENCIA = "transferencia"


@dataclass
class DetalleCompra:
    """
    Entidad de dominio para DetalleCompra.

    Representa el detalle/item de una compra con validaciones de negocio
    específicas para el cálculo de costos, descuentos e impuestos.
    """
    # Campos principales requeridos
    compra_id: int
    producto_id: int
    descripcion_producto: str
    cantidad: Decimal
    costo_unitario: Decimal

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

        if self.costo_unitario <= 0:
            raise ValueError("El costo unitario debe ser mayor a 0")

        if not (0 <= self.porcentaje_descuento <= 100):
            raise ValueError("El porcentaje de descuento debe estar entre 0 y 100")

        if not (0 <= self.porcentaje_impuesto <= 100):
            raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")

    def _calcular_totales(self):
        """Calcula automáticamente todos los totales del detalle"""
        # Calcular valor del descuento
        self.valor_descuento = (self.costo_unitario * self.cantidad * self.porcentaje_descuento) / Decimal('100')

        # Calcular subtotal antes de impuesto
        self.subtotal_antes_impuesto = (self.costo_unitario * self.cantidad) - self.valor_descuento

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

    def actualizar_costo(self, nuevo_costo: Decimal) -> None:
        """Actualiza el costo unitario y recalcula totales"""
        if nuevo_costo <= 0:
            raise ValueError("El costo unitario debe ser mayor a 0")

        self.costo_unitario = nuevo_costo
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
class Compra:
    """
    Entidad de dominio para Compra.

    Representa el encabezado de una compra con validaciones de negocio
    específicas para el control de estados, cálculos de totales y
    operaciones de procesamiento de inventario y caja.
    """
    # Campos principales requeridos
    numero_compra: str
    proveedor_id: int
    comprador_id: int  # Usuario que realiza la compra
    sucursal_id: int
    caja_id: int
    fecha_compra: datetime

    # Campos opcionales
    id: Optional[int] = None

    # Campos de configuración
    estado: EstadoCompraEnum = EstadoCompraEnum.CREADO
    tipo_compra: TipoCompraEnum = TipoCompraEnum.CONTADO
    porcentaje_impuesto: Decimal = Decimal('12.00')

    # Campos calculados automáticamente
    subtotal: Decimal = Decimal('0.00')
    total_descuento: Decimal = Decimal('0.00')
    total_impuesto: Decimal = Decimal('0.00')
    total: Decimal = Decimal('0.00')

    # Campos opcionales
    observaciones: Optional[str] = None
    numero_factura_proveedor: Optional[str] = None
    fecha_vencimiento: Optional[datetime] = None  # Para compras a crédito

    # Campos de facturación electrónica (FEL)
    serie_factura: Optional[str] = None  # Serie de la factura
    numero_factura: Optional[str] = None  # Número de factura
    uuid_factura: Optional[str] = None  # UUID de factura electrónica SAT
    fecha_autorizacion_sat: Optional[datetime] = None  # Fecha de autorización SAT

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
    detalles: List[DetalleCompra] = field(default_factory=list)

    def __post_init__(self):
        """Validaciones automáticas después de la inicialización"""
        self._validar_campos_requeridos()
        self._validar_formato_numero_compra()
        self._validar_rangos()

    def _validar_campos_requeridos(self):
        """Valida que los campos requeridos estén presentes"""
        if not self.numero_compra:
            raise ValueError("El número de compra es requerido")

        if self.proveedor_id <= 0:
            raise ValueError("El proveedor_id debe ser mayor a 0")

        if self.comprador_id <= 0:
            raise ValueError("El comprador_id debe ser mayor a 0")

        if self.sucursal_id <= 0:
            raise ValueError("El sucursal_id debe ser mayor a 0")

        if self.caja_id <= 0:
            raise ValueError("El caja_id debe ser mayor a 0")

    def _validar_formato_numero_compra(self):
        """Valida el formato del número de compra: YYYYMM0000000001"""
        import re
        pattern = r'^\d{4}(0[1-9]|1[0-2])\d{10}$'
        if not re.match(pattern, self.numero_compra):
            raise ValueError("El número de compra debe tener formato YYYYMM0000000001")

    def _validar_rangos(self):
        """Valida que los valores estén en rangos permitidos"""
        if not (0 <= self.porcentaje_impuesto <= 100):
            raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")

    def _validar_estado_para_modificacion(self):
        """Valida que el estado permita modificaciones"""
        if self.estado != EstadoCompraEnum.CREADO:
            raise ValueError(f"No se pueden hacer modificaciones en estado {self.estado.value}")

    def _recalcular_totales(self):
        """Recalcula automáticamente todos los totales de la compra"""
        self.subtotal = sum(detalle.subtotal_antes_impuesto for detalle in self.detalles)
        self.total_descuento = sum(detalle.valor_descuento for detalle in self.detalles)
        self.total_impuesto = sum(detalle.valor_impuesto for detalle in self.detalles)
        self.total = sum(detalle.subtotal_item for detalle in self.detalles)

    # Propiedades de negocio
    @property
    def is_deleted(self) -> bool:
        """Verifica si la compra está eliminada (soft delete)"""
        return self.deleted_at is not None

    @property
    def puede_modificar(self) -> bool:
        """Verifica si la compra puede ser modificada"""
        return self.estado == EstadoCompraEnum.CREADO and not self.is_deleted

    @property
    def puede_validar(self) -> bool:
        """Verifica si la compra puede ser validada"""
        return (self.estado == EstadoCompraEnum.CREADO and
                len(self.detalles) > 0 and
                not self.is_deleted)

    @property
    def puede_autorizar(self) -> bool:
        """Verifica si la compra puede ser autorizada"""
        return (self.estado == EstadoCompraEnum.VALIDADO and
                not self.is_deleted)

    @property
    def puede_anular(self) -> bool:
        """Verifica si la compra puede ser anulada"""
        return (self.estado in [EstadoCompraEnum.CREADO, EstadoCompraEnum.VALIDADO, EstadoCompraEnum.AUTORIZADO] and
                not self.is_deleted)

    # Operaciones de gestión de detalles
    def agregar_detalle(self, detalle: DetalleCompra) -> None:
        """Agrega un detalle a la compra y recalcula totales"""
        self._validar_estado_para_modificacion()

        # Establecer la relación
        detalle.compra_id = self.id or 0

        # Heredar el porcentaje de impuesto si el detalle no lo especifica
        if detalle.porcentaje_impuesto == Decimal('12.00'):  # Valor por defecto
            detalle.porcentaje_impuesto = self.porcentaje_impuesto
            detalle._calcular_totales()

        self.detalles.append(detalle)
        self._recalcular_totales()

    def remover_detalle(self, detalle_id: int) -> bool:
        """Remueve un detalle de la compra y recalcula totales"""
        self._validar_estado_para_modificacion()

        for i, detalle in enumerate(self.detalles):
            if detalle.id == detalle_id:
                del self.detalles[i]
                self._recalcular_totales()
                return True
        return False

    def actualizar_detalle(self, detalle_id: int, cantidad: Optional[Decimal] = None,
                          costo: Optional[Decimal] = None, descuento: Optional[Decimal] = None) -> bool:
        """Actualiza un detalle específico y recalcula totales"""
        self._validar_estado_para_modificacion()

        for detalle in self.detalles:
            if detalle.id == detalle_id:
                if cantidad is not None:
                    detalle.actualizar_cantidad(cantidad)
                if costo is not None:
                    detalle.actualizar_costo(costo)
                if descuento is not None:
                    detalle.aplicar_descuento(descuento)

                self._recalcular_totales()
                return True
        return False

    # Operaciones de cambio de estado
    def validar(self, validado_por: Optional[int] = None) -> None:
        """Cambia el estado a VALIDADO"""
        if not self.puede_validar:
            raise ValueError("La compra no puede ser validada en su estado actual")

        if len(self.detalles) == 0:
            raise ValueError("No se puede validar una compra sin detalles")

        self.estado = EstadoCompraEnum.VALIDADO
        self.updated_by = validado_por
        self.updated_at = datetime.now()

    def autorizar(self, autorizado_por: Optional[int] = None) -> None:
        """Cambia el estado a AUTORIZADO"""
        if not self.puede_autorizar:
            raise ValueError("La compra no puede ser autorizada en su estado actual")

        self.estado = EstadoCompraEnum.AUTORIZADO
        self.updated_by = autorizado_por
        self.updated_at = datetime.now()

    def marcar_como_recibido(self, recibido_por: Optional[int] = None) -> None:
        """Cambia el estado a RECIBIDO"""
        if self.estado != EstadoCompraEnum.AUTORIZADO:
            raise ValueError("Solo las compras autorizadas pueden marcarse como recibidas")

        self.estado = EstadoCompraEnum.RECIBIDO
        self.updated_by = recibido_por
        self.updated_at = datetime.now()

    def cerrar(self, cerrado_por: Optional[int] = None) -> None:
        """Cambia el estado a CERRADO"""
        if self.estado != EstadoCompraEnum.RECIBIDO:
            raise ValueError("Solo las compras recibidas pueden ser cerradas")

        self.estado = EstadoCompraEnum.CERRADO
        self.updated_by = cerrado_por
        self.updated_at = datetime.now()

    def anular(self, anulado_por: Optional[int] = None, motivo: Optional[str] = None) -> None:
        """Anula la compra"""
        if not self.puede_anular:
            raise ValueError("La compra no puede ser anulada en su estado actual")

        self.estado = EstadoCompraEnum.ANULADO
        self.updated_by = anulado_por
        self.updated_at = datetime.now()

        if motivo:
            self.observaciones = f"{self.observaciones or ''}\nAnulado: {motivo}".strip()

    # Operaciones de procesamiento
    def marcar_inventario_procesado(self) -> None:
        """Marca el inventario como procesado"""
        if self.estado != EstadoCompraEnum.VALIDADO:
            raise ValueError("Solo se puede procesar inventario en compras validadas")

        self.procesado_inventario = True

    def marcar_caja_procesada(self) -> None:
        """Marca la caja como procesada"""
        if self.estado != EstadoCompraEnum.AUTORIZADO:
            raise ValueError("Solo se puede procesar caja en compras autorizadas")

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
        numero_compra: str,
        proveedor_id: int,
        comprador_id: int,
        sucursal_id: int,
        caja_id: int,
        tipo_compra: TipoCompraEnum = TipoCompraEnum.CONTADO,
        porcentaje_impuesto: Decimal = Decimal('12.00'),
        observaciones: Optional[str] = None,
        numero_factura_proveedor: Optional[str] = None,
        fecha_vencimiento: Optional[datetime] = None,
        created_by: Optional[int] = None
    ) -> 'Compra':
        """Factory method para crear una nueva compra"""
        return cls(
            id=None,
            numero_compra=numero_compra,
            proveedor_id=proveedor_id,
            comprador_id=comprador_id,
            sucursal_id=sucursal_id,
            caja_id=caja_id,
            fecha_compra=datetime.utcnow(),
            estado=EstadoCompraEnum.CREADO,
            tipo_compra=tipo_compra,
            porcentaje_impuesto=porcentaje_impuesto,
            observaciones=observaciones,
            numero_factura_proveedor=numero_factura_proveedor,
            fecha_vencimiento=fecha_vencimiento,
            created_by=created_by,
            created_at=datetime.now()
        )

    def __str__(self) -> str:
        return f"Compra({self.numero_compra}: {self.estado.value} - Q{self.total})"

    def __repr__(self) -> str:
        return (f"Compra(id={self.id}, numero='{self.numero_compra}', "
                f"estado={self.estado.value}, total={self.total})")
