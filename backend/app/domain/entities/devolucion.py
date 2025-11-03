from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from enum import Enum


class EstadoDevolucionEnum(str, Enum):
    CREADO = "creado"
    VALIDADO = "validado"
    AUTORIZADO = "autorizado"
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"
    COMPLETADO = "completado"


class MotivoDevolucionEnum(str, Enum):
    PRODUCTO_DEFECTUOSO = "producto_defectuoso"
    TALLA_INCORRECTA = "talla_incorrecta"
    COLOR_INCORRECTO = "color_incorrecto"
    NO_ES_LO_ESPERADO = "no_es_lo_esperado"
    LLEGO_DANIADO = "llego_daniado"
    ENVIO_INCORRECTO = "envio_incorrecto"
    CAMBIO_DE_OPINION = "cambio_de_opinion"
    DUPLICADO = "duplicado"
    OTRO = "otro"


class EstadoProductoDevueltoEnum(str, Enum):
    NUEVO = "nuevo"
    EXCELENTE = "excelente"
    BUENO = "bueno"
    REGULAR = "regular"
    MALO = "malo"
    DANIADO = "daniado"


class MetodoReembolsoEnum(str, Enum):
    EFECTIVO = "efectivo"
    CREDITO_TIENDA = "credito_tienda"
    TRANSFERENCIA_BANCARIA = "transferencia_bancaria"
    TARJETA_CREDITO = "tarjeta_credito"
    CAMBIO_PRODUCTO = "cambio_producto"


@dataclass
class DetalleDevolucion:
    """
    Entidad de dominio para DetalleDevolucion.

    Representa el detalle/item de una devolución con validaciones de negocio
    específicas para el control de cantidades y cálculos.
    """
    # Campos principales requeridos
    devolucion_id: int
    venta_detalle_id: int  # Referencia al detalle de venta original
    producto_id: int
    descripcion_producto: str
    cantidad: Decimal
    precio_unitario: Decimal  # Precio al que se vendió

    # Campos opcionales con valores por defecto
    id: Optional[int] = None
    porcentaje_descuento: Decimal = Decimal('0.00')
    porcentaje_impuesto: Decimal = Decimal('12.00')
    monto_reembolso_ajustado: Optional[Decimal] = None  # Monto de reembolso ajustado manualmente

    # Campos calculados automáticamente
    valor_descuento: Decimal = Decimal('0.00')
    subtotal_antes_impuesto: Decimal = Decimal('0.00')
    valor_impuesto: Decimal = Decimal('0.00')
    subtotal_item: Decimal = Decimal('0.00')

    # Estado del producto devuelto
    estado_producto: EstadoProductoDevueltoEnum = EstadoProductoDevueltoEnum.BUENO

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

        if self.precio_unitario < 0:
            raise ValueError("El precio unitario no puede ser negativo")

        if not (0 <= self.porcentaje_descuento <= 100):
            raise ValueError("El porcentaje de descuento debe estar entre 0 y 100")

        if not (0 <= self.porcentaje_impuesto <= 100):
            raise ValueError("El porcentaje de impuesto debe estar entre 0 y 100")

    def _calcular_totales(self):
        """Calcula automáticamente todos los totales del detalle"""
        # Si hay un monto de reembolso ajustado manualmente, usarlo directamente
        if self.monto_reembolso_ajustado is not None:
            self.subtotal_item = self.monto_reembolso_ajustado
            # Los demás valores se calculan proporcionalmente
            self.subtotal_antes_impuesto = self.monto_reembolso_ajustado / (Decimal('1') + (self.porcentaje_impuesto / Decimal('100')))
            self.valor_impuesto = self.subtotal_antes_impuesto * (self.porcentaje_impuesto / Decimal('100'))
            self.valor_descuento = Decimal('0.00')  # Ya está incluido en el monto ajustado
        else:
            # Cálculo automático normal
            # Calcular valor del descuento
            self.valor_descuento = (self.precio_unitario * self.cantidad * self.porcentaje_descuento) / Decimal('100')

            # Calcular subtotal antes de impuesto
            self.subtotal_antes_impuesto = (self.precio_unitario * self.cantidad) - self.valor_descuento

            # Calcular valor del impuesto
            self.valor_impuesto = (self.subtotal_antes_impuesto * self.porcentaje_impuesto) / Decimal('100')

            # Calcular subtotal final del item
            self.subtotal_item = self.subtotal_antes_impuesto + self.valor_impuesto


