from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator, EmailStr
from enum import Enum
import re

from app.domain.entities.cliente import GeneroEnum


class ClienteBase(BaseModel):
    """Schema base para Cliente con validaciones comunes"""
    nombres: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Nombres del cliente",
        example="Juan Carlos"
    )
    apellidos: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Apellidos del cliente",
        example="López González"
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Correo electrónico del cliente",
        example="juan.lopez@email.com"
    )
    telefono: str = Field(
        ...,
        description="Número de teléfono guatemalteco",
        example="+50212345678"
    )
    nit: Optional[str] = Field(
        None,
        max_length=20,
        description="NIT del cliente (puede ser CF)",
        example="1234567-8"
    )
    dpi: Optional[str] = Field(
        None,
        min_length=13,
        max_length=13,
        description="DPI guatemalteco de 13 dígitos",
        example="1234567890123"
    )
    fecha_nacimiento: Optional[date] = Field(
        None,
        description="Fecha de nacimiento del cliente",
        example="1990-05-15"
    )
    genero: Optional[GeneroEnum] = Field(
        None,
        description="Género del cliente"
    )
    sucursal_id: Optional[int] = Field(
        None,
        gt=0,
        description="ID de la sucursal asignada"
    )

    @validator('telefono')
    def validate_telefono_guatemala(cls, v):
        """Valida formato de teléfono guatemalteco"""
        if not v:
            raise ValueError("El teléfono es requerido")
        
        # Patrones válidos para Guatemala
        patrones = [
            r'^\+?502[-\s]?\d{8}$',  # +502########, 502########
            r'^\d{8}$'               # ########
        ]
        
        telefono_limpio = v.replace(' ', '').replace('-', '')
        if not any(re.match(patron, telefono_limpio) for patron in patrones):
            raise ValueError("Formato de teléfono inválido para Guatemala. Use +502########, 502######## o ########")
        
        return v

    @validator('dpi')
    def validate_dpi_guatemala(cls, v):
        """Valida que el DPI tenga exactamente 13 dígitos"""
        if v is not None:
            if not v.isdigit() or len(v) != 13:
                raise ValueError("El DPI debe tener exactamente 13 dígitos")
        return v

    @validator('fecha_nacimiento')
    def validate_fecha_nacimiento(cls, v):
        """Valida que la fecha de nacimiento sea razonable"""
        if v is not None:
            today = date.today()
            if v > today:
                raise ValueError("La fecha de nacimiento no puede ser futura")
            
            # Calcular edad
            edad = today.year - v.year
            if (today.month, today.day) < (v.month, v.day):
                edad -= 1
            
            if edad > 120:
                raise ValueError("La edad no puede ser mayor a 120 años")
        
        return v

    class Config:
        from_attributes = True
        use_enum_values = True


class ClienteCreate(ClienteBase):
    """Schema para crear un nuevo cliente"""
    # Heredamos todos los campos de ClienteBase
    # El código se generará automáticamente en el repositorio
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "nombres": "Juan Carlos",
                "apellidos": "López González",
                "email": "juan.lopez@email.com",
                "telefono": "+50212345678",
                "nit": "1234567-8",
                "dpi": "1234567890123",
                "fecha_nacimiento": "1990-05-15",
                "genero": "masculino",
                "sucursal_id": 1
            }
        }


class ClienteUpdate(BaseModel):
    """Schema para actualizar un cliente existente"""
    nombres: Optional[str] = Field(
        None,
        min_length=2,
        max_length=100
    )
    apellidos: Optional[str] = Field(
        None,
        min_length=2,
        max_length=100
    )
    email: Optional[EmailStr] = None
    telefono: Optional[str] = None
    nit: Optional[str] = Field(None, max_length=20)
    dpi: Optional[str] = Field(None, min_length=13, max_length=13)
    fecha_nacimiento: Optional[date] = None
    genero: Optional[GeneroEnum] = None
    sucursal_id: Optional[int] = Field(None, gt=0)
    
    # Campos de estado
    is_status: Optional[bool] = None

    @validator('telefono')
    def validate_telefono_guatemala(cls, v):
        """Valida formato de teléfono guatemalteco si se proporciona"""
        if v is not None:
            patrones = [
                r'^\+?502[-\s]?\d{8}$',
                r'^\d{8}$'
            ]
            telefono_limpio = v.replace(' ', '').replace('-', '')
            if not any(re.match(patron, telefono_limpio) for patron in patrones):
                raise ValueError("Formato de teléfono inválido para Guatemala")
        return v

    @validator('dpi')
    def validate_dpi_guatemala(cls, v):
        """Valida DPI si se proporciona"""
        if v is not None:
            if not v.isdigit() or len(v) != 13:
                raise ValueError("El DPI debe tener exactamente 13 dígitos")
        return v

    class Config:
        from_attributes = True


