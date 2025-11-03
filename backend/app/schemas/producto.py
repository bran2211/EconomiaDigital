from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Literal
import re

from pydantic import BaseModel, Field, field_validator, model_validator, field_serializer


class ProductoImagenResponse(BaseModel):
    """Schema para respuestas de imágenes de productos"""
    id: int
    producto_id: int
    url: str
    es_principal: bool
    orden: int

    class Config:
        from_attributes = True


class ProductoBase(BaseModel):
    """Schema base para productos con campos comunes"""
    codigo: str = Field(..., min_length=1, max_length=50, description="Código único del producto")
    nombre: str = Field(..., min_length=3, max_length=200, description="Nombre del producto")
    marca: Optional[str] = Field(None, max_length=100, description="Marca del producto")
    modelo: Optional[str] = Field(None, max_length=100, description="Modelo del producto")
    precio_unitario: Decimal = Field(..., gt=0, le=999999.99, description="Precio unitario (debe ser > 0 y <= 999999.99)")
    saldo: int = Field(..., ge=0, description="Stock disponible (debe ser >= 0)")
    tipo_id: int = Field(..., gt=0, description="ID del tipo de categoría")
    clase_id: int = Field(..., gt=0, description="ID de la clase de categoría")
    is_status: bool = Field(True, description="Estado activo/inactivo del producto")

    # Campos de ofertas
    en_oferta: bool = Field(False, description="Indica si el producto está en oferta")
    precio_oferta: Optional[Decimal] = Field(None, ge=0, le=999999.99, description="Precio con oferta aplicada")
    descuento_porcentaje: Optional[int] = Field(None, ge=0, le=100, description="Porcentaje de descuento (0-100)")
    fecha_inicio_oferta: Optional[datetime] = Field(None, description="Fecha de inicio de la oferta")
    fecha_fin_oferta: Optional[datetime] = Field(None, description="Fecha de fin de la oferta")

    @field_validator('codigo')
    @classmethod
    def validate_codigo(cls, v):
        """Valida formato del código (solo alfanuméricos y guiones)"""
        if not v or not v.strip():
            raise ValueError('El código es requerido')
        
        cleaned_codigo = v.strip().upper()
        if not re.match(r'^[A-Z0-9\-]+$', cleaned_codigo):
            raise ValueError('El código solo puede contener letras mayúsculas, números y guiones')
        
        return cleaned_codigo

    @field_validator('nombre')
    @classmethod
    def validate_nombre(cls, v):
        """Normaliza y valida el nombre del producto"""
        if not v or not v.strip():
            raise ValueError('El nombre es requerido')
        
        # Normalizar: trim y colapsar espacios múltiples
        normalized = ' '.join(v.strip().split())
        if len(normalized) < 3:
            raise ValueError('El nombre debe tener al menos 3 caracteres')
        
        return normalized.upper()  # Business rule: nombres en mayúsculas

    @field_validator('marca')
    @classmethod
    def validate_marca(cls, v):
        """Normaliza la marca si se proporciona"""
        if v is not None:
            cleaned = v.strip().upper() if v.strip() else None
            return cleaned if cleaned else None
        return v

    @field_validator('modelo')
    @classmethod
    def validate_modelo(cls, v):
        """Normaliza el modelo si se proporciona"""
        if v is not None:
            cleaned = v.strip().upper() if v.strip() else None
            return cleaned if cleaned else None
        return v

    @field_validator('precio_unitario', mode='before')
    @classmethod
    def normalize_precio(cls, v):
        """
        Normaliza precio desde formato Excel "2.900,00" a Decimal.
        Acepta tanto formato con coma como con punto decimal.
        """
        if isinstance(v, (int, float, Decimal)):
            return Decimal(str(v))
        
        if isinstance(v, str):
            # Remover espacios
            v = v.strip()
            
            # Formato "2.900,00" o "2,900.00"
            if ',' in v and '.' in v:
                # Determinar cuál es el separador decimal
                last_comma = v.rfind(',')
                last_dot = v.rfind('.')
                
                if last_comma > last_dot:
                    # Formato europeo: "2.900,00"
                    v = v.replace('.', '').replace(',', '.')
                else:
                    # Formato americano: "2,900.00"
                    v = v.replace(',', '')
            elif ',' in v:
                # Solo coma, asumir decimal: "2900,00"
                v = v.replace(',', '.')
                
            # Convertir a Decimal
            try:
                decimal_value = Decimal(v)
                # Validar que no tenga más de 2 decimales
                if decimal_value.as_tuple().exponent < -2:
                    raise ValueError('El precio no puede tener más de 2 decimales')
                return decimal_value
            except ValueError as e:
                if 'decimales' in str(e):
                    raise e
                raise ValueError(f'Formato de precio inválido: {v}')

        raise ValueError('El precio debe ser un número válido')

    @model_validator(mode='after')
    def validate_offer_fields(self):
        """Valida la coherencia de los campos de ofertas"""
        if self.en_oferta:
            # Si está en oferta, debe tener precio_oferta o descuento_porcentaje
            if not self.precio_oferta and not self.descuento_porcentaje:
                raise ValueError('Si está en oferta, debe especificar precio_oferta o descuento_porcentaje')

            # Si tiene descuento_porcentaje, calcular precio_oferta
            if self.descuento_porcentaje and not self.precio_oferta:
                descuento = Decimal(self.descuento_porcentaje) / 100
                self.precio_oferta = self.precio_unitario * (1 - descuento)

            # Validar que precio_oferta < precio_unitario
            if self.precio_oferta and self.precio_oferta >= self.precio_unitario:
                raise ValueError('El precio de oferta debe ser menor al precio normal')

            # Validar fechas de oferta
            if self.fecha_inicio_oferta and self.fecha_fin_oferta:
                if self.fecha_fin_oferta <= self.fecha_inicio_oferta:
                    raise ValueError('La fecha de fin debe ser posterior a la fecha de inicio')

        return self


