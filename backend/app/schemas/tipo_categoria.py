from datetime import datetime
from typing import Optional, List, Literal
from enum import Enum
import re
import unicodedata

from pydantic import BaseModel, Field, validator


class TipoCategoriaBase(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=120, description="Nombre del tipo de categoría")
    slug: Optional[str] = Field(None, max_length=150, description="Slug URL-friendly (auto-generado si se omite)")
    descripcion: Optional[str] = Field(None, description="Descripción opcional del tipo")
    orden: int = Field(0, description="Orden de visualización")
    meta_title: Optional[str] = Field(None, max_length=200, description="Título SEO opcional")
    meta_description: Optional[str] = Field(None, max_length=300, description="Descripción SEO opcional")


class TipoCategoriaCreate(TipoCategoriaBase):
    id_tipo: int = Field(..., gt=0, description="ID único del tipo (definido por negocio)")
    is_active: bool = Field(True, description="Estado activo/inactivo")
    
    @validator('nombre')
    def validate_nombre(cls, v):
        if not v or not v.strip():
            raise ValueError('El nombre es requerido')
        # Normalize: trim and collapse spaces
        normalized = ' '.join(v.strip().split())
        if len(normalized) < 3:
            raise ValueError('El nombre debe tener al menos 3 caracteres')
        return normalized.upper()  # Business rule: uppercase names
    
    @validator('slug', always=True)
    def validate_slug(cls, v, values):
        if v and v.strip():
            # Validate existing slug
            slug = v.strip().lower()
            if not re.match(r'^[a-z0-9-]+$', slug):
                raise ValueError('El slug solo puede contener letras minúsculas, números y guiones')
            return slug
        else:
            # Auto-generate from nombre
            if 'nombre' in values and values['nombre']:
                # Generate slug manually
                slug = unicodedata.normalize('NFKD', values['nombre'].lower())
                slug = ''.join(c for c in slug if not unicodedata.combining(c))
                slug = re.sub(r'[^\w\s-]', '', slug)
                slug = re.sub(r'[-\s]+', '-', slug)
                return slug.strip('-')[:150]
            return None
    
    @validator('id_tipo')
    def validate_id_tipo(cls, v):
        if v <= 0:
            raise ValueError('El id_tipo debe ser un número positivo')
        return v


class TipoCategoriaUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=3, max_length=120)
    slug: Optional[str] = Field(None, max_length=150)
    descripcion: Optional[str] = None
    orden: Optional[int] = None
    is_active: Optional[bool] = None
    meta_title: Optional[str] = Field(None, max_length=200)
    meta_description: Optional[str] = Field(None, max_length=300)
    
    @validator('nombre')
    def validate_nombre(cls, v):
        if v is not None:
            if not v or not v.strip():
                raise ValueError('El nombre no puede estar vacío')
            normalized = ' '.join(v.strip().split())
            if len(normalized) < 3:
                raise ValueError('El nombre debe tener al menos 3 caracteres')
            return normalized.upper()
        return v
    
    @validator('slug')
    def validate_slug(cls, v):
        if v is not None:
            if v.strip():
                slug = v.strip().lower()
                if not re.match(r'^[a-z0-9-]+$', slug):
                    raise ValueError('El slug solo puede contener letras minúsculas, números y guiones')
                return slug
            else:
                raise ValueError('El slug no puede estar vacío si se proporciona')
        return v


class TipoCategoriaResponse(TipoCategoriaBase):
    id_tipo: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    class Config:
        from_attributes = True


class TipoCategoriaListParams(BaseModel):
    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(10, ge=1, le=100, description="Tipos por página")
    search: Optional[str] = Field(None, max_length=100, description="Buscar en nombre y slug")
    is_active: Optional[bool] = Field(None, description="Filtrar por estado activo")
    fecha_desde: Optional[datetime] = Field(None, description="Filtrar desde fecha")
    fecha_hasta: Optional[datetime] = Field(None, description="Filtrar hasta fecha")
    con_clases: Optional[bool] = Field(None, description="Filtrar tipos con/sin clases")
    include_deleted: bool = Field(False, description="Incluir tipos eliminados")
    sort_by: str = Field("orden", pattern="^(id_tipo|nombre|slug|orden|created_at|updated_at)$", description="Campo de ordenamiento")
    order: str = Field("asc", pattern="^(asc|desc)$", description="Dirección de ordenamiento")


class TipoCategoriaPaginatedResponse(BaseModel):
    tipos: List[TipoCategoriaResponse]
    pagination: dict


class TipoCategoriaStatusResponse(BaseModel):
    success: bool
    message: str


class BulkUpsertRequest(BaseModel):
    items: List[dict] = Field(..., min_items=1, description="Lista de tipos a procesar")
    on_conflict: Literal["ignore", "update", "error"] = Field("error", description="Comportamiento en conflictos")


class BulkUpsertResponse(BaseModel):
    created: int
    updated: int
    errors: List[str]
    total_processed: int
    success: bool = True