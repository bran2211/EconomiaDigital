from datetime import datetime
from typing import Optional


class Configuracion:
    """Entidad que representa la configuración global del sistema"""

    def __init__(
        self,
        id: Optional[int] = None,
        nombre_empresa: str = "",
        logo_url: Optional[str] = None,
        telefono: Optional[str] = None,
        correo: Optional[str] = None,
        direccion: Optional[str] = None,
        moneda: str = "GTQ",
        facebook_url: Optional[str] = None,
        instagram_url: Optional[str] = None,
        tiktok_url: Optional[str] = None,
        terms_url: Optional[str] = None,
        privacy_url: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id
        self.nombre_empresa = nombre_empresa
        self.logo_url = logo_url
        self.telefono = telefono
        self.correo = correo
        self.direccion = direccion
        self.moneda = moneda
        self.facebook_url = facebook_url
        self.instagram_url = instagram_url
        self.tiktok_url = tiktok_url
        self.terms_url = terms_url
        self.privacy_url = privacy_url
        self.created_at = created_at
        self.updated_at = updated_at

    def __repr__(self):
        return f"<Configuracion(id={self.id}, nombre_empresa='{self.nombre_empresa}')>"

    def __eq__(self, other):
        if not isinstance(other, Configuracion):
            return False
        return self.id == other.id and self.nombre_empresa == other.nombre_empresa