class ProductoCreate(ProductoBase):
    """Schema para crear productos"""
    pass  # Hereda todas las validaciones de ProductoBase


class ProductoUpdate(BaseModel):
    """Schema para actualizar productos (todos los campos opcionales)"""
    nombre: Optional[str] = Field(None, min_length=3, max_length=200)
    marca: Optional[str] = Field(None, max_length=100)
    modelo: Optional[str] = Field(None, max_length=100)
    precio_unitario: Optional[Decimal] = Field(None, gt=0, le=999999.99)
    saldo: Optional[int] = Field(None, ge=0)
    tipo_id: Optional[int] = Field(None, gt=0)
    clase_id: Optional[int] = Field(None, gt=0)
    is_status: Optional[bool] = None

    # Campos de ofertas
    en_oferta: Optional[bool] = None
    precio_oferta: Optional[Decimal] = Field(None, ge=0, le=999999.99)
    descuento_porcentaje: Optional[int] = Field(None, ge=0, le=100)
    fecha_inicio_oferta: Optional[datetime] = None
    fecha_fin_oferta: Optional[datetime] = None

    # Aplicar las mismas validaciones que ProductoBase
    @field_validator('nombre')
    @classmethod
    def validate_nombre(cls, v):
        if v is not None:
            if not v or not v.strip():
                raise ValueError('El nombre no puede estar vacío')
            normalized = ' '.join(v.strip().split())
            if len(normalized) < 3:
                raise ValueError('El nombre debe tener al menos 3 caracteres')
            return normalized.upper()
        return v

    @field_validator('marca')
    @classmethod
    def validate_marca(cls, v):
        if v is not None:
            cleaned = v.strip().upper() if v.strip() else None
            return cleaned if cleaned else None
        return v

    @field_validator('modelo')
    @classmethod
    def validate_modelo(cls, v):
        if v is not None:
            cleaned = v.strip().upper() if v.strip() else None
            return cleaned if cleaned else None
        return v

    @field_validator('precio_unitario', mode='before')
    @classmethod
    def normalize_precio(cls, v):
        if v is not None:
            return ProductoBase.normalize_precio(v)
        return v

    @model_validator(mode='after')
    def validate_offer_fields(self):
        """Valida la coherencia de los campos de ofertas en actualizaciones"""
        if self.en_oferta:
            # Validar fechas de oferta
            if self.fecha_inicio_oferta and self.fecha_fin_oferta:
                if self.fecha_fin_oferta <= self.fecha_inicio_oferta:
                    raise ValueError('La fecha de fin debe ser posterior a la fecha de inicio')

        return self


class ProductoStatusUpdate(BaseModel):
    """Schema para actualizar solo el estado de un producto"""
    is_status: bool = Field(..., description="Nuevo estado del producto")


