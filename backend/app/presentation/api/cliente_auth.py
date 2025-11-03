"""
APIs de autenticación para clientes de la tienda en línea
"""

from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
import bcrypt
import secrets

from app.core.dependencies import get_cliente_use_case
from app.core.jwt_service import jwt_service
from app.use_cases.cliente_use_cases import ClienteUseCase
from app.schemas.cliente import ClienteCreate, ClienteResponse

# Configuración JWT usando el servicio centralizado
ACCESS_TOKEN_EXPIRE_MINUTES = 30 * 24 * 60  # 30 días

router = APIRouter(prefix="/auth/cliente", tags=["Autenticación de Clientes"])
security = HTTPBearer()


# Schemas específicos para autenticación
class ClienteRegister(BaseModel):
    """Schema para registro de nuevo cliente"""
    nombres: str = Field(..., min_length=2, max_length=100, description="Nombres del cliente")
    apellidos: str = Field(..., min_length=2, max_length=100, description="Apellidos del cliente")
    email: EmailStr = Field(..., description="Email que será usado como username")
    telefono: str = Field(..., description="Teléfono del cliente")
    password: str = Field(..., min_length=6, max_length=50, description="Contraseña")


class ClienteLogin(BaseModel):
    """Schema para login de cliente"""
    email: EmailStr = Field(..., description="Email del cliente")
    password: str = Field(..., description="Contraseña")
    remember_me: bool = Field(False, description="Recordar sesión")


