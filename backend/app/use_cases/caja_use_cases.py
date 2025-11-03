from datetime import datetime
from typing import Optional, Dict, Any
from decimal import Decimal

from fastapi import HTTPException, status

from app.domain.entities.caja import Caja, EstadoCajaEnum
from app.domain.repositories.caja_repository import CajaRepository
from app.schemas.caja import (
    CajaCreate, 
    CajaResponse, 
    CajaUpdate,
    CajaPaginatedResponse,
    CajaStatusResponse,
    CajaListParams,
    CajaAbrirRequest,
    CajaCerrarRequest,
    CajaResumenResponse,
    CajaEstadoRequest
)


class CajaUseCase:
    def __init__(self, caja_repository: CajaRepository):
        self.caja_repository = caja_repository

    async def create_caja(self, caja_data: CajaCreate, created_by: int) -> CajaResponse:
        """Crear una nueva caja"""
        # Verificar si el código ya existe en la sucursal
        if await self.caja_repository.codigo_exists_in_sucursal(
            caja_data.codigo, caja_data.sucursal_id
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El código de caja ya existe en esta sucursal"
            )

        # Validar que el usuario no tenga otra caja activa (solo si se asigna a un usuario)
        if caja_data.usuario_id and await self.caja_repository.usuario_tiene_caja_activa(caja_data.usuario_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario ya tiene una caja activa. Solo puede tener una caja activa a la vez."
            )

        # Crear entidad caja
        caja = Caja(
            codigo=caja_data.codigo,
            nombre=caja_data.nombre,
            sucursal_id=caja_data.sucursal_id,
            usuario_id=caja_data.usuario_id,
            moneda=caja_data.moneda,
            tipo_caja=caja_data.tipo_caja,
            saldo_inicial=caja_data.saldo_inicial,
            saldo_actual=caja_data.saldo_inicial,
            limite_efectivo=caja_data.limite_efectivo,
            observaciones=caja_data.observaciones,
            created_by=created_by,
            created_at=datetime.utcnow()
        )

        # Validar formato del código
        if not caja.validate_codigo_format():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El código debe contener solo letras mayúsculas, números, guiones y guiones bajos"
            )

        created_caja = await self.caja_repository.create(caja)
        return CajaResponse.from_orm(created_caja)

    async def get_cajas(self, params: CajaListParams) -> CajaPaginatedResponse:
        """Obtener lista paginada de cajas"""
        cajas, pagination = await self.caja_repository.get_cajas_paginated(params)
        
        return CajaPaginatedResponse(
            cajas=[CajaResponse.from_orm(caja) for caja in cajas],
            pagination=pagination
        )

    async def get_caja_by_id(self, caja_id: int) -> CajaResponse:
        """Obtener caja por ID"""
        caja = await self.caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caja no encontrada"
            )
        
        return CajaResponse.from_orm(caja)

    async def update_caja(
        self, caja_id: int, caja_data: CajaUpdate, updated_by: int
    ) -> CajaResponse:
        """Actualizar caja"""
        # Obtener caja existente
        existing_caja = await self.caja_repository.get_by_id(caja_id)
        if not existing_caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caja no encontrada"
            )

        if existing_caja.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede actualizar una caja eliminada"
            )

        # Verificar si el nuevo código ya existe (si se está cambiando el código)
        if (caja_data.codigo and
            caja_data.codigo != existing_caja.codigo and
            await self.caja_repository.codigo_exists_in_sucursal(
                caja_data.codigo, existing_caja.sucursal_id
            )):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El código de caja ya existe en esta sucursal"
            )

        # Validar cambios en usuario_id y estado activo
        new_usuario_id = caja_data.usuario_id if hasattr(caja_data, 'usuario_id') and caja_data.usuario_id is not None else existing_caja.usuario_id

        # Si se está asignando a un usuario diferente y la caja está/quedará activa
        if (new_usuario_id and
            new_usuario_id != existing_caja.usuario_id and
            existing_caja.activa and
            await self.caja_repository.usuario_tiene_caja_activa(new_usuario_id, caja_id)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario ya tiene una caja activa. Solo puede tener una caja activa a la vez."
            )

        # Actualizar campos
        update_data = {}
        for field, value in caja_data.dict(exclude_unset=True).items():
            if value is not None:
                update_data[field] = value
        
        update_data['updated_by'] = updated_by
        update_data['updated_at'] = datetime.utcnow()

        updated_caja = await self.caja_repository.update(caja_id, update_data)
        return CajaResponse.from_orm(updated_caja)

    async def delete_caja(self, caja_id: int, deleted_by: int) -> CajaStatusResponse:
        """Eliminación suave de caja"""
        caja = await self.caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caja no encontrada"
            )

        if caja.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La caja ya está eliminada"
            )

        if not caja.can_be_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede eliminar una caja que no esté cerrada"
            )

        await self.caja_repository.soft_delete(caja_id, deleted_by)
        
        return CajaStatusResponse(
            success=True,
            message="Caja eliminada exitosamente"
        )

    async def abrir_caja(
        self, caja_id: int, request: CajaAbrirRequest, user_id: int
    ) -> CajaStatusResponse:
        """Abrir caja"""
        caja = await self.caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caja no encontrada"
            )

        if caja.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede abrir una caja eliminada"
            )

        if not caja.activa:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La caja está inactiva"
            )

        if caja.estado != EstadoCajaEnum.CERRADA:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La caja ya está abierta o en otro estado"
            )

        # Actualizar estado de la caja
        await self.caja_repository.update(caja_id, {
            'estado': EstadoCajaEnum.ABIERTA,
            'saldo_actual': request.monto_apertura,
            'updated_by': user_id,
            'updated_at': datetime.utcnow()
        })

        # TODO: Crear registro de apertura_caja
        # await self.apertura_caja_repository.create(...)

        return CajaStatusResponse(
            success=True,
            message="Caja abierta exitosamente"
        )

    async def cerrar_caja(
        self, caja_id: int, request: CajaCerrarRequest, user_id: int
    ) -> CajaStatusResponse:
        """Cerrar caja"""
        caja = await self.caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caja no encontrada"
            )

        if caja.estado != EstadoCajaEnum.ABIERTA:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La caja no está abierta"
            )

        # Validar cuenta destino si hay monto a transferir
        caja_destino = None
        if request.caja_destino_id:
            caja_destino = await self.caja_repository.get_by_id(request.caja_destino_id)
            if not caja_destino:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Caja destino no encontrada"
                )

            # Validar que la caja destino sea del tipo cuenta_receptora
            from app.domain.entities.caja import TipoCajaEnum
            if caja_destino.tipo_caja != TipoCajaEnum.CUENTA_RECEPTORA:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La caja destino debe ser de tipo 'cuenta_receptora'"
                )

            # Validar que las monedas coincidan
            if caja_destino.moneda != caja.moneda:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La caja destino debe tener la misma moneda que la caja origen"
                )

            # Validar que la cuenta destino esté activa
            if not caja_destino.activa:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La caja destino no está activa"
                )

        # Si hay monto declarado y hay cuenta destino, actualizar saldos
        monto_declarado = Decimal(str(request.monto_declarado))
        if monto_declarado > 0 and request.caja_destino_id and caja_destino:
            # Actualizar saldo de la cuenta destino (sumar el monto del cierre)
            nuevo_saldo_destino = caja_destino.saldo_actual + monto_declarado
            await self.caja_repository.update(request.caja_destino_id, {
                'saldo_actual': nuevo_saldo_destino,
                'updated_at': datetime.utcnow()
            })

            # TODO: Registrar movimientos en kardex de caja cuando se implemente
            # await self.caja_repository.registrar_movimiento(...)

        # Actualizar estado de la caja
        await self.caja_repository.update(caja_id, {
            'estado': EstadoCajaEnum.CERRADA,
            'saldo_actual': Decimal('0.00'),  # Resetear saldo al cerrar
            'updated_at': datetime.utcnow()
        })

        # TODO: Crear registro de cierre_caja con monto_declarado, diferencia, detalle_denom
        # await self.cierre_caja_repository.create(...)

        return CajaStatusResponse(
            success=True,
            message="Caja cerrada exitosamente"
        )

    async def cambiar_estado_caja(
        self, caja_id: int, request: CajaEstadoRequest, user_id: int
    ) -> CajaStatusResponse:
        """Cambiar estado activo de la caja"""
        caja = await self.caja_repository.get_by_id(caja_id)
        if not caja:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caja no encontrada"
            )

        if caja.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede cambiar el estado de una caja eliminada"
            )

        # Si se desactiva, la caja debe estar cerrada
        if not request.activa and caja.estado != EstadoCajaEnum.CERRADA:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede desactivar una caja que no esté cerrada"
            )

        # Si se activa una caja asignada a un usuario, validar que no tenga otra caja activa
        if (request.activa and
            not caja.activa and
            caja.usuario_id and
            await self.caja_repository.usuario_tiene_caja_activa(caja.usuario_id, caja_id)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El usuario ya tiene una caja activa. Solo puede tener una caja activa a la vez."
            )

        await self.caja_repository.update(caja_id, {
            'activa': request.activa,
            'updated_by': user_id,
            'updated_at': datetime.utcnow()
        })

        action = "activada" if request.activa else "desactivada"
        return CajaStatusResponse(
            success=True,
            message=f"Caja {action} exitosamente"
        )

    async def get_caja_by_usuario(self, usuario_id: int) -> Optional[CajaResponse]:
        """Obtener caja activa por usuario_id (para cuentas de usuario)"""
        caja = await self.caja_repository.get_by_usuario_id(usuario_id)

        if not caja:
            return None

        return CajaResponse.from_orm(caja)