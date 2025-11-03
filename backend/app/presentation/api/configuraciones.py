import logging
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_database, get_current_user
from app.core.permissions import require_permission
from app.domain.entities.user import User
from app.schemas.configuracion import ConfiguracionOut, ConfiguracionUpdate
from app.use_cases.configuracion_use_cases import ConfiguracionUseCases
from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl
from app.infrastructure.s3_storage import get_s3_storage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/configuraciones", tags=["configuraciones"])


def get_configuracion_use_cases(db: AsyncSession = Depends(get_database)) -> ConfiguracionUseCases:
    """Dependency para obtener los casos de uso de configuración"""
    configuracion_repo = ConfiguracionRepositoryImpl(db)
    return ConfiguracionUseCases(configuracion_repo)


@router.get("/", response_model=ConfiguracionOut)
async def get_configuracion(
    use_cases: ConfiguracionUseCases = Depends(get_configuracion_use_cases)
):
    """
    Obtener la configuración global del sistema.

    Este endpoint siempre retorna una configuración válida,
    creando una por defecto si no existe.
    """
    try:
        config = await use_cases.get_configuracion()
        return config

    except Exception as e:
        logger.error(f"Error en endpoint get_configuracion: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")


@router.options("/")
async def options_configuracion():
    """Handle CORS preflight for PATCH requests"""
    return {}


@router.patch("/", response_model=ConfiguracionOut)
@require_permission("configuracion.update", "admin.access")
async def update_configuracion(
    data: ConfiguracionUpdate,
    current_user: User = Depends(get_current_user),
    use_cases: ConfiguracionUseCases = Depends(get_configuracion_use_cases)
):
    """
    Actualizar la configuración global del sistema.

    Solo actualiza los campos enviados en el request.
    Requiere permiso: configuracion.update o admin.access
    """
    try:
        # Log de debugging
        logger.info(f"🔧 Intentando actualizar configuración - Usuario: {current_user.username} (ID: {current_user.id}), Role: {current_user.role}")
        logger.info(f"📝 Datos a actualizar: {data.model_dump(exclude_unset=True)}")

        updated_config = await use_cases.update_configuracion(data)
        logger.info(f"✅ Configuración actualizada por {current_user.username}: ID={updated_config.id}")
        return updated_config

    except ValueError as e:
        logger.warning(f"⚠️ Error de validación en update_configuracion: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Error en endpoint update_configuracion: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")


@router.post("/upload-logo")
@require_permission("configuracion.update", "admin.access")
async def upload_logo(
    logo: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Subir logo a MinIO S3 y retornar la URL.

    Acepta archivos de imagen y los guarda en MinIO con un nombre único.
    Requiere permiso: configuracion.update o admin.access
    """
    try:
        # Validar tipo de archivo
        if not logo.content_type or not logo.content_type.startswith('image/'):
            raise HTTPException(
                status_code=400,
                detail="Solo se permiten archivos de imagen (PNG, JPG, SVG, etc.)"
            )

        # Subir a MinIO usando el servicio S3
        s3_storage = get_s3_storage()
        logo_url = await s3_storage.upload_file(
            file=logo,
            codigo_producto="logos"  # Usar "logos" como prefijo para organizarlos
        )

        logger.info(f"Logo subido por {current_user.username}: {logo.filename} -> {logo_url}")

        return {"logo_url": logo_url}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error en upload_logo: {e}")
        raise HTTPException(status_code=500, detail=f"Error al subir logo: {str(e)}")


@router.get("/historial")
async def get_historial_configuracion(
    limit: int = 50,
    use_cases: ConfiguracionUseCases = Depends(get_configuracion_use_cases)
):
    """
    Obtener historial de cambios de configuración.

    Retorna los últimos cambios realizados en la configuración del sistema.
    """
    try:
        # Por ahora obtenemos el historial directamente del repositorio
        # En el futuro esto debería ir en los use cases
        configuracion_repo = use_cases.configuracion_repo
        historial = await configuracion_repo.get_historial(limit=limit)

        return {"historial": historial}

    except Exception as e:
        logger.error(f"Error en endpoint get_historial_configuracion: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")