import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_database, get_current_user
from app.domain.entities.user import User
from app.domain.entities.notificacion import RolNotificacion
from app.schemas.notificacion import (
    NotificacionCreate,
    NotificacionOut,
    NotificacionListResponse,
    NotificacionCountResponse
)
from app.infrastructure.repositories.notificacion_repository_impl import NotificacionRepositoryImpl

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notificaciones", tags=["notificaciones"])


def get_notificacion_repository(db: AsyncSession = Depends(get_database)):
    """Dependency para obtener el repositorio de notificaciones"""
    return NotificacionRepositoryImpl(db)


@router.get("/", response_model=NotificacionListResponse)
async def get_notificaciones_usuario(
    solo_no_leidas: bool = Query(False, description="Solo mostrar notificaciones no leídas"),
    limit: int = Query(100, ge=1, le=500, description="Número máximo de notificaciones"),
    offset: int = Query(0, ge=0, description="Desplazamiento para paginación"),
    current_user: User = Depends(get_current_user),
    notif_repo = Depends(get_notificacion_repository)
):
    """
    Obtener notificaciones del usuario actual.

    Retorna:
    - Notificaciones dirigidas específicamente al usuario
    - Notificaciones dirigidas al rol del usuario
    """
    try:
        # Obtener notificaciones del usuario específico
        notifs_usuario = await notif_repo.get_by_usuario(
            usuario_id=current_user.id,
            solo_no_leidas=solo_no_leidas,
            limit=limit,
            offset=offset
        )

        # Obtener notificaciones del rol del usuario
        # Mapear el rol del usuario al enum de notificación
        # current_user.role.name devuelve el enum en minúsculas: "admin", "manager", "sales"
        rol_map = {
            "admin": RolNotificacion.ADMIN,
            "manager": RolNotificacion.MANAGER,
            "sales": RolNotificacion.SALES
        }
        rol_notificacion = rol_map.get(current_user.role.name.lower(), RolNotificacion.SALES)
        logger.info(f"Usuario {current_user.username} tiene rol '{current_user.role.name}' mapeado a RolNotificacion.{rol_notificacion.name}")

        # Si el usuario es ADMIN, obtener notificaciones de TODOS los roles
        # Si es MANAGER, obtener de MANAGER y SALES
        # Si es SALES, solo SALES
        notifs_rol = []
        if current_user.role.name.lower() == "admin":
            # Admin ve todas las notificaciones de todos los roles
            for rol in [RolNotificacion.ADMIN, RolNotificacion.MANAGER, RolNotificacion.SALES]:
                notifs_de_rol = await notif_repo.get_by_rol(
                    rol=rol,
                    solo_no_leidas=solo_no_leidas,
                    limit=limit,
                    offset=offset
                )
                notifs_rol.extend(notifs_de_rol)
        elif current_user.role.name.lower() == "manager":
            # Manager ve notificaciones de MANAGER y de su propio rol
            for rol in [RolNotificacion.MANAGER, RolNotificacion.ADMIN]:
                notifs_de_rol = await notif_repo.get_by_rol(
                    rol=rol,
                    solo_no_leidas=solo_no_leidas,
                    limit=limit,
                    offset=offset
                )
                notifs_rol.extend(notifs_de_rol)
        else:
            # Sales solo ve notificaciones de SALES
            notifs_rol = await notif_repo.get_by_rol(
                rol=rol_notificacion,
                solo_no_leidas=solo_no_leidas,
                limit=limit,
                offset=offset
            )

        # Combinar y ordenar por fecha (más recientes primero)
        todas_notifs = notifs_usuario + notifs_rol
        todas_notifs.sort(key=lambda n: n.fecha_creacion, reverse=True)

        # Limitar al máximo solicitado
        todas_notifs = todas_notifs[:limit]

        # Contar no leídas
        count_no_leidas_usuario = await notif_repo.count_no_leidas_usuario(current_user.id)
        count_no_leidas_rol = await notif_repo.count_no_leidas_rol(rol_notificacion)
        total_no_leidas = count_no_leidas_usuario + count_no_leidas_rol

        return NotificacionListResponse(
            notificaciones=[NotificacionOut.model_validate(n) for n in todas_notifs],
            total=len(todas_notifs),
            no_leidas=total_no_leidas
        )

    except Exception as e:
        logger.error(f"Error al obtener notificaciones: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener notificaciones")


@router.get("/count", response_model=NotificacionCountResponse)
async def count_notificaciones(
    current_user: User = Depends(get_current_user),
    notif_repo = Depends(get_notificacion_repository)
):
    """
    Contar notificaciones no leídas del usuario actual.

    Útil para mostrar badge en el icono de notificaciones.
    """
    try:
        # Contar notificaciones no leídas del usuario
        count_usuario = await notif_repo.count_no_leidas_usuario(current_user.id)

        # Contar notificaciones no leídas del rol (con jerarquía)
        count_rol = 0
        if current_user.role.name.lower() == "admin":
            # Admin ve notificaciones de todos los roles
            for rol in [RolNotificacion.ADMIN, RolNotificacion.MANAGER, RolNotificacion.SALES]:
                count_rol += await notif_repo.count_no_leidas_rol(rol)
        elif current_user.role.name.lower() == "manager":
            # Manager ve notificaciones de MANAGER y ADMIN
            for rol in [RolNotificacion.MANAGER, RolNotificacion.ADMIN]:
                count_rol += await notif_repo.count_no_leidas_rol(rol)
        else:
            # Sales solo ve SALES
            rol_map = {
                "admin": RolNotificacion.ADMIN,
                "manager": RolNotificacion.MANAGER,
                "sales": RolNotificacion.SALES
            }
            rol_notificacion = rol_map.get(current_user.role.name.lower(), RolNotificacion.SALES)
            count_rol = await notif_repo.count_no_leidas_rol(rol_notificacion)

        total_no_leidas = count_usuario + count_rol

        return NotificacionCountResponse(
            total=total_no_leidas,
            no_leidas=total_no_leidas
        )

    except Exception as e:
        logger.error(f"Error al contar notificaciones: {e}")
        raise HTTPException(status_code=500, detail="Error al contar notificaciones")