class ProductoResponse(ProductoBase):
    """Schema para respuestas de productos con campos adicionales"""
    id: int
    slug: Optional[str]
    
    # Campos de auditoría
    created_at: datetime
    updated_at: Optional[datetime]
    deleted_at: Optional[datetime]
    created_by: Optional[int]
    updated_by: Optional[int]
    deleted_by: Optional[int]
    
    # Relación con imágenes
    imagenes: List[ProductoImagenResponse] = []
    
    @field_serializer('precio_unitario')
    def serialize_precio(self, value: Decimal) -> str:
        """Serializa el precio como string con 2 decimales"""
        return f"{value:.2f}"

    @property
    def status_label(self) -> str:
        """Etiqueta de estado para UI/API responses"""
        if self.deleted_at:
            return "ELIMINADO"
        return "ACTIVO" if self.is_status else "INACTIVO"

    @property
    def precio_formateado(self) -> str:
        """Precio formateado para mostrar"""
        return f"{self.precio_unitario:,.2f}"

    @property
    def imagen_principal(self) -> Optional[ProductoImagenResponse]:
        """URL de la imagen principal"""
        for imagen in self.imagenes:
            if imagen.es_principal:
                return imagen
        # Si no hay principal pero hay imágenes, retorna la primera
        return self.imagenes[0] if self.imagenes else None

    @classmethod
    def from_entity(cls, producto):
        """Convierte una entidad Producto a ProductoResponse"""
        return cls(
            id=producto.id,
            codigo=producto.codigo,
            nombre=producto.nombre,
            marca=producto.marca,
            modelo=producto.modelo,
            precio_unitario=producto.precio_unitario,
            saldo=producto.saldo,
            tipo_id=producto.tipo_id,
            clase_id=producto.clase_id,
            is_status=producto.is_status,
            # Campos de ofertas
            en_oferta=getattr(producto, 'en_oferta', False),
            precio_oferta=getattr(producto, 'precio_oferta', None),
            descuento_porcentaje=getattr(producto, 'descuento_porcentaje', None),
            fecha_inicio_oferta=getattr(producto, 'fecha_inicio_oferta', None),
            fecha_fin_oferta=getattr(producto, 'fecha_fin_oferta', None),
            slug=producto.slug,
            created_at=producto.created_at,
            updated_at=producto.updated_at,
            deleted_at=producto.deleted_at,
            created_by=getattr(producto, 'created_by', None),
            updated_by=getattr(producto, 'updated_by', None),
            deleted_by=getattr(producto, 'deleted_by', None),
            imagenes=[
                ProductoImagenResponse(
                    id=img.id,
                    producto_id=img.producto_id,
                    url=img.url,
                    es_principal=img.es_principal,
                    orden=img.orden
                ) for img in (producto.imagenes or [])
            ]
        )

    class Config:
        from_attributes = True


class ProductoFilter(BaseModel):
    """Schema para filtros de productos (sin paginación)"""
    tipo_id: Optional[int] = Field(None, gt=0, description="Filtrar por tipo de categoría")
    clase_id: Optional[int] = Field(None, gt=0, description="Filtrar por clase de categoría")
    is_status: Optional[bool] = Field(None, description="Filtrar por estado activo")
    marca: Optional[str] = Field(None, max_length=100, description="Filtrar por marca")
    modelo: Optional[str] = Field(None, max_length=100, description="Filtrar por modelo")
    precio_min: Optional[Decimal] = Field(None, ge=0, description="Precio mínimo")
    precio_max: Optional[Decimal] = Field(None, ge=0, description="Precio máximo")
    saldo_min: Optional[int] = Field(None, ge=0, description="Stock mínimo")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en nombre, código, marca, modelo")

    @model_validator(mode='after')
    def validate_precio_range(self):
        """Valida que precio_max > precio_min"""
        if self.precio_max is not None and self.precio_min is not None:
            if self.precio_max <= self.precio_min:
                raise ValueError('El precio máximo debe ser mayor al precio mínimo')
        return self


class ProductoListParams(BaseModel):
    """Schema para parámetros de listado paginado"""
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Productos por página")
    
    # Filtros de catálogo
    tipo_id: Optional[int] = Field(None, gt=0, description="Filtrar por tipo de categoría")
    clase_id: Optional[int] = Field(None, gt=0, description="Filtrar por clase de categoría") 
    is_status: Optional[bool] = Field(None, description="Filtrar por estado activo")
    marca: Optional[str] = Field(None, max_length=100, description="Filtrar por marca")
    modelo: Optional[str] = Field(None, max_length=100, description="Filtrar por modelo")
    
    # Filtros de precio
    precio_min: Optional[Decimal] = Field(None, ge=0, description="Precio mínimo")
    precio_max: Optional[Decimal] = Field(None, ge=0, description="Precio máximo")
    
    # Búsqueda multi-campo
    search: Optional[str] = Field(None, max_length=100, description="Buscar en nombre, código, marca, modelo")
    
    # Opciones de consulta
    include_deleted: bool = Field(False, description="Incluir productos eliminados")
    order_by: str = Field(
        "nombre", 
        pattern=r"^(id|codigo|nombre|marca|modelo|precio_unitario|saldo|created_at|updated_at)$",
        description="Campo de ordenamiento"
    )
    order_direction: str = Field(
        "asc",
        pattern=r"^(asc|desc)$", 
        description="Dirección de ordenamiento"
    )

    @model_validator(mode='after')
    def validate_precio_range(self):
        """Valida que precio_max > precio_min"""
        if self.precio_max is not None and self.precio_min is not None:
            if self.precio_max <= self.precio_min:
                raise ValueError('El precio máximo debe ser mayor al precio mínimo')
        return self


