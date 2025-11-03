from typing import Generator, List, Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_service import auth_service
from app.core.database import AsyncSessionLocal
from app.core.jwt_service import jwt_service
from app.core.authorization_service import AuthorizationService
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from app.infrastructure.repositories.branch_repository_impl import BranchRepositoryImpl
from app.domain.repositories.branch_repository import BranchRepository
from app.domain.repositories.tipo_categoria_repository import TipoCategoriaRepository
from app.infrastructure.repositories.tipo_categoria_repository_impl import TipoCategoriaRepositoryImpl
from app.domain.repositories.clase_categoria_repository import ClaseCategoriaRepository
from app.infrastructure.repositories.clase_categoria_repository_impl import ClaseCategoriaRepositoryImpl
from app.domain.repositories.producto_repository import ProductoRepository
from app.infrastructure.repositories.producto_repository_impl import ProductoRepositoryImpl
from app.use_cases.producto_use_cases import ProductoUseCases
from app.domain.repositories.producto_stock_repository import ProductoStockRepository
from app.infrastructure.repositories.producto_stock_repository_impl import ProductoStockRepositoryImpl
from app.use_cases.producto_stock_use_cases import ProductoStockUseCases
from app.domain.repositories.cliente_repository import ClienteRepository
from app.infrastructure.repositories.cliente_repository_impl import ClienteRepositoryImpl
from app.use_cases.cliente_use_cases import ClienteUseCase
from app.use_cases.branch_use_cases import BranchUseCase
from app.domain.repositories.proveedor_repository import ProveedorRepository
from app.infrastructure.repositories.proveedor_repository_impl import ProveedorRepositoryImpl
from app.use_cases.proveedor_use_cases import ProveedorUseCase
from app.domain.repositories.caja_repository import CajaRepository
from app.infrastructure.repositories.caja_repository_impl import CajaRepositoryImpl
from app.domain.repositories.movimiento_inventario_repository import MovimientoInventarioRepository
from app.infrastructure.repositories.movimiento_inventario_repository_impl import MovimientoInventarioRepositoryImpl
from app.use_cases.kardex_use_cases import KardexUseCases
from app.domain.repositories.transaccion_repository import TransaccionRepository
from app.infrastructure.repositories.transaccion_repository_impl import TransaccionRepositoryImpl
from app.use_cases.transaccion_use_cases import TransaccionUseCases
from app.domain.repositories.venta_repository import VentaRepository, DetalleVentaRepository
from app.infrastructure.repositories.venta_repository_impl import VentaRepositoryImpl, DetalleVentaRepositoryImpl
from app.use_cases.venta_use_cases import VentaUseCase, DetalleVentaUseCase
from app.domain.repositories.compra_repository import CompraRepository, DetalleCompraRepository
from app.infrastructure.repositories.compra_repository_impl import CompraRepositoryImpl, DetalleCompraRepositoryImpl
from app.use_cases.compra_use_cases import CompraUseCase, DetalleCompraUseCase
from app.domain.repositories.carrito_repository import CarritoRepository
from app.infrastructure.repositories.carrito_repository_impl import CarritoRepositoryImpl
from app.use_cases.carrito_use_cases import CarritoUseCases
from app.domain.repositories.pedido_repository import PedidoRepository, PedidoItemRepository, ComprobanteRepository
from app.infrastructure.repositories.pedido_repository_impl import PedidoRepositoryImpl, PedidoItemRepositoryImpl, ComprobanteRepositoryImpl
from app.use_cases.pedido_use_cases import PedidoUseCase, ComprobanteUseCase, PedidoInventarioUseCase
from app.use_cases.stock_validation_service import StockValidationService
from app.use_cases.transaccion_service import TransaccionService
from app.domain.repositories.configuracion_repository import ConfiguracionRepository
from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl

security = HTTPBearer()


