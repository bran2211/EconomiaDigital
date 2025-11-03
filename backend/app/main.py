from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.exception_handlers import validation_exception_handler
from app.core.logging import setup_logging
from app.presentation.api.auth import router as auth_router
from app.presentation.api.branches import router as branches_router
from app.presentation.api.health import router as health_router
from app.presentation.api.protected import router as protected_router
from app.presentation.api.users import router as users_router
from app.presentation.api.tipos import router as tipos_router
from app.presentation.api.clases import router as clases_router
from app.presentation.api.productos import router as productos_router
from app.presentation.api.stock import router as stock_router
from app.presentation.api.clientes import router as clientes_router
from app.presentation.api.proveedores import router as proveedores_router
from app.presentation.api.cajas import router as cajas_router
from app.presentation.api.transacciones import router as transacciones_router
from app.presentation.api.ventas import router as ventas_router
from app.presentation.api.compras import router as compras_router
from app.presentation.api.public import router as public_router
from app.presentation.api.cliente_auth import router as cliente_auth_router
from app.presentation.api.carrito import router as carrito_router
from app.presentation.api.checkout import router as checkout_router
from app.presentation.api.configuraciones import router as configuraciones_router
from app.presentation.api.pedidos import router as pedidos_router
from app.presentation.api.reportes import router as reportes_router
from app.presentation.api.notificaciones import router as notificaciones_router
from app.presentation.api.umbrales_stock import router as umbrales_stock_router
from app.presentation.api.roles import router as roles_router
from app.presentation.api.permissions import router as permissions_router
from app.presentation.api.role_permissions import router as role_permissions_router
from app.presentation.api.devoluciones import router as devoluciones_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    yield


app = FastAPI(
    title="API CompraFácil",
    description="Backend de e-commerce con Arquitectura Limpia",
    version="0.1.0",
    lifespan=lifespan,
)

# Manejadores de excepciones personalizados
app.add_exception_handler(RequestValidationError, validation_exception_handler)

# Middleware para manejar headers de proxy (X-Forwarded-Proto, X-Forwarded-Host)
class ProxyHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Si viene detrás de un proxy HTTPS, usar el esquema correcto
        forwarded_proto = request.headers.get("x-forwarded-proto")
        if forwarded_proto:
            request.scope["scheme"] = forwarded_proto

        forwarded_host = request.headers.get("x-forwarded-host")
        if forwarded_host:
            request.scope["server"] = (forwarded_host, None)

        response = await call_next(request)
        return response

app.add_middleware(ProxyHeadersMiddleware)

# CORS Configuration - Allow requests from frontend (configurable via .env)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "Origin",
        "X-Requested-With",
        "Access-Control-Request-Method",
        "Access-Control-Request-Headers",
    ],
    expose_headers=["*"],
    max_age=3600,
)

# Configurar archivos estáticos para imágenes de productos
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(health_router)
app.include_router(public_router)  # APIs públicas primero (sin autenticación)
app.include_router(configuraciones_router)  # Configuraciones del sistema (público para lectura)
app.include_router(cliente_auth_router)  # Autenticación de clientes (sin auth previa)
app.include_router(carrito_router)  # Carrito de compras (requiere auth de cliente)
app.include_router(checkout_router)  # Checkout y pedidos (requiere auth de cliente)
app.include_router(pedidos_router)  # Gestión administrativa de pedidos
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(branches_router)
app.include_router(tipos_router)
app.include_router(clases_router)
app.include_router(productos_router)
app.include_router(stock_router)
app.include_router(clientes_router)
app.include_router(proveedores_router)
app.include_router(cajas_router)
app.include_router(transacciones_router)
app.include_router(ventas_router)
app.include_router(compras_router)
app.include_router(devoluciones_router)
app.include_router(reportes_router)
app.include_router(notificaciones_router)
app.include_router(umbrales_stock_router)
app.include_router(roles_router)
app.include_router(permissions_router)
app.include_router(role_permissions_router)
app.include_router(protected_router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.app_port,
        reload=settings.app_env == "development",
    )