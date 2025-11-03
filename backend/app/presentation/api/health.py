from fastapi import APIRouter

from app.schemas.health import HealthResponse
from app.core.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/debug/cors")
async def debug_cors():
    """Endpoint de debug para verificar configuración de CORS"""
    return {
        "cors_origins_raw": settings.cors_origins,
        "cors_origins_list": settings.cors_origins_list,
        "app_env": settings.app_env,
    }