@router.put("/{notificacion_id}/leer", response_model=NotificacionOut)
async def marcar_notificacion_leida(
    notificacion_id: int,
    current_user: User = Depends(get_current_user),
    notif_repo = Depends(get_notificacion_repository)
):
    """
    Marcar una notificación como leída.
    """
    try:
        # Verificar que la notificación existe
        notificacion = await notif_repo.get_by_id(notificacion_id)
        if not notificacion:
            raise HTTPException(status_code=404, detail="Notificación no encontrada")

        # Verificar que el usuario tiene permiso para marcarla como leída
        if notificacion.usuario_id and notificacion.usuario_id != current_user.id:
            raise HTTPException(status_code=403, detail="No tiene permiso para marcar esta notificación")

        # Marcar como leída
        notificacion_actualizada = await notif_repo.marcar_como_leida(notificacion_id)

        return NotificacionOut.model_validate(notificacion_actualizada)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al marcar notificación {notificacion_id} como leída: {e}")
        raise HTTPException(status_code=500, detail="Error al marcar notificación como leída")


@router.put("/leer-todas")
async def marcar_todas_leidas(
    current_user: User = Depends(get_current_user),
    notif_repo = Depends(get_notificacion_repository)
):
    """
    Marcar todas las notificaciones del usuario como leídas.
    """
    try:
        count = await notif_repo.marcar_todas_como_leidas_usuario(current_user.id)

        return {
            "message": f"{count} notificaciones marcadas como leídas",
            "count": count
        }

    except Exception as e:
        logger.error(f"Error al marcar todas las notificaciones como leídas: {e}")
        raise HTTPException(status_code=500, detail="Error al marcar notificaciones")


@router.post("/", response_model=NotificacionOut)
async def crear_notificacion(
    notif_data: NotificacionCreate,
    current_user: User = Depends(get_current_user),
    notif_repo = Depends(get_notificacion_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Crear una nueva notificación.

    Solo usuarios admin pueden crear notificaciones manualmente.
    """
    try:
        # Verificar que el usuario es admin
        if current_user.role.value != "admin":
            raise HTTPException(
                status_code=403,
                detail="Solo administradores pueden crear notificaciones"
            )

        # Importar aquí para evitar circular imports
        from app.domain.entities.notificacion import Notificacion, TipoNotificacion

        # Convertir schema a entidad
        tipo_enum = TipoNotificacion[notif_data.tipo.name]
        rol_enum = RolNotificacion[notif_data.rol.name] if notif_data.rol else None

        notificacion = Notificacion(
            tipo=tipo_enum,
            titulo=notif_data.titulo,
            mensaje=notif_data.mensaje,
            usuario_id=notif_data.usuario_id,
            rol=rol_enum,
            producto_id=notif_data.producto_id,
            metadata=notif_data.metadata
        )

        # Crear notificación
        notificacion_creada = await notif_repo.create(notificacion)
        await db.commit()

        logger.info(f"Notificación creada manualmente por admin {current_user.id}: {notificacion_creada.id}")

        return NotificacionOut.model_validate(notificacion_creada)

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error al crear notificación: {e}")
        raise HTTPException(status_code=500, detail="Error al crear notificación")


@router.delete("/{notificacion_id}")
async def eliminar_notificacion(
    notificacion_id: int,
    current_user: User = Depends(get_current_user),
    notif_repo = Depends(get_notificacion_repository),
    db: AsyncSession = Depends(get_database)
):
    """
    Eliminar una notificación.

    Solo el usuario propietario o administradores pueden eliminar.
    """
    try:
        # Verificar que la notificación existe
        notificacion = await notif_repo.get_by_id(notificacion_id)
        if not notificacion:
            raise HTTPException(status_code=404, detail="Notificación no encontrada")

        # Verificar permisos
        es_admin = current_user.role.value == "admin"
        es_propietario = notificacion.usuario_id == current_user.id

        if not (es_admin or es_propietario):
            raise HTTPException(
                status_code=403,
                detail="No tiene permiso para eliminar esta notificación"
            )

        # Eliminar
        deleted = await notif_repo.delete(notificacion_id)
        await db.commit()

        if deleted:
            return {"message": "Notificación eliminada exitosamente"}
        else:
            raise HTTPException(status_code=404, detail="Notificación no encontrada")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar notificación {notificacion_id}: {e}")
        raise HTTPException(status_code=500, detail="Error al eliminar notificación")