async def get_database() -> Generator[AsyncSession, None, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_user_repository(
    db: AsyncSession = Depends(get_database),
) -> UserRepository:
    return UserRepositoryImpl(db)


def get_branch_repository(
    db: AsyncSession = Depends(get_database),
) -> BranchRepository:
    return BranchRepositoryImpl(db)


def get_tipo_categoria_repository(
    db: AsyncSession = Depends(get_database),
) -> TipoCategoriaRepository:
    return TipoCategoriaRepositoryImpl(db)


def get_clase_categoria_repository(
    db: AsyncSession = Depends(get_database),
) -> ClaseCategoriaRepository:
    return ClaseCategoriaRepositoryImpl(db)


def get_producto_repository(
    db: AsyncSession = Depends(get_database),
) -> ProductoRepository:
    return ProductoRepositoryImpl(db)


def get_producto_stock_repository(
    db: AsyncSession = Depends(get_database),
) -> ProductoStockRepository:
    return ProductoStockRepositoryImpl(db)


def get_producto_use_cases(
    producto_repository: ProductoRepository = Depends(get_producto_repository),
    branch_repository: BranchRepository = Depends(get_branch_repository),
    producto_stock_repository: ProductoStockRepository = Depends(get_producto_stock_repository),
) -> ProductoUseCases:
    return ProductoUseCases(producto_repository, branch_repository, producto_stock_repository)


def get_producto_stock_use_cases(
    stock_repository: ProductoStockRepository = Depends(get_producto_stock_repository),
) -> ProductoStockUseCases:
    return ProductoStockUseCases(stock_repository)


def get_cliente_repository(
    db: AsyncSession = Depends(get_database),
) -> ClienteRepository:
    return ClienteRepositoryImpl(db)


def get_cliente_use_case(
    cliente_repository: ClienteRepository = Depends(get_cliente_repository),
) -> ClienteUseCase:
    return ClienteUseCase(cliente_repository)


def get_branch_use_case(
    branch_repository: BranchRepository = Depends(get_branch_repository),
    user_repository: UserRepository = Depends(get_user_repository),
) -> BranchUseCase:
    return BranchUseCase(branch_repository, user_repository)


def get_proveedor_repository(
    db: AsyncSession = Depends(get_database),
) -> ProveedorRepository:
    return ProveedorRepositoryImpl(db)


def get_proveedor_use_case(
    proveedor_repository: ProveedorRepository = Depends(get_proveedor_repository),
) -> ProveedorUseCase:
    return ProveedorUseCase(proveedor_repository)


def get_caja_repository(
    db: AsyncSession = Depends(get_database),
) -> CajaRepository:
    return CajaRepositoryImpl(db)


def get_configuracion_repository(
    db: AsyncSession = Depends(get_database),
) -> ConfiguracionRepository:
    return ConfiguracionRepositoryImpl(db)


def get_movimiento_inventario_repository(
    db: AsyncSession = Depends(get_database),
) -> MovimientoInventarioRepository:
    return MovimientoInventarioRepositoryImpl(db)


def get_kardex_use_cases(
    movimiento_repository: MovimientoInventarioRepository = Depends(get_movimiento_inventario_repository),
    producto_repository: ProductoRepository = Depends(get_producto_repository),
    branch_repository: BranchRepository = Depends(get_branch_repository),
    session: AsyncSession = Depends(get_database),
) -> KardexUseCases:
    return KardexUseCases(movimiento_repository, producto_repository, branch_repository, session)


def get_transaccion_repository(
    db: AsyncSession = Depends(get_database),
) -> TransaccionRepository:
    return TransaccionRepositoryImpl(db)


def get_transaccion_use_cases(
    transaccion_repository: TransaccionRepository = Depends(get_transaccion_repository),
) -> TransaccionUseCases:
    return TransaccionUseCases(transaccion_repository)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user_repository: UserRepository = Depends(get_user_repository),
) -> User:
    """Get current authenticated user"""
    import logging
    logger = logging.getLogger(__name__)

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        logger.info("🔓 Intentando obtener usuario actual desde token")
        token = credentials.credentials
        payload = jwt_service.verify_token(token)

        user_id: str = payload.get("sub")
        token_type: str = payload.get("type")
        jti: str = payload.get("jti")

        logger.info(f"🎫 Token verificado - User ID: {user_id}, Type: {token_type}")

        if user_id is None or token_type != "access":
            logger.warning("⚠️ Token inválido: user_id o type incorrecto")
            raise credentials_exception

        # Check if token is blacklisted
        if auth_service.is_token_blacklisted(jti):
            logger.warning(f"⚠️ Token blacklisted: {jti}")
            raise credentials_exception

    except JWTError as e:
        logger.error(f"❌ Error verificando JWT: {e}")
        raise credentials_exception

    user = await user_repository.get_by_id(int(user_id))
    if user is None:
        logger.warning(f"⚠️ Usuario no encontrado: {user_id}")
        raise credentials_exception

    if not user.is_active:
        logger.warning(f"⚠️ Usuario inactivo: {user.username}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Usuario inactivo"
        )

    logger.info(f"✅ Usuario autenticado: {user.username} (ID: {user.id})")
    return user


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Get current active user"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Usuario inactivo")
    return current_user


