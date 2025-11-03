from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional, List
import re
import unicodedata


@dataclass
class ProductoImagen:
    """Imagen asociada a un producto"""
    producto_id: int
    url: str
    orden: int = 1
    es_principal: bool = False
    id: Optional[int] = None

    def __post_init__(self):
        if self.orden < 1:
            self.orden = 1


@dataclass 
class Producto:
    """
    Entidad de dominio para productos del catálogo.
    
    Mapea campos del Excel original:
    - CODIGO → codigo
    - PRODUCTO → nombre  
    - UNITARIO → precio_unitario (normalizado de formato "2.900,00")
    - SALDO → saldo
    - ID TIPO → tipo_id
    - ID CLASE → clase_id
    
    Usa is_status (BOOLEAN) como único indicador de estado estándar.
    """
    codigo: str
    nombre: str
    precio_unitario: Decimal
    saldo: int
    tipo_id: int
    clase_id: int
    
    # Campos opcionales con valores por defecto
    id: Optional[int] = None
    marca: Optional[str] = None
    modelo: Optional[str] = None
    slug: Optional[str] = None
    is_status: bool = True  # Estandarizado: único campo de estado

    # Campos de ofertas
    en_oferta: bool = False
    precio_oferta: Optional[Decimal] = None
    descuento_porcentaje: Optional[int] = None
    fecha_inicio_oferta: Optional[datetime] = None
    fecha_fin_oferta: Optional[datetime] = None
    
    # Metadatos de auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    deleted_by: Optional[int] = None
    
    # Relación con imágenes
    imagenes: List[ProductoImagen] = field(default_factory=list)

    def __post_init__(self):
        """Validaciones y normalizaciones post-inicialización"""
        # Validar que precio_unitario sea positivo
        if self.precio_unitario <= 0:
            raise ValueError("El precio unitario debe ser mayor a 0")
            
        # Validar que saldo sea no negativo
        if self.saldo < 0:
            raise ValueError("El saldo no puede ser negativo")
            
        # Validar formato de código
        if not re.match(r'^[A-Za-z0-9\-]+$', self.codigo):
            raise ValueError("El código solo puede contener letras, números y guiones")
            
        # Auto-generar slug si no existe
        if not self.slug:
            self.slug = self._generate_slug()

    @property
    def is_deleted(self) -> bool:
        """Verifica si el producto está eliminado (soft delete)"""
        return self.deleted_at is not None

    @property 
    def status_label(self) -> str:
        """Etiqueta de estado para UI/API responses"""
        if self.is_deleted:
            return "ELIMINADO"
        return "ACTIVO" if self.is_status else "INACTIVO"
        
    @property
    def imagen_principal(self) -> Optional[ProductoImagen]:
        """Obtiene la imagen marcada como principal"""
        for imagen in self.imagenes:
            if imagen.es_principal:
                return imagen
        # Si no hay principal pero hay imágenes, retorna la primera
        return self.imagenes[0] if self.imagenes else None

    @property
    def precio_formateado(self) -> str:
        """Precio formateado para mostrar (ej: "2,900.00")"""
        return f"{self.precio_unitario:,.2f}"

    @property
    def precio_final(self) -> Decimal:
        """Precio final considerando ofertas"""
        if self.en_oferta and self.precio_oferta:
            return self.precio_oferta
        return self.precio_unitario

    @property
    def ahorro_monto(self) -> Optional[Decimal]:
        """Monto de ahorro si está en oferta"""
        if self.en_oferta and self.precio_oferta:
            return self.precio_unitario - self.precio_oferta
        return None

    @property
    def esta_oferta_vigente(self) -> bool:
        """Verifica si la oferta está vigente según las fechas"""
        if not self.en_oferta:
            return False

        from datetime import datetime
        ahora = datetime.now()

        # Si no tiene fechas específicas, se considera vigente
        if not self.fecha_inicio_oferta and not self.fecha_fin_oferta:
            return True

        # Verificar rango de fechas
        inicio_ok = self.fecha_inicio_oferta is None or ahora >= self.fecha_inicio_oferta
        fin_ok = self.fecha_fin_oferta is None or ahora <= self.fecha_fin_oferta

        return inicio_ok and fin_ok

    def _generate_slug(self) -> str:
        """
        Genera slug automático combinando nombre + marca + modelo.
        Ejemplo: "REFRIGERADORA GU18" + "LG" + "GU18BPP" → "refrigeradora-gu18-lg-gu18bpp"
        """
        parts = [self.nombre]
        if self.marca:
            parts.append(self.marca)
        if self.modelo:
            parts.append(self.modelo)
            
        combined = " ".join(parts).lower()
        
        # Normalizar caracteres unicode (quitar tildes, etc.)
        normalized = unicodedata.normalize('NFKD', combined)
        normalized = ''.join(c for c in normalized if not unicodedata.combining(c))
        
        # Limpiar caracteres especiales y reemplazar espacios por guiones
        slug = re.sub(r'[^\w\s-]', '', normalized)
        slug = re.sub(r'[-\s]+', '-', slug)
        
        return slug.strip('-')[:200]  # Limitar longitud

    def activar(self) -> None:
        """Activa el producto (is_status = True)"""
        self.is_status = True

    def desactivar(self) -> None:
        """Desactiva el producto (is_status = False)"""
        self.is_status = False

    def agregar_imagen(self, url: str, es_principal: bool = False, orden: int = None) -> ProductoImagen:
        """Agrega una nueva imagen al producto"""
        if orden is None:
            # Asignar el siguiente orden disponible
            orden = max([img.orden for img in self.imagenes], default=0) + 1
            
        # Si esta imagen será principal, quitar la principal actual
        if es_principal:
            for img in self.imagenes:
                img.es_principal = False
                
        imagen = ProductoImagen(
            producto_id=self.id or 0,
            url=url,
            orden=orden,
            es_principal=es_principal
        )
        
        self.imagenes.append(imagen)
        return imagen

    def establecer_imagen_principal(self, imagen_id: int) -> bool:
        """Establece una imagen como principal por su ID"""
        imagen_encontrada = None
        
        for imagen in self.imagenes:
            if imagen.id == imagen_id:
                imagen_encontrada = imagen
            else:
                imagen.es_principal = False
                
        if imagen_encontrada:
            imagen_encontrada.es_principal = True
            return True
            
        return False

    def remover_imagen(self, imagen_id: int) -> bool:
        """Remueve una imagen por su ID"""
        for i, imagen in enumerate(self.imagenes):
            if imagen.id == imagen_id:
                del self.imagenes[i]
                return True
        return False

    def __eq__(self, other) -> bool:
        """Igualdad basada en ID o código si no hay ID"""
        if not isinstance(other, self.__class__):
            return False
        if self.id is not None and other.id is not None:
            return self.id == other.id
        return self.codigo == other.codigo

    @classmethod
    def from_create_data(cls, data):
        """Crea una instancia de Producto desde ProductoCreate"""
        return cls(
            codigo=data.codigo,
            nombre=data.nombre,
            marca=data.marca,
            modelo=data.modelo,
            precio_unitario=Decimal(str(data.precio_unitario)),
            saldo=data.saldo,
            tipo_id=data.tipo_id,
            clase_id=data.clase_id,
            is_status=getattr(data, 'is_status', True),
            en_oferta=getattr(data, 'en_oferta', False),
            precio_oferta=getattr(data, 'precio_oferta', None),
            descuento_porcentaje=getattr(data, 'descuento_porcentaje', None),
            fecha_inicio_oferta=getattr(data, 'fecha_inicio_oferta', None),
            fecha_fin_oferta=getattr(data, 'fecha_fin_oferta', None)
        )

    def __str__(self) -> str:
        return f"Producto({self.codigo}: {self.nombre})"

    def __repr__(self) -> str:
        return (f"Producto(id={self.id}, codigo='{self.codigo}', "
                f"nombre='{self.nombre}', precio={self.precio_unitario}, "
                f"is_status={self.is_status})")