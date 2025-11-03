from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ProductoUmbralStockCreate(BaseModel):
    """Esquema para crear un umbral de stock para un producto"""
    producto_id: int = Field(..., gt=0, description="ID del producto")
    umbral_minimo: int = Field(..., gt=0, description="Stock mínimo antes de notificar (warning)")
    umbral_critico: int = Field(..., ge=0, description="Stock crítico que requiere acción inmediata")
    notificar_al_llegar: bool = Field(True, description="Si se debe generar notificación al alcanzar el umbral")
    activo: bool = Field(True, description="Si el monitoreo está activo")

    @field_validator('umbral_critico')
    @classmethod
    def validar_umbral_critico(cls, v, info):
        # Acceder a umbral_minimo desde info.data
        umbral_minimo = info.data.get('umbral_minimo')
        if umbral_minimo is not None and v >= umbral_minimo:
            raise ValueError('El umbral crítico debe ser menor que el umbral mínimo')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "producto_id": 123,
                "umbral_minimo": 10,
                "umbral_critico": 2,
                "notificar_al_llegar": True,
                "activo": True
            }
        }


class ProductoUmbralStockUpdate(BaseModel):
    """Esquema para actualizar un umbral de stock existente"""
    umbral_minimo: Optional[int] = Field(None, gt=0, description="Stock mínimo antes de notificar")
    umbral_critico: Optional[int] = Field(None, ge=0, description="Stock crítico")
    notificar_al_llegar: Optional[bool] = Field(None, description="Si se debe notificar")
    activo: Optional[bool] = Field(None, description="Si el monitoreo está activo")

    @field_validator('umbral_critico')
    @classmethod
    def validar_umbral_critico(cls, v, info):
        # Acceder a umbral_minimo desde info.data
        umbral_minimo = info.data.get('umbral_minimo')
        if umbral_minimo is not None and v is not None and v >= umbral_minimo:
            raise ValueError('El umbral crítico debe ser menor que el umbral mínimo')
        return v


class ProductoUmbralStockOut(BaseModel):
    """Esquema para leer un umbral de stock"""
    id: int
    producto_id: int
    umbral_minimo: int
    umbral_critico: int
    notificar_al_llegar: bool
    ultima_notificacion: Optional[datetime] = None
    activo: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ProductoUmbralStockListResponse(BaseModel):
    """Esquema para respuesta de lista de umbrales"""
    umbrales: list[ProductoUmbralStockOut]
    total: int


class ProductoStockBajoInfo(BaseModel):
    """Esquema para información de producto con stock bajo"""
    producto_id: int
    nombre_producto: str
    stock_actual: int
    umbral_minimo: int
    umbral_critico: int
    nivel: str  # "bajo" o "critico"


class ProductosStockBajoResponse(BaseModel):
    """Esquema para respuesta de productos con stock bajo"""
    productos: list[ProductoStockBajoInfo]
    total: int
    stock_bajo: int
    stock_critico: int
