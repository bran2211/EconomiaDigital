from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator, model_validator, EmailStr
from enum import Enum
import re

from app.domain.entities.proveedor import (
    TipoPersonaEnum,
    CategoriaProveedorEnum,
    TerminoPagoEnum,
    MetodoPagoPreferidoEnum
)


# ========================
# ENUMS para respuestas
# ========================

class TipoPersonaResponse(str, Enum):
    INDIVIDUAL = "individual"
    JURIDICA = "juridica"
    CONSUMIDOR_FINAL_EXCEPCIONAL = "consumidor_final_excepcional"


class CategoriaProveedorResponse(str, Enum):
    FABRICANTE = "fabricante"
    DISTRIBUIDOR = "distribuidor"
    MAYORISTA = "mayorista"
    SERVICIOS = "servicios"
    LOGISTICA = "logistica"
    OTRO = "otro"


class TerminoPagoResponse(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"
    TRANSFERENCIA_ANTICIPADA = "transferencia_anticipada"


class MetodoPagoPreferidoResponse(str, Enum):
    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
    TARJETA = "tarjeta"
    CHEQUE = "cheque"


# ========================
# SCHEMAS PARA CONTACTOS
# ========================

class ProveedorContactoBase(BaseModel):
    """Schema base para contactos de proveedor"""
    nombre: str = Field(
        ...,
        min_length=2,
        max_length=150,
        description="Nombre completo del contacto",
        example="María González"
    )
    cargo: Optional[str] = Field(
        None,
        max_length=100,
        description="Cargo o posición del contacto",
        example="Gerente de Ventas"
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Email del contacto",
        example="maria.gonzalez@proveedor.com"
    )
    telefono: Optional[str] = Field(
        None,
        description="Teléfono del contacto",
        example="+50212345678"
    )
    whatsapp: bool = Field(
        False,
        description="Indica si el teléfono es WhatsApp"
    )
    notas: Optional[str] = Field(
        None,
        description="Notas adicionales sobre el contacto"
    )
    principal: bool = Field(
        False,
        description="Indica si es el contacto principal"
    )

    @field_validator('telefono')
    @classmethod
    def validate_telefono_guatemala(cls, v):
        """Valida formato de teléfono guatemalteco"""
        if v:
            patron = r'^\+?502[-\s]?\d{4}[-\s]?\d{4}$'
            telefono_limpio = v.replace(' ', '').replace('-', '')
            if not re.match(patron, telefono_limpio):
                raise ValueError("Formato de teléfono inválido para Guatemala")
        return v


class ProveedorContactoCreate(ProveedorContactoBase):
    """Schema para crear contacto de proveedor"""
    pass


class ProveedorContactoUpdate(BaseModel):
    """Schema para actualizar contacto de proveedor"""
    nombre: Optional[str] = Field(
        None,
        min_length=2,
        max_length=150
    )
    cargo: Optional[str] = Field(
        None,
        max_length=100
    )
    email: Optional[EmailStr] = None
    telefono: Optional[str] = None
    whatsapp: Optional[bool] = None
    notas: Optional[str] = None
    principal: Optional[bool] = None

    @field_validator('telefono')
    @classmethod
    def validate_telefono_guatemala(cls, v):
        """Valida formato de teléfono guatemalteco"""
        if v:
            patron = r'^\+?502[-\s]?\d{4}[-\s]?\d{4}$'
            telefono_limpio = v.replace(' ', '').replace('-', '')
            if not re.match(patron, telefono_limpio):
                raise ValueError("Formato de teléfono inválido para Guatemala")
        return v


class ProveedorContactoResponse(ProveedorContactoBase):
    """Schema para respuesta de contacto de proveedor"""
    id: int
    proveedor_id: Optional[int] = None

    class Config:
        from_attributes = True


# ========================
# SCHEMAS PARA DIRECCIONES
# ========================

class ProveedorDireccionBase(BaseModel):
    """Schema base para direcciones de proveedor"""
    etiqueta: str = Field(
        ...,
        max_length=50,
        description="Etiqueta de la dirección",
        example="Oficina Principal"
    )
    pais: str = Field(
        "Guatemala",
        max_length=100,
        description="País"
    )
    departamento: Optional[str] = Field(
        None,
        max_length=100,
        description="Departamento",
        example="Guatemala"
    )
    municipio: Optional[str] = Field(
        None,
        max_length=100,
        description="Municipio",
        example="Guatemala"
    )
    linea1: str = Field(
        ...,
        max_length=200,
        description="Línea principal de dirección",
        example="6a Avenida 15-45"
    )
    linea2: Optional[str] = Field(
        None,
        max_length=200,
        description="Línea secundaria de dirección",
        example="Zona 10"
    )
    codigo_postal: Optional[str] = Field(
        None,
        max_length=10,
        description="Código postal"
    )
    es_facturacion: bool = Field(
        False,
        description="Indica si es dirección de facturación"
    )
    es_envio: bool = Field(
        False,
        description="Indica si es dirección de envío"
    )


class ProveedorDireccionCreate(ProveedorDireccionBase):
    """Schema para crear dirección de proveedor"""
    pass


class ProveedorDireccionUpdate(BaseModel):
    """Schema para actualizar dirección de proveedor"""
    etiqueta: Optional[str] = Field(None, max_length=50)
    pais: Optional[str] = Field(None, max_length=100)
    departamento: Optional[str] = Field(None, max_length=100)
    municipio: Optional[str] = Field(None, max_length=100)
    linea1: Optional[str] = Field(None, max_length=200)
    linea2: Optional[str] = Field(None, max_length=200)
    codigo_postal: Optional[str] = Field(None, max_length=10)
    es_facturacion: Optional[bool] = None
    es_envio: Optional[bool] = None


class ProveedorDireccionResponse(ProveedorDireccionBase):
    """Schema para respuesta de dirección de proveedor"""
    id: int
    proveedor_id: Optional[int] = None

    class Config:
        from_attributes = True


# ========================
# SCHEMAS PARA BANCOS
# ========================

class ProveedorBancoBase(BaseModel):
    """Schema base para cuentas bancarias de proveedor"""
    banco: str = Field(
        ...,
        max_length=100,
        description="Nombre del banco",
        example="Banco Industrial"
    )
    tipo_cuenta: str = Field(
        ...,
        max_length=50,
        description="Tipo de cuenta",
        example="Cuenta Monetaria"
    )
    numero_cuenta: str = Field(
        ...,
        max_length=50,
        description="Número de cuenta"
    )
    titular: str = Field(
        ...,
        max_length=200,
        description="Titular de la cuenta",
        example="Empresa Proveedora S.A."
    )
    moneda: str = Field(
        "GTQ",
        max_length=3,
        description="Moneda de la cuenta",
        example="GTQ"
    )
    swift_aba: Optional[str] = Field(
        None,
        max_length=20,
        description="Código SWIFT o ABA"
    )


class ProveedorBancoCreate(ProveedorBancoBase):
    """Schema para crear cuenta bancaria de proveedor"""
    pass


class ProveedorBancoUpdate(BaseModel):
    """Schema para actualizar cuenta bancaria de proveedor"""
    banco: Optional[str] = Field(None, max_length=100)
    tipo_cuenta: Optional[str] = Field(None, max_length=50)
    numero_cuenta: Optional[str] = Field(None, max_length=50)
    titular: Optional[str] = Field(None, max_length=200)
    moneda: Optional[str] = Field(None, max_length=3)
    swift_aba: Optional[str] = Field(None, max_length=20)


class ProveedorBancoResponse(ProveedorBancoBase):
    """Schema para respuesta de cuenta bancaria de proveedor"""
    id: int
    proveedor_id: Optional[int] = None
    
    # Ocultar parcialmente el número de cuenta para seguridad
    numero_cuenta_masked: Optional[str] = Field(
        None,
        description="Número de cuenta enmascarado (solo últimos 4 dígitos)"
    )

    class Config:
        from_attributes = True

    def __init__(self, **data):
        super().__init__(**data)
        # Enmascarar número de cuenta
        if self.numero_cuenta:
            if len(self.numero_cuenta) > 4:
                masked = "*" * (len(self.numero_cuenta) - 4) + self.numero_cuenta[-4:]
                self.numero_cuenta_masked = masked
            else:
                self.numero_cuenta_masked = self.numero_cuenta


# ========================
# SCHEMAS PRINCIPALES PROVEEDOR
# ========================

class ProveedorBase(BaseModel):
    """Schema base para Proveedor con validaciones comunes"""
    nombre_legal: str = Field(
        ...,
        min_length=3,
        max_length=200,
        description="Razón social o nombre legal del proveedor",
        example="Distribuidora Guatemala S.A."
    )
    nombre_comercial: Optional[str] = Field(
        None,
        max_length=200,
        description="Nombre comercial del proveedor",
        example="DisGuate"
    )
    nit: str = Field(
        ...,
        max_length=20,
        description="NIT del proveedor",
        example="1234567-8"
    )
    tipo_persona: TipoPersonaEnum = Field(
        TipoPersonaEnum.JURIDICA,
        description="Tipo de persona"
    )
    email: EmailStr = Field(
        ...,
        description="Email principal del proveedor",
        example="contacto@proveedor.com"
    )
    telefono: str = Field(
        ...,
        description="Teléfono principal",
        example="+50212345678"
    )
    website: Optional[str] = Field(
        None,
        max_length=300,
        description="Sitio web del proveedor",
        example="https://www.proveedor.com"
    )
    categoria: CategoriaProveedorEnum = Field(
        ...,
        description="Categoría del proveedor"
    )
    pais: str = Field(
        "Guatemala",
        max_length=100,
        description="País"
    )
    departamento: Optional[str] = Field(
        None,
        max_length=100,
        description="Departamento",
        example="Guatemala"
    )
    municipio: Optional[str] = Field(
        None,
        max_length=100,
        description="Municipio",
        example="Guatemala"
    )
    direccion: Optional[str] = Field(
        None,
        max_length=400,
        description="Dirección física principal"
    )
    observaciones: Optional[str] = Field(
        None,
        description="Observaciones adicionales"
    )
    termino_pago: TerminoPagoEnum = Field(
        TerminoPagoEnum.CONTADO,
        description="Término de pago por defecto"
    )
    metodo_pago_preferido: Optional[MetodoPagoPreferidoEnum] = Field(
        None,
        description="Método de pago preferido"
    )

    @field_validator('nit')
    @classmethod
    def validate_nit_guatemala(cls, v):
        """Valida formato de NIT guatemalteco"""
        if not v:
            raise ValueError("El NIT es requerido")
        
        # Permitir CF para consumidor final
        if v.upper() in ['CF', 'C/F', 'C.F']:
            return 'CF'
        
        # Validar formato NIT: 7-8 dígitos seguidos de guion y dígito verificador
        if not re.match(r'^\d{7,8}-[0-9Kk]$', v):
            raise ValueError("Formato de NIT inválido. Use: #######-# o ########-#")
        
        return v.upper()

    @field_validator('telefono')
    @classmethod
    def validate_telefono_guatemala(cls, v):
        """Valida formato de teléfono guatemalteco"""
        if not v:
            raise ValueError("El teléfono es requerido")
        
        patron = r'^\+?502[-\s]?\d{4}[-\s]?\d{4}$'
        telefono_limpio = v.replace(' ', '').replace('-', '')
        if not re.match(patron, telefono_limpio):
            raise ValueError("Formato de teléfono inválido para Guatemala")
        
        return v

    @field_validator('website')
    @classmethod
    def validate_website_format(cls, v):
        """Valida formato de URL del sitio web"""
        if v:
            if not re.match(r'^https?://[^\s/$.?#].[^\s]*$', v):
                raise ValueError("Formato de URL inválido")
        return v

    @model_validator(mode='after')
    def validate_consumidor_final_rules(self):
        """Valida reglas específicas para consumidor final excepcional"""
        if (self.tipo_persona == TipoPersonaEnum.CONSUMIDOR_FINAL_EXCEPCIONAL and 
            self.termino_pago != TerminoPagoEnum.CONTADO):
            raise ValueError("Un consumidor final excepcional debe tener término de pago 'contado'")
        return self


class ProveedorCreate(ProveedorBase):
    """Schema para crear proveedor"""
    # Campos de crédito opcionales en creación
    credito_habilitado: bool = Field(
        False,
        description="Indica si el proveedor tiene crédito habilitado"
    )
    dias_credito: Optional[int] = Field(
        None,
        ge=0,
        le=120,
        description="Días de crédito (0-120)"
    )
    limite_credito: Optional[Decimal] = Field(
        None,
        ge=0,
        description="Límite de crédito en GTQ"
    )
    
    # Subentidades opcionales en creación
    contactos: List[ProveedorContactoCreate] = Field(
        default_factory=list,
        description="Lista de contactos del proveedor"
    )
    direcciones: List[ProveedorDireccionCreate] = Field(
        default_factory=list,
        description="Lista de direcciones del proveedor"
    )
    bancos: List[ProveedorBancoCreate] = Field(
        default_factory=list,
        description="Lista de cuentas bancarias del proveedor"
    )

    @model_validator(mode='after')
    def validate_credito_fields(self):
        """Valida campos de crédito cuando está habilitado"""
        if self.credito_habilitado:
            if self.dias_credito is None or self.dias_credito == 0:
                raise ValueError("Los días de crédito son requeridos cuando el crédito está habilitado")
            if self.limite_credito is None or self.limite_credito <= 0:
                raise ValueError("El límite de crédito debe ser mayor a 0 cuando el crédito está habilitado")
            if self.termino_pago != TerminoPagoEnum.CREDITO:
                raise ValueError("El término de pago debe ser 'credito' cuando el crédito está habilitado")
        return self


class ProveedorUpdate(BaseModel):
    """Schema para actualizar proveedor"""
    nombre_legal: Optional[str] = Field(
        None,
        min_length=3,
        max_length=200
    )
    nombre_comercial: Optional[str] = Field(
        None,
        max_length=200
    )
    nit: Optional[str] = Field(
        None,
        max_length=20
    )
    tipo_persona: Optional[TipoPersonaEnum] = None
    email: Optional[EmailStr] = None
    telefono: Optional[str] = None
    website: Optional[str] = Field(
        None,
        max_length=300
    )
    categoria: Optional[CategoriaProveedorEnum] = None
    pais: Optional[str] = Field(
        None,
        max_length=100
    )
    departamento: Optional[str] = Field(
        None,
        max_length=100
    )
    municipio: Optional[str] = Field(
        None,
        max_length=100
    )
    direccion: Optional[str] = Field(
        None,
        max_length=400
    )
    observaciones: Optional[str] = None
    credito_habilitado: Optional[bool] = None
    dias_credito: Optional[int] = Field(
        None,
        ge=0,
        le=120
    )
    limite_credito: Optional[Decimal] = Field(
        None,
        ge=0
    )
    termino_pago: Optional[TerminoPagoEnum] = None
    metodo_pago_preferido: Optional[MetodoPagoPreferidoEnum] = None

    @field_validator('nit')
    @classmethod
    def validate_nit_guatemala(cls, v):
        """Valida formato de NIT guatemalteco"""
        if v:
            if v.upper() in ['CF', 'C/F', 'C.F']:
                return 'CF'
            
            if not re.match(r'^\d{7,8}-[0-9Kk]$', v):
                raise ValueError("Formato de NIT inválido. Use: #######-# o ########-#")
        
        return v.upper() if v else v

    @field_validator('telefono')
    @classmethod
    def validate_telefono_guatemala(cls, v):
        """Valida formato de teléfono guatemalteco"""
        if v:
            patron = r'^\+?502[-\s]?\d{4}[-\s]?\d{4}$'
            telefono_limpio = v.replace(' ', '').replace('-', '')
            if not re.match(patron, telefono_limpio):
                raise ValueError("Formato de teléfono inválido para Guatemala")
        return v

    @field_validator('website')
    @classmethod
    def validate_website_format(cls, v):
        """Valida formato de URL del sitio web"""
        if v:
            if not re.match(r'^https?://[^\s/$.?#].[^\s]*$', v):
                raise ValueError("Formato de URL inválido")
        return v


class ProveedorResponse(ProveedorBase):
    """Schema para respuesta de proveedor"""
    id: int
    codigo: str
    activo: bool
    bloqueado: bool
    credito_habilitado: bool
    dias_credito: Optional[int] = None
    limite_credito: Optional[Decimal] = None
    saldo_actual: Decimal
    rating: int = Field(ge=1, le=5)
    on_time_pct: float = Field(ge=0, le=100)
    defect_rate_pct: float = Field(ge=0, le=100)
    
    # Campos de auditoría
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    
    # Subentidades
    contactos: List[ProveedorContactoResponse] = Field(default_factory=list)
    direcciones: List[ProveedorDireccionResponse] = Field(default_factory=list)
    bancos: List[ProveedorBancoResponse] = Field(default_factory=list)
    
    # Propiedades calculadas
    disponible_credito: Optional[Decimal] = Field(
        None,
        description="Crédito disponible calculado"
    )
    puede_comprar: bool = Field(
        True,
        description="Indica si el proveedor puede realizar compras"
    )

    class Config:
        from_attributes = True

    def __init__(self, **data):
        super().__init__(**data)
        # Calcular propiedades
        if self.credito_habilitado and self.limite_credito:
            self.disponible_credito = self.limite_credito - self.saldo_actual
        else:
            self.disponible_credito = Decimal('0.00')
        
        self.puede_comprar = self.activo and not self.bloqueado


class ProveedorListResponse(BaseModel):
    """Schema para listado resumido de proveedores"""
    id: int
    codigo: str
    nombre_legal: str
    nombre_comercial: Optional[str] = None
    nit: str
    email: str
    telefono: str
    categoria: CategoriaProveedorResponse
    activo: bool
    bloqueado: bool
    credito_habilitado: bool
    limite_credito: Optional[Decimal] = None
    saldo_actual: Decimal
    rating: int
    created_at: datetime

    class Config:
        from_attributes = True


# ========================
# SCHEMAS PARA FILTROS Y PAGINACIÓN
# ========================

class ProveedorListParams(BaseModel):
    """Schema para parámetros de listado de proveedores"""
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Cantidad de elementos por página")
    search: Optional[str] = Field(
        None,
        max_length=200,
        description="Búsqueda por código, nombre, NIT, email"
    )
    activo: Optional[bool] = Field(None, description="Filtrar por estado activo")
    bloqueado: Optional[bool] = Field(None, description="Filtrar por estado bloqueado")
    categoria: Optional[CategoriaProveedorEnum] = Field(None, description="Filtrar por categoría")
    termino_pago: Optional[TerminoPagoEnum] = Field(None, description="Filtrar por término de pago")
    credito_habilitado: Optional[bool] = Field(None, description="Filtrar por crédito habilitado")
    tipo_persona: Optional[TipoPersonaEnum] = Field(None, description="Filtrar por tipo de persona")
    dias_credito_min: Optional[int] = Field(None, ge=0, description="Días de crédito mínimos")
    dias_credito_max: Optional[int] = Field(None, le=120, description="Días de crédito máximos")
    limite_credito_min: Optional[Decimal] = Field(None, ge=0, description="Límite de crédito mínimo")
    limite_credito_max: Optional[Decimal] = Field(None, ge=0, description="Límite de crédito máximo")
    rating_min: Optional[int] = Field(None, ge=1, le=5, description="Rating mínimo")
    rating_max: Optional[int] = Field(None, ge=1, le=5, description="Rating máximo")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    pais: Optional[str] = Field(None, max_length=100, description="Filtrar por país")
    departamento: Optional[str] = Field(None, max_length=100, description="Filtrar por departamento")
    sort_by: Optional[str] = Field(
        "nombre_legal",
        description="Campo para ordenar",
        example="nombre_legal"
    )
    sort_order: str = Field(
        "asc",
        pattern="^(asc|desc)$",
        description="Orden de clasificación"
    )


class ProveedorPaginatedResponse(BaseModel):
    """Schema para respuesta paginada de proveedores"""
    proveedores: List[ProveedorListResponse]
    total: int = Field(ge=0, description="Total de elementos")
    page: int = Field(ge=1, description="Página actual")
    limit: int = Field(ge=1, description="Elementos por página")
    has_next: bool = Field(description="Indica si hay página siguiente")
    has_prev: bool = Field(description="Indica si hay página anterior")
    total_pages: int = Field(ge=0, description="Total de páginas")

    @model_validator(mode='after')
    def calculate_total_pages(self):
        """Calcula el total de páginas"""
        import math
        self.total_pages = math.ceil(self.total / self.limit) if self.total > 0 else 0
        return self


# ========================
# SCHEMAS PARA OPERACIONES ESPECÍFICAS
# ========================

class ProveedorStatusResponse(BaseModel):
    """Schema para respuesta de cambios de estado"""
    id: int
    activo: bool
    bloqueado: bool
    message: str

    class Config:
        from_attributes = True


class ProveedorCreditoRequest(BaseModel):
    """Schema para habilitar/deshabilitar crédito"""
    credito_habilitado: bool
    dias_credito: Optional[int] = Field(None, ge=0, le=120)
    limite_credito: Optional[Decimal] = Field(None, ge=0)

    @model_validator(mode='after')
    def validate_credito_fields(self):
        """Valida campos de crédito cuando está habilitado"""
        if hasattr(self, 'credito_habilitado') and self.credito_habilitado:
            if self.dias_credito is None or self.dias_credito == 0:
                raise ValueError("Los días de crédito son requeridos cuando el crédito está habilitado")
            if self.limite_credito is None or self.limite_credito <= 0:
                raise ValueError("El límite de crédito debe ser mayor a 0 cuando el crédito está habilitado")
        return self


class ProveedorEstadoCuentaResponse(BaseModel):
    """Schema para estado de cuenta del proveedor"""
    proveedor_id: int
    saldo_actual: Decimal
    limite_credito: Decimal
    disponible: Decimal
    facturas_abiertas: int
    facturas_vencidas: int
    dias_promedio_pago: float
    total_comprado_mes: Decimal
    total_comprado_anio: Decimal

    class Config:
        from_attributes = True


class ProveedorSucursalLink(BaseModel):
    """Schema para asociar proveedor con sucursal"""
    condiciones_especiales: Optional[str] = Field(
        None,
        description="Condiciones especiales para esta sucursal"
    )
    dias_visita: Optional[Dict[str, Any]] = Field(
        None,
        description="Días de visita y horarios"
    )


class ProveedorImportRequest(BaseModel):
    """Schema para importación masiva de proveedores"""
    proveedores: List[ProveedorCreate] = Field(
        ...,
        description="Lista de proveedores a importar"
    )
    validate_only: bool = Field(
        False,
        description="Solo validar sin importar"
    )


class ProveedorImportResponse(BaseModel):
    """Schema para respuesta de importación"""
    total_processed: int
    total_imported: int
    total_errors: int
    errors: List[str] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class ProveedorStatsResponse(BaseModel):
    """Schema para estadísticas de proveedores"""
    total: int
    activos: int
    inactivos: int
    con_credito: int
    por_categoria: Dict[str, int]
    promedio_rating: float
    promedio_on_time_pct: float
    promedio_defect_rate_pct: float

    class Config:
        from_attributes = True