import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, validator


class ConfiguracionOut(BaseModel):
    """Esquema para leer configuración"""
    id: int
    nombre_empresa: str
    logo_url: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None
    direccion: Optional[str] = None
    moneda: str = "GTQ"
    facebook_url: Optional[str] = None
    instagram_url: Optional[str] = None
    tiktok_url: Optional[str] = None
    terms_url: Optional[str] = None
    privacy_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConfiguracionUpdate(BaseModel):
    """Esquema para actualizar configuración (parcial)"""
    nombre_empresa: Optional[str] = Field(None, min_length=1, max_length=255)
    logo_url: Optional[str] = Field(None, max_length=500)
    telefono: Optional[str] = Field(None, max_length=50)
    correo: Optional[str] = Field(None, max_length=150)
    direccion: Optional[str] = None
    moneda: Optional[str] = Field(None, max_length=10)
    facebook_url: Optional[str] = Field(None, max_length=300)
    instagram_url: Optional[str] = Field(None, max_length=300)
    tiktok_url: Optional[str] = Field(None, max_length=300)
    terms_url: Optional[str] = Field(None, max_length=300)
    privacy_url: Optional[str] = Field(None, max_length=300)

    @validator('correo')
    def validate_correo(cls, v):
        if v is not None and v.strip():
            # Validación básica de email
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, v):
                raise ValueError('Formato de email inválido')
        return v


    @validator('logo_url', 'facebook_url', 'instagram_url', 'tiktok_url', 'terms_url', 'privacy_url')
    def validate_urls(cls, v):
        if v is not None and v.strip():
            # Validación básica de URL
            url_pattern = r'^https?://.+'
            if not re.match(url_pattern, v):
                raise ValueError('URL debe comenzar con http:// o https://')
        return v

    @validator('moneda')
    def validate_moneda(cls, v):
        if v is not None and v.strip():
            # Validar códigos de moneda comunes
            valid_currencies = ['GTQ', 'USD', 'EUR', 'MXN', 'COP', 'CRC']
            if v.upper() not in valid_currencies:
                raise ValueError(f'Moneda debe ser una de: {", ".join(valid_currencies)}')
            return v.upper()
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "nombre_empresa": "CompraFácil INSSA",
                "logo_url": "https://example.com/logo.png",
                "telefono": "+502 2222-3333",
                "correo": "info@comprafacil.com.gt",
                "direccion": "Guatemala, Guatemala",
                "moneda": "GTQ",
                "facebook_url": "https://facebook.com/comprafacil",
                "instagram_url": "https://instagram.com/comprafacil",
                "tiktok_url": "https://tiktok.com/@comprafacil"
            }
        }