@dataclass
class Devolucion:
    """
    Entidad de dominio para Devolucion.

    Representa una devolución de productos con control de estados,
    validaciones de negocio y gestión de reembolsos.
    """
    # Campos principales requeridos
    numero_devolucion: str
    venta_id: int
    cliente_id: int
    usuario_registra_id: int  # Usuario que registra la devolución
    sucursal_id: int
    fecha_devolucion: datetime

    # Campos opcionales
    id: Optional[int] = None

    # Campos de configuración
    estado: EstadoDevolucionEnum = EstadoDevolucionEnum.CREADO
    motivo_devolucion: MotivoDevolucionEnum = MotivoDevolucionEnum.OTRO
    metodo_reembolso: MetodoReembolsoEnum = MetodoReembolsoEnum.EFECTIVO

    # Campos calculados automáticamente
    subtotal: Decimal = Decimal('0.00')
    total_descuento: Decimal = Decimal('0.00')
    total_impuesto: Decimal = Decimal('0.00')
    total: Decimal = Decimal('0.00')

    # Campos adicionales
    descripcion_motivo: Optional[str] = None
    observaciones: Optional[str] = None
    evidencias_urls: List[str] = field(default_factory=list)  # URLs de MinIO

    # Campos de control de procesamiento
    procesado_inventario: bool = False
    procesado_reembolso: bool = False

    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None

    # Relación con detalles
    detalles: List[DetalleDevolucion] = field(default_factory=list)

    def __post_init__(self):
        """Validaciones automáticas después de la inicialización"""
        self._validar_campos_requeridos()
        self._validar_formato_numero_devolucion()

    def _validar_campos_requeridos(self):
        """Valida que los campos requeridos estén presentes"""
        if not self.numero_devolucion:
            raise ValueError("El número de devolución es requerido")

        if self.venta_id <= 0:
            raise ValueError("El venta_id debe ser mayor a 0")

        if self.cliente_id <= 0:
            raise ValueError("El cliente_id debe ser mayor a 0")

        if self.usuario_registra_id <= 0:
            raise ValueError("El usuario_registra_id debe ser mayor a 0")

        if self.sucursal_id <= 0:
            raise ValueError("El sucursal_id debe ser mayor a 0")

    def _validar_formato_numero_devolucion(self):
        """Valida el formato del número de devolución: DEV-YYYYMM0000000001"""
        import re
        pattern = r'^DEV-\d{4}(0[1-9]|1[0-2])\d{10}$'
        if not re.match(pattern, self.numero_devolucion):
            raise ValueError("El número de devolución debe tener formato DEV-YYYYMM0000000001")

    def _validar_estado_para_modificacion(self):
        """Valida que el estado permita modificaciones"""
        if self.estado != EstadoDevolucionEnum.CREADO:
            raise ValueError(f"No se pueden hacer modificaciones en estado {self.estado.value}")

    def _recalcular_totales(self):
        """Recalcula automáticamente todos los totales de la devolución"""
        self.subtotal = sum(detalle.subtotal_antes_impuesto for detalle in self.detalles)
        self.total_descuento = sum(detalle.valor_descuento for detalle in self.detalles)
        self.total_impuesto = sum(detalle.valor_impuesto for detalle in self.detalles)
        self.total = sum(detalle.subtotal_item for detalle in self.detalles)

    # Propiedades de negocio
    @property
    def is_deleted(self) -> bool:
        """Verifica si la devolución está eliminada (soft delete)"""
        return self.deleted_at is not None

    @property
    def puede_modificar(self) -> bool:
        """Verifica si la devolución puede ser modificada"""
        return self.estado == EstadoDevolucionEnum.CREADO and not self.is_deleted

    @property
    def puede_validar(self) -> bool:
        """Verifica si la devolución puede ser validada"""
        return (self.estado == EstadoDevolucionEnum.CREADO and
                len(self.detalles) > 0 and
                not self.is_deleted)

    @property
    def puede_autorizar(self) -> bool:
        """Verifica si la devolución puede ser autorizada"""
        return (self.estado == EstadoDevolucionEnum.VALIDADO and
                not self.is_deleted)

    @property
    def puede_aprobar(self) -> bool:
        """Verifica si la devolución puede ser aprobada"""
        return (self.estado == EstadoDevolucionEnum.AUTORIZADO and
                not self.is_deleted)

    @property
    def puede_rechazar(self) -> bool:
        """Verifica si la devolución puede ser rechazada"""
        return (self.estado in [EstadoDevolucionEnum.CREADO,
                                EstadoDevolucionEnum.VALIDADO,
                                EstadoDevolucionEnum.AUTORIZADO] and
                not self.is_deleted)

    # Operaciones de gestión de detalles
    def agregar_detalle(self, detalle: DetalleDevolucion) -> None:
        """Agrega un detalle a la devolución y recalcula totales"""
        self._validar_estado_para_modificacion()

        # Establecer la relación
        detalle.devolucion_id = self.id or 0

        self.detalles.append(detalle)
        self._recalcular_totales()

    def remover_detalle(self, detalle_id: int) -> bool:
        """Remueve un detalle de la devolución y recalcula totales"""
        self._validar_estado_para_modificacion()

        for i, detalle in enumerate(self.detalles):
            if detalle.id == detalle_id:
                del self.detalles[i]
                self._recalcular_totales()
                return True
        return False

    # Operaciones de cambio de estado
    def validar(self, validado_por: Optional[int] = None) -> None:
        """Cambia el estado a VALIDADO"""
        if not self.puede_validar:
            raise ValueError("La devolución no puede ser validada en su estado actual")

        if len(self.detalles) == 0:
            raise ValueError("No se puede validar una devolución sin detalles")

        self.estado = EstadoDevolucionEnum.VALIDADO
        self.updated_by = validado_por
        self.updated_at = datetime.now()

    def autorizar(self, autorizado_por: Optional[int] = None) -> None:
        """Cambia el estado a AUTORIZADO"""
        if not self.puede_autorizar:
            raise ValueError("La devolución no puede ser autorizada en su estado actual")

        self.estado = EstadoDevolucionEnum.AUTORIZADO
        self.updated_by = autorizado_por
        self.updated_at = datetime.now()

    def aprobar(self, aprobado_por: Optional[int] = None) -> None:
        """Cambia el estado a APROBADO"""
        if not self.puede_aprobar:
            raise ValueError("La devolución no puede ser aprobada en su estado actual")

        self.estado = EstadoDevolucionEnum.APROBADO
        self.updated_by = aprobado_por
        self.updated_at = datetime.now()

    def rechazar(self, rechazado_por: Optional[int] = None, motivo: Optional[str] = None) -> None:
        """Rechaza la devolución"""
        if not self.puede_rechazar:
            raise ValueError("La devolución no puede ser rechazada en su estado actual")

        self.estado = EstadoDevolucionEnum.RECHAZADO
        self.updated_by = rechazado_por
        self.updated_at = datetime.now()

        if motivo:
            self.observaciones = f"{self.observaciones or ''}\nRechazado: {motivo}".strip()

    def completar(self, completado_por: Optional[int] = None) -> None:
        """Marca la devolución como COMPLETADO después de procesar inventario y reembolso"""
        if self.estado != EstadoDevolucionEnum.APROBADO:
            raise ValueError("Solo se pueden completar devoluciones aprobadas")

        if not self.procesado_inventario or not self.procesado_reembolso:
            raise ValueError("Debe procesarse inventario y reembolso antes de completar")

        self.estado = EstadoDevolucionEnum.COMPLETADO
        self.updated_by = completado_por
        self.updated_at = datetime.now()

    # Operaciones de procesamiento
    def marcar_inventario_procesado(self) -> None:
        """Marca el inventario como procesado"""
        if self.estado != EstadoDevolucionEnum.APROBADO:
            raise ValueError("Solo se puede procesar inventario en devoluciones aprobadas")

        self.procesado_inventario = True

    def marcar_reembolso_procesado(self) -> None:
        """Marca el reembolso como procesado"""
        if self.estado != EstadoDevolucionEnum.APROBADO:
            raise ValueError("Solo se puede procesar reembolso en devoluciones aprobadas")

        self.procesado_reembolso = True

    def reversar_inventario(self) -> None:
        """Revierte el procesamiento de inventario"""
        self.procesado_inventario = False

    def reversar_reembolso(self) -> None:
        """Revierte el procesamiento de reembolso"""
        self.procesado_reembolso = False

    def agregar_evidencia(self, url: str) -> None:
        """Agrega una URL de evidencia (imagen en MinIO)"""
        if url and url not in self.evidencias_urls:
            self.evidencias_urls.append(url)

    def remover_evidencia(self, url: str) -> bool:
        """Remueve una URL de evidencia"""
        if url in self.evidencias_urls:
            self.evidencias_urls.remove(url)
            return True
        return False

    # Factory methods
    @classmethod
    def create_new(
        cls,
        numero_devolucion: str,
        venta_id: int,
        cliente_id: int,
        usuario_registra_id: int,
        sucursal_id: int,
        motivo_devolucion: MotivoDevolucionEnum,
        metodo_reembolso: MetodoReembolsoEnum,
        descripcion_motivo: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> 'Devolucion':
        """Factory method para crear una nueva devolución"""
        return cls(
            id=None,
            numero_devolucion=numero_devolucion,
            venta_id=venta_id,
            cliente_id=cliente_id,
            usuario_registra_id=usuario_registra_id,
            sucursal_id=sucursal_id,
            fecha_devolucion=datetime.utcnow(),
            estado=EstadoDevolucionEnum.CREADO,
            motivo_devolucion=motivo_devolucion,
            metodo_reembolso=metodo_reembolso,
            descripcion_motivo=descripcion_motivo,
            observaciones=observaciones,
            created_by=created_by,
            created_at=datetime.now()
        )

    def __str__(self) -> str:
        return f"Devolucion({self.numero_devolucion}: {self.estado.value} - Q{self.total})"

    def __repr__(self) -> str:
        return (f"Devolucion(id={self.id}, numero='{self.numero_devolucion}', "
                f"estado={self.estado.value}, total={self.total})")