class ProductoDetailResponse(ProductoResponse):
    """Schema para respuesta detallada de producto con imágenes"""
    imagenes: List[ProductoImagenResponse] = Field(default_factory=list, description="Lista de imágenes del producto")
    
    @field_serializer('precio_unitario')
    def serialize_precio(self, value: Decimal) -> str:
        """Serializa el precio como string con 2 decimales"""
        return f"{value:.2f}"

    @classmethod
    def from_entity(cls, producto):
        """Convierte una entidad Producto a ProductoDetailResponse"""
        return cls(
            id=producto.id,
            codigo=producto.codigo,
            nombre=producto.nombre,
            marca=producto.marca,
            modelo=producto.modelo,
            precio_unitario=producto.precio_unitario,
            saldo=producto.saldo,
            tipo_id=producto.tipo_id,
            clase_id=producto.clase_id,
            is_status=producto.is_status,
            # Campos de ofertas
            en_oferta=getattr(producto, 'en_oferta', False),
            precio_oferta=getattr(producto, 'precio_oferta', None),
            descuento_porcentaje=getattr(producto, 'descuento_porcentaje', None),
            fecha_inicio_oferta=getattr(producto, 'fecha_inicio_oferta', None),
            fecha_fin_oferta=getattr(producto, 'fecha_fin_oferta', None),
            slug=producto.slug,
            created_at=producto.created_at,
            updated_at=producto.updated_at,
            deleted_at=producto.deleted_at,
            created_by=getattr(producto, 'created_by', None),
            updated_by=getattr(producto, 'updated_by', None),
            deleted_by=getattr(producto, 'deleted_by', None),
            imagenes=[
                ProductoImagenResponse(
                    id=img.id,
                    producto_id=img.producto_id,
                    url=img.url,
                    es_principal=img.es_principal,
                    orden=img.orden
                ) for img in (producto.imagenes or [])
            ]
        )

    class Config:
        from_attributes = True


class ProductoListResponse(BaseModel):
    """Schema para respuestas de lista de productos con paginación"""
    productos: List[ProductoResponse]
    total: int
    page: int
    limit: int
    pages: int

    class Config:
        from_attributes = True


class ProductoPaginatedResponse(BaseModel):
    """Schema para respuestas paginadas de productos"""
    productos: List[ProductoResponse]
    pagination: dict  # Contiene: page, limit, total, pages, has_next, has_prev

    class Config:
        from_attributes = True


class ProductoStatusResponse(BaseModel):
    """Schema para respuestas de operaciones de estado"""
    success: bool
    message: str
    producto_id: Optional[int] = None


class ProductoImagenCreate(BaseModel):
    """Schema para crear imágenes de producto"""
    es_principal: bool = Field(False, description="Marcar como imagen principal")
    orden: int = Field(1, ge=1, description="Orden de visualización")


class ProductoImagenUpdate(BaseModel):
    """Schema para actualizar imágenes de producto"""
    es_principal: Optional[bool] = None
    orden: Optional[int] = Field(None, ge=1)


class ProductoImagenBatchResponse(BaseModel):
    """Schema para respuestas de subida múltiple de imágenes"""
    success: bool
    message: str
    imagenes_creadas: List[ProductoImagenResponse] = []
    total_subidas: int = 0


class ProductoStatsResponse(BaseModel):
    """Schema para estadísticas de productos"""
    total_productos: int
    activos: int
    inactivos: int
    eliminados: int
    sin_stock: int
    con_stock: int
    por_tipo: List[dict] = []  # [{"tipo_id": 100, "nombre": "...", "count": 5}, ...]
    por_marca: List[dict] = []  # [{"marca": "LG", "count": 10}, ...]


# Schemas para operaciones de validación específicas
class ProductoCodigoValidation(BaseModel):
    """Schema para validar disponibilidad de código"""
    codigo: str
    disponible: bool
    producto_existente: Optional[int] = Field(None, description="ID del producto si existe")


class ProductoTipoClaseValidation(BaseModel):
    """Schema para validar consistencia tipo-clase"""
    tipo_id: int
    clase_id: int
    es_consistente: bool
    tipo_nombre: Optional[str] = None
    clase_nombre: Optional[str] = None