# ========================
# DEPENDENCIAS DE VENTAS
# ========================

def get_venta_repository(
    db: AsyncSession = Depends(get_database),
) -> VentaRepository:
    return VentaRepositoryImpl(db)


def get_detalle_venta_repository(
    db: AsyncSession = Depends(get_database),
) -> DetalleVentaRepository:
    return DetalleVentaRepositoryImpl(db)


def get_venta_use_case(
    venta_repository: VentaRepository = Depends(get_venta_repository),
    detalle_repository: DetalleVentaRepository = Depends(get_detalle_venta_repository),
) -> VentaUseCase:
    return VentaUseCase(venta_repository, detalle_repository)


def get_detalle_venta_use_case(
    detalle_repository: DetalleVentaRepository = Depends(get_detalle_venta_repository),
) -> DetalleVentaUseCase:
    return DetalleVentaUseCase(detalle_repository)


# ========================
# DEPENDENCIAS DE COMPRAS
# ========================

def get_compra_repository(
    db: AsyncSession = Depends(get_database),
) -> CompraRepository:
    return CompraRepositoryImpl(db)


def get_detalle_compra_repository(
    db: AsyncSession = Depends(get_database),
) -> DetalleCompraRepository:
    return DetalleCompraRepositoryImpl(db)


def get_compra_use_case(
    compra_repository: CompraRepository = Depends(get_compra_repository),
    detalle_repository: DetalleCompraRepository = Depends(get_detalle_compra_repository),
) -> CompraUseCase:
    return CompraUseCase(compra_repository, detalle_repository)


def get_detalle_compra_use_case(
    detalle_repository: DetalleCompraRepository = Depends(get_detalle_compra_repository),
) -> DetalleCompraUseCase:
    return DetalleCompraUseCase(detalle_repository)


# ========================
# DEPENDENCIAS DE CARRITO
# ========================

def get_carrito_repository(
    db: AsyncSession = Depends(get_database),
) -> CarritoRepository:
    return CarritoRepositoryImpl(db)


def get_carrito_use_cases(
    carrito_repository: CarritoRepository = Depends(get_carrito_repository),
    cliente_repository: ClienteRepository = Depends(get_cliente_repository),
    producto_repository: ProductoRepository = Depends(get_producto_repository),
) -> CarritoUseCases:
    return CarritoUseCases(carrito_repository, cliente_repository, producto_repository)


# ========================
# DEPENDENCIAS DE PEDIDOS
# ========================

def get_pedido_repository(
    db: AsyncSession = Depends(get_database),
) -> PedidoRepository:
    return PedidoRepositoryImpl(db)


def get_pedido_item_repository(
    db: AsyncSession = Depends(get_database),
) -> PedidoItemRepository:
    return PedidoItemRepositoryImpl(db)


def get_comprobante_repository(
    db: AsyncSession = Depends(get_database),
) -> ComprobanteRepository:
    return ComprobanteRepositoryImpl(db)


def get_pedido_use_case(
    pedido_repository: PedidoRepository = Depends(get_pedido_repository),
    item_repository: PedidoItemRepository = Depends(get_pedido_item_repository),
    carrito_repository: CarritoRepository = Depends(get_carrito_repository),
) -> PedidoUseCase:
    return PedidoUseCase(pedido_repository, item_repository, carrito_repository)


