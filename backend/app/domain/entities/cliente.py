from dataclasses import dataclass
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import Optional
import re


class GeneroEnum(str, Enum):
    MASCULINO = "masculino"
    FEMENINO = "femenino"
    OTRO = "otro"
    NO_ESPECIFICA = "no_especifica"


@dataclass
class Cliente:
    """
    Entidad de dominio para Cliente.

    Representa un cliente del sistema con validaciones de negocio específicas
    para Guatemala (formato teléfono, NIT, DPI) y reglas de crédito.
    Incluye funcionalidad de autenticación para la tienda en línea.
    """
    # Campos principales
    id: Optional[int]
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

    # Campos de autenticación
    password_hash: Optional[str]
    email_verified: bool
    email_verification_token: Optional[str]
    password_reset_token: Optional[str]
    password_reset_expires: Optional[datetime]
    last_login: Optional[datetime]
    login_attempts: int
    locked_until: Optional[datetime]

    # Estado y auditoría
    is_status: bool
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    deleted_at: Optional[datetime]
    created_by: Optional[int]
    updated_by: Optional[int]
    deleted_by: Optional[int]

    def __post_init__(self):
        """Validaciones automáticas después de la inicialización"""
        self._validar_campos_requeridos()
        self._validar_formatos()
        self._validar_reglas_credito()
        self._normalizar_campos()

    def _validar_campos_requeridos(self):
        """Valida que los campos requeridos estén presentes"""
        if not self.nombres or len(self.nombres.strip()) < 2:
            raise ValueError("Los nombres son requeridos y deben tener al menos 2 caracteres")
        
        if not self.apellidos or len(self.apellidos.strip()) < 2:
            raise ValueError("Los apellidos son requeridos y deben tener al menos 2 caracteres")
        
        if not self.telefono:
            raise ValueError("El teléfono es requerido")

    def _validar_formatos(self):
        """Valida formatos específicos para Guatemala"""
        # Validar formato de teléfono guatemalteco
        if self.telefono and not self._es_telefono_valido(self.telefono):
            raise ValueError("Formato de teléfono inválido para Guatemala")
        
        # Validar formato de email
        if self.email and not self._es_email_valido(self.email):
            raise ValueError("Formato de email inválido")
        
        # Validar DPI (debe ser exactamente 13 dígitos)
        if self.dpi and not self._es_dpi_valido(self.dpi):
            raise ValueError("El DPI debe tener exactamente 13 dígitos")

    def _validar_reglas_credito(self):
        """Valida las reglas de negocio relacionadas con crédito"""
        # Si no tiene crédito, los valores deben ser 0
        if not self.tiene_credito:
            if self.limite_credito != Decimal('0.00'):
                raise ValueError("Si no tiene crédito, el límite debe ser 0")
            if self.plazo_max_meses != 0:
                raise ValueError("Si no tiene crédito, el plazo máximo debe ser 0")
        
        # Si tiene crédito, validar límites y edad
        if self.tiene_credito:
            if self.limite_credito <= 0:
                raise ValueError("Si tiene crédito, el límite debe ser mayor a 0")
            if not (3 <= self.plazo_max_meses <= 18):
                raise ValueError("El plazo máximo debe estar entre 3 y 18 meses")
            if self.fecha_nacimiento and not self.es_mayor_de_edad:
                raise ValueError("Para tener crédito debe ser mayor de edad (18 años)")
        
        # Validar score de riesgo
        if not (0 <= self.score_riesgo <= 100):
            raise ValueError("El score de riesgo debe estar entre 0 y 100")
        
        # Si está en lista negra, no puede tener crédito
        if self.lista_negra and self.tiene_credito:
            raise ValueError("Un cliente en lista negra no puede tener crédito")
        
        # Si está inactivo, no puede tener crédito
        if not self.is_status and self.tiene_credito:
            raise ValueError("Un cliente inactivo no puede tener crédito")

    def _normalizar_campos(self):
        """Normaliza los campos según las reglas de negocio"""
        # Normalizar nombres y apellidos
        self.nombres = self.nombres.strip().title()
        self.apellidos = self.apellidos.strip().title()
        self.nombre_completo = f"{self.nombres} {self.apellidos}"
        
        # Normalizar email a minúsculas
        if self.email:
            self.email = self.email.lower().strip()
        
        # Normalizar teléfono a formato +502########
        if self.telefono:
            self.telefono = self._normalizar_telefono(self.telefono)
        
        # Normalizar NIT (aceptar CF y C/F)
        if self.nit:
            self.nit = self._normalizar_nit(self.nit)

    @staticmethod
    def _es_telefono_valido(telefono: str) -> bool:
        """Valida formato de teléfono guatemalteco"""
        # Patrones: +502########, 502########, ########
        patrones = [
            r'^\+?502[-\s]?\d{8}$',  # +502########, 502########
            r'^\d{8}$'               # ########
        ]
        return any(re.match(patron, telefono.replace(' ', '').replace('-', '')) for patron in patrones)

    @staticmethod
    def _es_email_valido(email: str) -> bool:
        """Valida formato básico de email"""
        patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(patron, email) is not None

    @staticmethod
    def _es_dpi_valido(dpi: str) -> bool:
        """Valida que el DPI tenga exactamente 13 dígitos"""
        return dpi.isdigit() and len(dpi) == 13

    @staticmethod
    def _normalizar_telefono(telefono: str) -> str:
        """Normaliza el teléfono al formato +502########"""
        # Limpiar espacios y guiones
        limpio = telefono.replace(' ', '').replace('-', '')
        
        # Si ya tiene +502, mantenerlo
        if limpio.startswith('+502'):
            return limpio
        
        # Si tiene 502 al inicio, agregar +
        if limpio.startswith('502'):
            return f'+{limpio}'
        
        # Si solo tiene 8 dígitos, agregar +502
        if len(limpio) == 8 and limpio.isdigit():
            return f'+502{limpio}'
        
        # Retornar como está si no coincide con ningún patrón
        return telefono

    @staticmethod
    def _normalizar_nit(nit: str) -> str:
        """Normaliza el NIT, convirtiendo CF y C/F a CF"""
        nit_limpio = nit.strip().upper()
        if nit_limpio in ['CF', 'C/F', 'C.F']:
            return 'CF'
        return nit_limpio

    # Propiedades de negocio
    @property
    def es_mayor_de_edad(self) -> bool:
        """Verifica si el cliente es mayor de edad (18 años)"""
        if not self.fecha_nacimiento:
            return True  # Si no tiene fecha, asumimos que es mayor
        
        today = date.today()
        edad = today.year - self.fecha_nacimiento.year
        
        # Ajustar si no ha cumplido años este año
        if (today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day):
            edad -= 1
        
        return edad >= 18

    @property
    def puede_solicitar_credito(self) -> bool:
        """Verifica si el cliente puede solicitar crédito"""
        return (
            self.is_status and 
            not self.lista_negra and 
            self.es_mayor_de_edad
        )

    @property
    def esta_bloqueado_para_credito(self) -> bool:
        """Verifica si el cliente está bloqueado para operaciones de crédito"""
        return self.lista_negra or not self.is_status

    @classmethod
    def create_new(
        cls,
        nombres: str,
        apellidos: str,
        telefono: str,
        email: Optional[str] = None,
        nit: Optional[str] = None,
        dpi: Optional[str] = None,
        fecha_nacimiento: Optional[date] = None,
        genero: Optional[GeneroEnum] = None,
        sucursal_id: Optional[int] = None,
        created_by: Optional[int] = None
    ) -> 'Cliente':
        """
        Factory method para crear un nuevo cliente con valores por defecto.
        El código será generado automáticamente en el repositorio.
        """
        return cls(
            id=None,
            codigo="",  # Se generará automáticamente
            nombres=nombres,
            apellidos=apellidos,
            nombre_completo="",  # Se calculará automáticamente
            email=email,
            telefono=telefono,
            nit=nit,
            dpi=dpi,
            fecha_nacimiento=fecha_nacimiento,
            genero=genero,
            tiene_credito=False,
            limite_credito=Decimal('0.00'),
            plazo_max_meses=0,
            score_riesgo=50,  # Score neutro por defecto
            lista_negra=False,
            sucursal_id=sucursal_id,
            # Campos de autenticación
            password_hash=None,
            email_verified=False,
            email_verification_token=None,
            password_reset_token=None,
            password_reset_expires=None,
            last_login=None,
            login_attempts=0,
            locked_until=None,
            # Estado y auditoría
            is_status=True,
            created_at=None,
            updated_at=None,
            deleted_at=None,
            created_by=created_by,
            updated_by=None,
            deleted_by=None
        )

    def actualizar_credito(
        self,
        limite_credito: Decimal,
        plazo_max_meses: int,
        updated_by: Optional[int] = None
    ) -> None:
        """Actualiza la configuración de crédito del cliente"""
        if not self.puede_solicitar_credito:
            raise ValueError("Este cliente no puede tener crédito")
        
        self.tiene_credito = True
        self.limite_credito = limite_credito
        self.plazo_max_meses = plazo_max_meses
        self.updated_by = updated_by
        
        # Re-validar después de la actualización
        self._validar_reglas_credito()

    def desactivar_credito(self, updated_by: Optional[int] = None) -> None:
        """Desactiva el crédito del cliente"""
        self.tiene_credito = False
        self.limite_credito = Decimal('0.00')
        self.plazo_max_meses = 0
        self.updated_by = updated_by

    def agregar_a_lista_negra(self, updated_by: Optional[int] = None) -> None:
        """Agrega el cliente a la lista negra y desactiva su crédito"""
        self.lista_negra = True
        if self.tiene_credito:
            self.desactivar_credito(updated_by)
        self.updated_by = updated_by

    def quitar_de_lista_negra(self, updated_by: Optional[int] = None) -> None:
        """Quita el cliente de la lista negra"""
        self.lista_negra = False
        self.updated_by = updated_by

    def activar(self, updated_by: Optional[int] = None) -> None:
        """Activa el cliente"""
        self.is_status = True
        self.updated_by = updated_by

    def desactivar(self, updated_by: Optional[int] = None) -> None:
        """Desactiva el cliente y su crédito si lo tiene"""
        self.is_status = False
        if self.tiene_credito:
            self.desactivar_credito(updated_by)
        self.updated_by = updated_by

    # Métodos de autenticación
    @property
    def can_login(self) -> bool:
        """Verifica si el cliente puede hacer login"""
        return (
            self.is_status and
            self.password_hash is not None and
            not self.esta_bloqueado_temporalmente
        )

    @property
    def esta_bloqueado_temporalmente(self) -> bool:
        """Verifica si el cliente está bloqueado temporalmente por intentos fallidos"""
        if not self.locked_until:
            return False
        return datetime.now() < self.locked_until

    @property
    def necesita_verificar_email(self) -> bool:
        """Verifica si el cliente necesita verificar su email"""
        return self.email is not None and not self.email_verified

    def establecer_password(self, password_hash: str) -> None:
        """Establece el hash de la contraseña"""
        self.password_hash = password_hash

    def registro_intento_login_exitoso(self) -> None:
        """Registra un login exitoso"""
        self.last_login = datetime.now()
        self.login_attempts = 0
        self.locked_until = None

    def registro_intento_login_fallido(self) -> None:
        """Registra un intento de login fallido"""
        self.login_attempts += 1

        # Bloquear temporalmente después de 5 intentos fallidos
        if self.login_attempts >= 5:
            from datetime import timedelta
            self.locked_until = datetime.now() + timedelta(minutes=15)

    def verificar_email(self) -> None:
        """Marca el email como verificado"""
        self.email_verified = True
        self.email_verification_token = None

    def generar_token_verificacion(self, token: str) -> None:
        """Establece el token de verificación de email"""
        self.email_verification_token = token

    def generar_token_reset_password(self, token: str, expires_in_hours: int = 24) -> None:
        """Establece el token de reset de contraseña"""
        from datetime import timedelta
        self.password_reset_token = token
        self.password_reset_expires = datetime.now() + timedelta(hours=expires_in_hours)

    def limpiar_token_reset_password(self) -> None:
        """Limpia el token de reset de contraseña"""
        self.password_reset_token = None
        self.password_reset_expires = None

    @property
    def token_reset_valido(self) -> bool:
        """Verifica si el token de reset es válido"""
        if not self.password_reset_token or not self.password_reset_expires:
            return False
        return datetime.now() < self.password_reset_expires