class ClienteCreditoUpdate(BaseModel):
    """Schema para actualizar configuración de crédito"""
    limite_credito: Decimal = Field(
        ...,
        gt=0,
        description="Límite de crédito en quetzales",
        example=5000.00
    )
    plazo_max_meses: int = Field(
        ...,
        ge=3,
        le=18,
        description="Plazo máximo en meses (3-18)",
        example=12
    )
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "limite_credito": 5000.00,
                "plazo_max_meses": 12
            }
        }


class ClienteResponse(BaseModel):
    """Schema de respuesta para cliente"""
    id: int
    codigo: str
    nombres: str
    apellidos: str
    nombre_completo: str
    email: Optional[str]
    telefono: str
    nit: Optional[str]
    dpi: Optional[str]
    fecha_nacimiento: Optional[date]
    genero: Optional[GeneroEnum]
    
    # Campos de crédito
    tiene_credito: bool
    limite_credito: Decimal
    plazo_max_meses: int
    score_riesgo: int
    lista_negra: bool
    
    # Referencias
    sucursal_id: Optional[int]
    
    # Estado y auditoría
    is_status: bool
    created_at: datetime
    updated_at: Optional[datetime]
    created_by: Optional[int]
    updated_by: Optional[int]
    
    # Propiedades calculadas
    es_mayor_de_edad: bool
    puede_solicitar_credito: bool
    esta_bloqueado_para_credito: bool

    class Config:
        from_attributes = True
        use_enum_values = True


class ClienteListItem(BaseModel):
    """Schema simplificado para listados de clientes"""
    id: int
    codigo: str
    nombre_completo: str
    email: Optional[str]
    telefono: str
    tiene_credito: bool
    limite_credito: Decimal
    score_riesgo: int
    lista_negra: bool
    is_status: bool
    sucursal_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class ClienteListParams(BaseModel):
    """Parámetros para listado paginado de clientes"""
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Elementos por página")
    search: Optional[str] = Field(
        None,
        max_length=100,
        description="Búsqueda en nombre, email, teléfono, código, NIT, DPI"
    )
    is_status: Optional[bool] = Field(None, description="Filtrar por estado activo/inactivo")
    tiene_credito: Optional[bool] = Field(None, description="Filtrar por clientes con crédito")
    lista_negra: Optional[bool] = Field(None, description="Filtrar por lista negra")
    sucursal_id: Optional[int] = Field(None, gt=0, description="Filtrar por sucursal")
    score_min: Optional[int] = Field(None, ge=0, le=100, description="Score mínimo")
    score_max: Optional[int] = Field(None, ge=0, le=100, description="Score máximo")
    plazo_max_meses: Optional[int] = Field(None, ge=3, le=18, description="Plazo máximo")
    created_from: Optional[date] = Field(None, description="Fecha de creación desde")
    created_to: Optional[date] = Field(None, description="Fecha de creación hasta")
    sort_by: str = Field(
        "nombre_completo",
        description="Campo de ordenamiento",
        pattern="^(nombre_completo|email|telefono|codigo|created_at|score_riesgo|limite_credito)$"
    )
    order: str = Field(
        "asc",
        description="Dirección del ordenamiento",
        pattern="^(asc|desc)$"
    )
    include_deleted: bool = Field(False, description="Incluir registros eliminados")

    @validator('created_to')
    def validate_date_range(cls, v, values):
        """Valida que created_to sea posterior a created_from"""
        if v is not None and 'created_from' in values and values['created_from'] is not None:
            if v < values['created_from']:
                raise ValueError("created_to debe ser posterior a created_from")
        return v

    @validator('score_max')
    def validate_score_range(cls, v, values):
        """Valida que score_max sea mayor a score_min"""
        if v is not None and 'score_min' in values and values['score_min'] is not None:
            if v < values['score_min']:
                raise ValueError("score_max debe ser mayor o igual a score_min")
        return v


