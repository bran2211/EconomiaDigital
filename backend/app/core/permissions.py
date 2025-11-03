from functools import wraps
import inspect
from typing import Any, Callable

from fastapi import Depends, HTTPException, status

from app.core.dependencies import get_current_user, get_authorization_service
from app.core.authorization_service import AuthorizationService
from app.domain.entities.user import User

Endpoint = Callable[..., Any]


async def _verify_permissions(
    permissions: tuple[str, ...],
    current_user: User,
    auth_service: AuthorizationService,
) -> User:
    """Ensure the current user has at least one of the required permissions."""
    import logging
    logger = logging.getLogger(__name__)

    if not permissions:
        return current_user

    logger.info(f"🔐 Verificando permisos para usuario: {current_user.username} (ID: {current_user.id}), Role: {current_user.role}")
    logger.info(f"🔑 Permisos requeridos: {permissions}")

    has_permission = await auth_service.user_has_any_permission(
        current_user,
        list(permissions),
    )

    logger.info(f"🎯 Usuario tiene permiso: {has_permission}")

    if not has_permission:
        logger.warning(f"❌ PERMISO DENEGADO para {current_user.username}. Requiere uno de: {', '.join(permissions)}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"No tienes permisos para realizar esta acción. Se requiere uno de: {', '.join(permissions)}",
        )

    return current_user


def require_permission(*permissions: str) -> Callable[[Endpoint], Endpoint]:
    """
    Decorator that validates the current user has at least one of the given permissions.

    This preserves backward compatibility with legacy routes that used this decorator,
    while internally relying on the dependency helpers defined in `core.dependencies`.
    """

    def decorator(endpoint: Endpoint) -> Endpoint:
        signature = inspect.signature(endpoint)

        permission_user_param = inspect.Parameter(
            "_permission_user",
            kind=inspect.Parameter.KEYWORD_ONLY,
            default=Depends(get_current_user),
            annotation=User,
        )
        permission_service_param = inspect.Parameter(
            "_permission_service",
            kind=inspect.Parameter.KEYWORD_ONLY,
            default=Depends(get_authorization_service),
            annotation=AuthorizationService,
        )

        new_signature = signature.replace(
            parameters=list(signature.parameters.values())
            + [permission_user_param, permission_service_param]
        )

        @wraps(endpoint)
        async def wrapper(*args: Any, **kwargs: Any):
            current_user: User = kwargs.pop("_permission_user")
            auth_service: AuthorizationService = kwargs.pop("_permission_service")

            await _verify_permissions(permissions, current_user, auth_service)

            result = endpoint(*args, **kwargs)
            if inspect.isawaitable(result):
                return await result  # type: ignore[arg-type]
            return result

        wrapper.__signature__ = new_signature  # type: ignore[attr-defined]
        return wrapper  # type: ignore[return-value]

    return decorator