def get_comprobante_use_case(
    comprobante_repository: ComprobanteRepository = Depends(get_comprobante_repository),
    pedido_repository: PedidoRepository = Depends(get_pedido_repository),
) -> ComprobanteUseCase:
    return ComprobanteUseCase(comprobante_repository, pedido_repository)


# ========================
# DEPENDENCIAS DE NUEVOS SERVICIOS
# ========================

def get_pedido_inventario_use_case(
    pedido_repository: PedidoRepository = Depends(get_pedido_repository),
    item_repository: PedidoItemRepository = Depends(get_pedido_item_repository),
    carrito_repository: CarritoRepository = Depends(get_carrito_repository),
    producto_repository: ProductoRepository = Depends(get_producto_repository),
    venta_repository: VentaRepository = Depends(get_venta_repository),
) -> PedidoInventarioUseCase:
    return PedidoInventarioUseCase(
        pedido_repository,
        item_repository,
        carrito_repository,
        producto_repository,
        venta_repository
    )


def get_stock_validation_service(
    producto_repository: ProductoRepository = Depends(get_producto_repository),
    carrito_repository: CarritoRepository = Depends(get_carrito_repository),
) -> StockValidationService:
    return StockValidationService(producto_repository, carrito_repository)


def get_transaccion_service(
    db: AsyncSession = Depends(get_database),
    pedido_repository: PedidoRepository = Depends(get_pedido_repository),
    item_repository: PedidoItemRepository = Depends(get_pedido_item_repository),
    producto_repository: ProductoRepository = Depends(get_producto_repository),
    venta_repository: VentaRepository = Depends(get_venta_repository),
    carrito_repository: CarritoRepository = Depends(get_carrito_repository),
) -> TransaccionService:
    return TransaccionService(
        db,
        pedido_repository,
        item_repository,
        producto_repository,
        venta_repository,
        carrito_repository
    )


# ========================
# DEPENDENCIAS DE AUTORIZACIÓN
# ========================

def get_authorization_service(
    db: AsyncSession = Depends(get_database),
) -> AuthorizationService:
    """Obtener servicio de autorización"""
    return AuthorizationService(db)


def require_permission(*permissions: str) -> Callable:
    """
    Dependency factory para validar que el usuario tenga al menos uno de los permisos especificados

    Uso:
        @router.get("/users", dependencies=[Depends(require_permission("users.read"))])
        @router.post("/users", dependencies=[Depends(require_permission("users.create", "users.admin"))])

    Args:
        *permissions: Uno o más permisos requeridos en formato "resource.action"

    Returns:
        Dependency function que valida los permisos
    """
    async def permission_checker(
        current_user: User = Depends(get_current_user),
        auth_service: AuthorizationService = Depends(get_authorization_service),
    ) -> User:
        """Verificar que el usuario tenga al menos uno de los permisos"""
        if not permissions:
            return current_user

        # Verificar si tiene alguno de los permisos
        has_permission = await auth_service.user_has_any_permission(
            current_user,
            list(permissions)
        )

        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No tienes permisos para realizar esta acción. Se requiere uno de: {', '.join(permissions)}"
            )

        return current_user

    return permission_checker


def require_all_permissions(*permissions: str) -> Callable:
    """
    Dependency factory para validar que el usuario tenga TODOS los permisos especificados

    Uso:
        @router.post("/critical", dependencies=[Depends(require_all_permissions("admin.access", "superuser.access"))])

    Args:
        *permissions: Permisos requeridos en formato "resource.action"

    Returns:
        Dependency function que valida los permisos
    """
    async def permission_checker(
        current_user: User = Depends(get_current_user),
        auth_service: AuthorizationService = Depends(get_authorization_service),
    ) -> User:
        """Verificar que el usuario tenga todos los permisos"""
        if not permissions:
            return current_user

        # Verificar si tiene todos los permisos
        has_all = await auth_service.user_has_all_permissions(
            current_user,
            list(permissions)
        )

        if not has_all:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No tienes todos los permisos necesarios. Se requieren: {', '.join(permissions)}"
            )

        return current_user

    return permission_checker