class ClientePaginatedResponse(BaseModel):
    """Respuesta paginada para clientes"""
    items: List[ClienteListItem]
    total: int
    page: int
    limit: int
    pages: int
    has_next: bool
    has_prev: bool

    class Config:
        from_attributes = True


class ClienteEstadisticas(BaseModel):
    """Estadísticas de clientes"""
    total_clientes: int
    clientes_activos: int
    clientes_con_credito: int
    clientes_lista_negra: int
    limite_credito_total: Decimal
    promedio_score_riesgo: float
    promedio_limite_credito: Decimal

    class Config:
        from_attributes = True


class ClienteValidationError(BaseModel):
    """Error de validación específico para cliente"""
    field: str
    message: str
    code: str

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "field": "email",
                "message": "El email ya existe para otro cliente",
                "code": "EMAIL_EXISTS"
            }
        }


class ClienteOperationResult(BaseModel):
    """Resultado de operaciones sobre cliente"""
    success: bool
    message: str
    cliente_id: Optional[int] = None
    errors: Optional[List[ClienteValidationError]] = None

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Cliente creado exitosamente",
                "cliente_id": 123,
                "errors": None
            }
        }


# ========================
# Schemas para Reportes
# ========================

class ReporteClientesFiltros(BaseModel):
    """Filtros para el reporte de clientes"""
    # Rango de fechas
    fecha_desde: Optional[date] = Field(
        None,
        description="Fecha de registro desde"
    )
    fecha_hasta: Optional[date] = Field(
        None,
        description="Fecha de registro hasta"
    )

    # Filtros de estado
    estado: Optional[bool] = Field(
        None,
        description="Estado del cliente (activo/inactivo)"
    )

    # Búsqueda
    busqueda: Optional[str] = Field(
        None,
        max_length=100,
        description="Búsqueda por nombre o email"
    )

    # Agrupación
    agrupar_por: Optional[str] = Field(
        "sucursal",
        description="Criterio de agrupación: sucursal, estado, mes_registro",
        pattern="^(sucursal|estado|mes_registro|ninguno)$"
    )

    @validator('fecha_hasta')
    def validate_fecha_hasta(cls, v, values):
        """Valida que fecha_hasta sea posterior a fecha_desde"""
        if v is not None and 'fecha_desde' in values and values['fecha_desde'] is not None:
            if v < values['fecha_desde']:
                raise ValueError("fecha_hasta debe ser posterior o igual a fecha_desde")
        return v

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "fecha_desde": "2025-01-01",
                "fecha_hasta": "2025-10-08",
                "estado": True,
                "busqueda": "juan",
                "agrupar_por": "sucursal"
            }
        }


class ClienteReporteItem(BaseModel):
    """Item de cliente para el reporte"""
    codigo: str
    nombre_completo: str
    email: Optional[str]
    telefono: str
    direccion: Optional[str] = None
    fecha_registro: datetime
    estado: str
    sucursal: Optional[str] = None

    class Config:
        from_attributes = True


class ReporteClientesEstadisticas(BaseModel):
    """Estadísticas del reporte de clientes"""
    total_clientes: int
    clientes_activos: int
    clientes_inactivos: int
    clientes_con_email: int
    fecha_generacion: datetime

    class Config:
        from_attributes = True


class ReporteClientesGrupo(BaseModel):
    """Grupo de clientes en el reporte"""
    nombre_grupo: str
    total_clientes: int
    clientes: List[ClienteReporteItem]

    class Config:
        from_attributes = True


class ReporteClientesResponse(BaseModel):
    """Respuesta completa del reporte de clientes"""
    filtros_aplicados: ReporteClientesFiltros
    estadisticas: ReporteClientesEstadisticas
    grupos: List[ReporteClientesGrupo]

    class Config:
        from_attributes = True