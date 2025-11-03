from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, List
import re


class TipoPersonaEnum(str, Enum):
    INDIVIDUAL = "individual"
    JURIDICA = "juridica"
    CONSUMIDOR_FINAL_EXCEPCIONAL = "consumidor_final_excepcional"


class CategoriaProveedorEnum(str, Enum):
    FABRICANTE = "fabricante"
    DISTRIBUIDOR = "distribuidor"
    MAYORISTA = "mayorista"
    SERVICIOS = "servicios"
    LOGISTICA = "logistica"
    OTRO = "otro"


class TerminoPagoEnum(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"
    TRANSFERENCIA_ANTICIPADA = "transferencia_anticipada"


class MetodoPagoPreferidoEnum(str, Enum):
    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
    TARJETA = "tarjeta"
    CHEQUE = "cheque"


@dataclass
class ProveedorContacto:
    """Contacto de un proveedor"""
    id: Optional[int]
    nombre: str
    cargo: Optional[str]
    email: Optional[str]
    telefono: Optional[str]
    whatsapp: bool
    notas: Optional[str]
    principal: bool
    proveedor_id: Optional[int] = None


@dataclass
class ProveedorDireccion:
    """Dirección de un proveedor"""
    id: Optional[int]
    etiqueta: str
    pais: str
    departamento: Optional[str]
    municipio: Optional[str]
    linea1: str
    linea2: Optional[str]
    codigo_postal: Optional[str]
    es_facturacion: bool
    es_envio: bool
    proveedor_id: Optional[int] = None


@dataclass
class ProveedorBanco:
    """Cuenta bancaria de un proveedor"""
    id: Optional[int]
    banco: str
    tipo_cuenta: str
    numero_cuenta: str
    titular: str
    moneda: str
    swift_aba: Optional[str]
    proveedor_id: Optional[int] = None


@dataclass
class Proveedor:
    """
    Entidad de dominio para Proveedor.
    
    Representa un proveedor del sistema con validaciones específicas para Guatemala
    y reglas de negocio para crédito, bloqueo y estado de cuenta.
    """
    # Identificación y datos básicos
    id: Optional[int]
    codigo: str
    nombre_legal: str
    nombre_comercial: Optional[str]
    nit: str
    tipo_persona: TipoPersonaEnum
    
    # Contacto
    email: str
    telefono: str
    website: Optional[str]
    
    # Clasificación
    categoria: CategoriaProveedorEnum
    
    # Ubicación
    pais: str
    departamento: Optional[str]
    municipio: Optional[str]
    direccion: Optional[str]
    observaciones: Optional[str]
    
    # Estado
    activo: bool
    bloqueado: bool
    
    # Crédito
    credito_habilitado: bool
    dias_credito: Optional[int]
    limite_credito: Optional[Decimal]
    saldo_actual: Decimal
    
    # Pagos
    termino_pago: TerminoPagoEnum
    metodo_pago_preferido: Optional[MetodoPagoPreferidoEnum]
    
    # Calidad y cumplimiento
    rating: int
    on_time_pct: float
    defect_rate_pct: float
    
    # Auditoría
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    deleted_at: Optional[datetime]
    created_by: Optional[int]
    updated_by: Optional[int]
    deleted_by: Optional[int]
    
    # Relaciones
    contactos: List[ProveedorContacto] = field(default_factory=list)
    direcciones: List[ProveedorDireccion] = field(default_factory=list)
    bancos: List[ProveedorBanco] = field(default_factory=list)

    def __post_init__(self):
        """Validaciones automáticas después de la inicialización"""
        self._validar_campos_requeridos()
        self._validar_formatos()
        self._validar_reglas_credito()
        self._validar_reglas_negocio()
        self._normalizar_campos()

    def _validar_campos_requeridos(self):
        """Valida que los campos requeridos estén presentes"""
        if not self.nombre_legal or len(self.nombre_legal.strip()) < 3:
            raise ValueError("El nombre legal es requerido y debe tener al menos 3 caracteres")
        
        if not self.email:
            raise ValueError("El email es requerido")
        
        if not self.telefono:
            raise ValueError("El teléfono es requerido")
        
        if not self.nit:
            raise ValueError("El NIT es requerido")

    def _validar_formatos(self):
        """Valida formatos específicos"""
        # Validar código
        if self.codigo and not re.match(r'^[A-Z0-9-]{4,20}$', self.codigo):
            raise ValueError("El código debe contener solo mayúsculas, números y guiones (4-20 caracteres)")
        
        # Validar NIT
        if not self._es_nit_valido(self.nit):
            raise ValueError("Formato de NIT inválido para Guatemala")
        
        # Validar email
        if not self._es_email_valido(self.email):
            raise ValueError("Formato de email inválido")
        
        # Validar teléfono guatemalteco
        if not self._es_telefono_valido(self.telefono):
            raise ValueError("Formato de teléfono inválido para Guatemala")
        
        # Validar website si está presente
        if self.website and not self._es_url_valida(self.website):
            raise ValueError("Formato de website inválido")

    def _validar_reglas_credito(self):
        """Valida las reglas de negocio relacionadas con crédito"""
        if self.credito_habilitado:
            if not self.dias_credito or not (0 <= self.dias_credito <= 120):
                raise ValueError("Los días de crédito deben estar entre 0 y 120 cuando el crédito está habilitado")
            
            if not self.limite_credito or self.limite_credito <= 0:
                raise ValueError("El límite de crédito debe ser mayor a 0 cuando el crédito está habilitado")
            
            if self.termino_pago != TerminoPagoEnum.CREDITO:
                raise ValueError("El término de pago debe ser 'credito' cuando el crédito está habilitado")
        
        # Si es consumidor final excepcional, no puede tener crédito
        if self.tipo_persona == TipoPersonaEnum.CONSUMIDOR_FINAL_EXCEPCIONAL:
            if self.credito_habilitado:
                raise ValueError("Un consumidor final excepcional no puede tener crédito")
            if self.termino_pago != TerminoPagoEnum.CONTADO:
                raise ValueError("Un consumidor final excepcional debe tener término de pago 'contado'")

    def _validar_reglas_negocio(self):
        """Valida otras reglas de negocio"""
        # Validar rating
        if not (1 <= self.rating <= 5):
            raise ValueError("El rating debe estar entre 1 y 5")
        
        # Validar porcentajes
        if not (0 <= self.on_time_pct <= 100):
            raise ValueError("El porcentaje de entregas a tiempo debe estar entre 0 y 100")
        
        if not (0 <= self.defect_rate_pct <= 100):
            raise ValueError("El porcentaje de defectos debe estar entre 0 y 100")
        
        # Si está bloqueado, no puede realizar nuevas operaciones
        if self.bloqueado and not self.activo:
            pass  # Un proveedor puede estar bloqueado e inactivo
        
        # Validar saldo actual
        if self.saldo_actual < 0:
            raise ValueError("El saldo actual no puede ser negativo")

    def _normalizar_campos(self):
        """Normaliza los campos según las reglas de negocio"""
        # Normalizar nombre legal
        if self.nombre_legal:
            self.nombre_legal = self.nombre_legal.strip()
        
        # Normalizar nombre comercial
        if self.nombre_comercial:
            self.nombre_comercial = self.nombre_comercial.strip()
        
        # Normalizar email a minúsculas
        if self.email:
            self.email = self.email.lower().strip()
        
        # Normalizar teléfono
        if self.telefono:
            self.telefono = self._normalizar_telefono(self.telefono)
        
        # Normalizar NIT
        if self.nit:
            self.nit = self._normalizar_nit(self.nit)
        
        # Normalizar país
        if not self.pais:
            self.pais = "Guatemala"

    @staticmethod
    def _es_nit_valido(nit: str) -> bool:
        """Valida formato de NIT guatemalteco o CF para consumidor final"""
        if nit.upper() in ['CF', 'C/F', 'C.F']:
            return True
        # NIT: 7-8 dígitos seguidos de guion y dígito verificador (0-9 o K)
        return re.match(r'^\d{7,8}-[0-9Kk]$', nit) is not None

    @staticmethod
    def _es_email_valido(email: str) -> bool:
        """Valida formato básico de email"""
        patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(patron, email) is not None

    @staticmethod
    def _es_telefono_valido(telefono: str) -> bool:
        """Valida formato de teléfono guatemalteco"""
        # Patrón para Guatemala: +502 seguido de 8 dígitos
        patron = r'^\+?502[-\s]?\d{4}[-\s]?\d{4}$'
        return re.match(patron, telefono.replace(' ', '').replace('-', '')) is not None

    @staticmethod
    def _es_url_valida(url: str) -> bool:
        """Valida formato básico de URL"""
        patron = r'^https?://[^\s/$.?#].[^\s]*$'
        return re.match(patron, url) is not None

    @staticmethod
    def _normalizar_telefono(telefono: str) -> str:
        """Normaliza el teléfono al formato +502########"""
        limpio = telefono.replace(' ', '').replace('-', '')
        
        if limpio.startswith('+502'):
            return limpio
        
        if limpio.startswith('502'):
            return f'+{limpio}'
        
        if len(limpio) == 8 and limpio.isdigit():
            return f'+502{limpio}'
        
        return telefono

    @staticmethod
    def _normalizar_nit(nit: str) -> str:
        """Normaliza el NIT"""
        nit_limpio = nit.strip().upper()
        if nit_limpio in ['CF', 'C/F', 'C.F']:
            return 'CF'
        return nit_limpio

    # Propiedades de negocio
    @property
    def disponible_credito(self) -> Decimal:
        """Calcula el crédito disponible"""
        if not self.credito_habilitado or not self.limite_credito:
            return Decimal('0.00')
        return self.limite_credito - self.saldo_actual

    @property
    def puede_comprar(self) -> bool:
        """Verifica si el proveedor puede realizar compras"""
        return self.activo and not self.bloqueado

    def puede_comprar_monto(self, monto: Decimal) -> bool:
        """Verifica si el proveedor puede comprar un monto específico"""
        if not self.puede_comprar:
            return False
        
        if self.termino_pago == TerminoPagoEnum.CONTADO:
            return True
        
        if self.termino_pago == TerminoPagoEnum.CREDITO and self.credito_habilitado:
            return self.disponible_credito >= monto
        
        return True

    @property
    def esta_habilitado_para_credito(self) -> bool:
        """Verifica si el proveedor está habilitado para crédito"""
        return (
            self.credito_habilitado and 
            self.activo and 
            not self.bloqueado and
            self.tipo_persona != TipoPersonaEnum.CONSUMIDOR_FINAL_EXCEPCIONAL
        )

    def tiene_contacto_principal(self) -> bool:
        """Verifica si tiene un contacto principal definido"""
        return any(contacto.principal for contacto in self.contactos)

    @classmethod
    def create_new(
        cls,
        nombre_legal: str,
        nit: str,
        email: str,
        telefono: str,
        categoria: CategoriaProveedorEnum,
        tipo_persona: TipoPersonaEnum = TipoPersonaEnum.JURIDICA,
        nombre_comercial: Optional[str] = None,
        website: Optional[str] = None,
        pais: str = "Guatemala",
        departamento: Optional[str] = None,
        municipio: Optional[str] = None,
        direccion: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> 'Proveedor':
        """Factory method para crear un nuevo proveedor con valores por defecto"""
        return cls(
            id=None,
            codigo="",  # Se generará automáticamente
            nombre_legal=nombre_legal,
            nombre_comercial=nombre_comercial,
            nit=nit,
            tipo_persona=tipo_persona,
            email=email,
            telefono=telefono,
            website=website,
            categoria=categoria,
            pais=pais,
            departamento=departamento,
            municipio=municipio,
            direccion=direccion,
            observaciones=observaciones,
            activo=True,
            bloqueado=False,
            credito_habilitado=False,
            dias_credito=None,
            limite_credito=None,
            saldo_actual=Decimal('0.00'),
            termino_pago=TerminoPagoEnum.CONTADO,
            metodo_pago_preferido=None,
            rating=5,
            on_time_pct=100.0,
            defect_rate_pct=0.0,
            created_at=None,
            updated_at=None,
            deleted_at=None,
            created_by=created_by,
            updated_by=None,
            deleted_by=None,
            contactos=[],
            direcciones=[],
            bancos=[]
        )

    def habilitar_credito(
        self,
        dias_credito: int,
        limite_credito: Decimal,
        updated_by: Optional[int] = None
    ) -> None:
        """Habilita el crédito para el proveedor"""
        if self.tipo_persona == TipoPersonaEnum.CONSUMIDOR_FINAL_EXCEPCIONAL:
            raise ValueError("Un consumidor final excepcional no puede tener crédito")
        
        self.credito_habilitado = True
        self.dias_credito = dias_credito
        self.limite_credito = limite_credito
        self.termino_pago = TerminoPagoEnum.CREDITO
        self.updated_by = updated_by
        
        # Re-validar después de la actualización
        self._validar_reglas_credito()

    def deshabilitar_credito(self, updated_by: Optional[int] = None) -> None:
        """Deshabilita el crédito del proveedor"""
        self.credito_habilitado = False
        self.dias_credito = None
        self.limite_credito = None
        self.termino_pago = TerminoPagoEnum.CONTADO
        self.updated_by = updated_by

    def bloquear(self, updated_by: Optional[int] = None) -> None:
        """Bloquea el proveedor para nuevas operaciones"""
        self.bloqueado = True
        self.updated_by = updated_by

    def desbloquear(self, updated_by: Optional[int] = None) -> None:
        """Desbloquea el proveedor"""
        self.bloqueado = False
        self.updated_by = updated_by

    def activar(self, updated_by: Optional[int] = None) -> None:
        """Activa el proveedor"""
        self.activo = True
        self.updated_by = updated_by

    def desactivar(self, updated_by: Optional[int] = None) -> None:
        """Desactiva el proveedor"""
        self.activo = False
        self.updated_by = updated_by

    def agregar_contacto(self, contacto: ProveedorContacto) -> None:
        """Agrega un contacto al proveedor"""
        # Si es principal, desactivar otros principales
        if contacto.principal:
            for c in self.contactos:
                c.principal = False
        
        self.contactos.append(contacto)

    def agregar_direccion(self, direccion: ProveedorDireccion) -> None:
        """Agrega una dirección al proveedor"""
        self.direcciones.append(direccion)

    def agregar_banco(self, banco: ProveedorBanco) -> None:
        """Agrega una cuenta bancaria al proveedor"""
        self.bancos.append(banco)