class TokenResponse(BaseModel):
    """Schema para respuesta de token"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    cliente: ClienteResponse


class PasswordResetRequest(BaseModel):
    """Schema para solicitud de reset de contraseña"""
    email: EmailStr = Field(..., description="Email del cliente")


class PasswordReset(BaseModel):
    """Schema para reset de contraseña"""
    token: str = Field(..., description="Token de reset")
    new_password: str = Field(..., min_length=6, max_length=50, description="Nueva contraseña")


class EmailVerification(BaseModel):
    """Schema para verificación de email"""
    token: str = Field(..., description="Token de verificación")


# Funciones auxiliares
def hash_password(password: str) -> str:
    """Hashea una contraseña usando bcrypt"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """Verifica una contraseña contra su hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crea un token JWT usando el servicio centralizado"""
    subject = data.get("sub")
    if not subject:
        raise ValueError("El campo 'sub' es requerido en los datos del token")
    
    return jwt_service.create_access_token(subject=subject, expires_delta=expires_delta)


def verify_token(token: str) -> dict:
    """Verifica un token JWT"""
    try:
        payload = jwt_service.verify_token(token)
        return payload
    except Exception as e:
        if "expired" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token expirado"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )


def generate_token() -> str:
    """Genera un token aleatorio para verificación/reset"""
    return secrets.token_urlsafe(32)


# Dependency para obtener cliente actual
async def get_current_cliente(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case)
) -> ClienteResponse:
    """Obtiene el cliente actual desde el token JWT"""
    token = credentials.credentials
    payload = verify_token(token)

    cliente_id = payload.get("sub")
    if cliente_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido"
        )

    cliente = await cliente_use_case.get_cliente_by_id(int(cliente_id))
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cliente no encontrado"
        )

    return cliente


# Endpoints de autenticación

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_cliente(
    registro_data: ClienteRegister,
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> TokenResponse:
    """
    Registrar un nuevo cliente en la tienda

    Proceso automático:
    - Crea el cliente con email único
    - Hashea la contraseña de forma segura
    - Genera token de verificación de email
    - Retorna token de acceso inmediato
    """
    # Verificar que el email no esté en uso
    cliente_existente = await cliente_use_case.get_cliente_by_email(registro_data.email)
    if cliente_existente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un cliente con este email"
        )

    # Hashear contraseña
    password_hash = hash_password(registro_data.password)

    # Crear schema de cliente
    cliente_data = ClienteCreate(
        nombres=registro_data.nombres,
        apellidos=registro_data.apellidos,
        email=registro_data.email,
        telefono=registro_data.telefono,
        # Campos opcionales con valores por defecto
        nit=None,
        dpi=None,
        fecha_nacimiento=None,
        genero=None,
        sucursal_id=None
    )

    # Crear cliente
    cliente = await cliente_use_case.create_cliente_with_auth(
        cliente_data,
        password_hash,
        email_verification_token=generate_token()
    )

    # Crear token de acceso
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(cliente.id), "email": cliente.email},
        expires_delta=access_token_expires
    )

    return TokenResponse(
        access_token=access_token,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        cliente=cliente
    )



@router.post("/login", response_model=TokenResponse)
async def login_cliente(
    login_data: ClienteLogin,
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
) -> TokenResponse:
    """
    Iniciar sesión como cliente

    Validaciones automáticas:
    - Cliente activo y no bloqueado
    - Contraseña correcta
    - Control de intentos fallidos
    """
    # Buscar cliente por email usando el repositorio directamente para obtener la entidad completa
    from app.core.dependencies import get_cliente_repository
    from app.infrastructure.repositories.cliente_repository_impl import ClienteRepositoryImpl

    # Necesitamos acceso directo al repositorio para obtener la entidad Cliente (no ClienteResponse)
    cliente_repo = cliente_use_case.cliente_repository
    cliente = await cliente_repo.get_by_email(login_data.email)

    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )

    # Verificar que puede hacer login
    if not cliente.can_login:
        if cliente.esta_bloqueado_temporalmente:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Cuenta bloqueada temporalmente por intentos fallidos"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Cuenta inactiva"
            )

    # Verificar contraseña
    if not verify_password(login_data.password, cliente.password_hash):
        # Registrar intento fallido
        await cliente_use_case.registro_intento_login_fallido(cliente.id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )

    # Login exitoso
    await cliente_use_case.registro_intento_login_exitoso(cliente.id)

    # Crear token de acceso
    expires_minutes = ACCESS_TOKEN_EXPIRE_MINUTES if login_data.remember_me else 60 * 8  # 8 horas si no recuerda
    access_token_expires = timedelta(minutes=expires_minutes)
    access_token = create_access_token(
        data={"sub": str(cliente.id), "email": cliente.email},
        expires_delta=access_token_expires
    )

    # Convertir entidad a response para el retorno
    cliente_response = cliente_use_case._cliente_to_response(cliente)

    return TokenResponse(
        access_token=access_token,
        expires_in=expires_minutes * 60,
        cliente=cliente_response
    )


@router.get("/me", response_model=ClienteResponse)
async def get_current_cliente_info(
    cliente_actual: ClienteResponse = Depends(get_current_cliente)
) -> ClienteResponse:
    """
    Obtener información del cliente actual
    """
    return cliente_actual


@router.post("/verify-email")
async def verify_email(
    verification_data: EmailVerification,
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
):
    """
    Verificar email del cliente
    """
    success = await cliente_use_case.verificar_email(verification_data.token)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token de verificación inválido o expirado"
        )

    return {"message": "Email verificado exitosamente"}


@router.post("/password-reset-request")
async def request_password_reset(
    reset_request: PasswordResetRequest,
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
):
    """
    Solicitar reset de contraseña
    """
    await cliente_use_case.solicitar_reset_password(reset_request.email)

    # Siempre retornamos success por seguridad (no revelar si el email existe)
    return {"message": "Si el email está registrado, recibirás instrucciones para resetear tu contraseña"}


@router.post("/password-reset")
async def reset_password(
    reset_data: PasswordReset,
    cliente_use_case: ClienteUseCase = Depends(get_cliente_use_case),
):
    """
    Resetear contraseña con token
    """
    password_hash = hash_password(reset_data.new_password)
    success = await cliente_use_case.reset_password(reset_data.token, password_hash)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token de reset inválido o expirado"
        )

    return {"message": "Contraseña actualizada exitosamente"}


@router.post("/logout")
async def logout_cliente(
    cliente_actual: ClienteResponse = Depends(get_current_cliente)
):
    """
    Cerrar sesión (en el frontend se debe eliminar el token)
    """
    # En implementación JWT stateless, el logout se maneja en el frontend
    # Aquí se podría implementar una blacklist de tokens si se requiere
    return {"message": "Sesión cerrada exitosamente"}