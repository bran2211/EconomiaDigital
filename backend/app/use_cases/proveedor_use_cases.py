from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List, Tuple

from fastapi import HTTPException, status

from app.domain.entities.proveedor import (
    Proveedor,
    ProveedorContacto,
    ProveedorDireccion,
    ProveedorBanco,
    TipoPersonaEnum,
    CategoriaProveedorEnum,
    TerminoPagoEnum,
    MetodoPagoPreferidoEnum
)
from app.domain.repositories.proveedor_repository import (
    ProveedorRepository,
    EstadoCuentaDTO
)
from app.schemas.proveedor import (
    ProveedorCreate,
    ProveedorUpdate,
    ProveedorResponse,
    ProveedorListResponse,
    ProveedorPaginatedResponse,
    ProveedorListParams,
    ProveedorStatusResponse,
    ProveedorCreditoRequest,
    ProveedorEstadoCuentaResponse,
    ProveedorContactoCreate,
    ProveedorContactoUpdate,
    ProveedorContactoResponse,
    ProveedorDireccionCreate,
    ProveedorDireccionUpdate,
    ProveedorDireccionResponse,
    ProveedorBancoCreate,
    ProveedorBancoUpdate,
    ProveedorBancoResponse,
    ProveedorSucursalLink,
    ProveedorImportRequest,
    ProveedorImportResponse,
    ProveedorStatsResponse
)


class ProveedorUseCase:
    """
    Casos de uso para la gestión de proveedores.
    
    Implementa toda la lógica de negocio relacionada con proveedores,
    incluyendo validaciones, transformaciones y orquestación de operaciones.
    """
    
    def __init__(self, proveedor_repository: ProveedorRepository):
        self.proveedor_repository = proveedor_repository

    def _proveedor_to_response(self, proveedor: Proveedor) -> ProveedorResponse:
        """Convierte una entidad Proveedor a ProveedorResponse"""
        return ProveedorResponse(
            id=proveedor.id,
            codigo=proveedor.codigo,
            nombre_legal=proveedor.nombre_legal,
            nombre_comercial=proveedor.nombre_comercial,
            nit=proveedor.nit,
            tipo_persona=proveedor.tipo_persona,
            email=proveedor.email,
            telefono=proveedor.telefono,
            website=proveedor.website,
            categoria=proveedor.categoria,
            pais=proveedor.pais,
            departamento=proveedor.departamento,
            municipio=proveedor.municipio,
            direccion=proveedor.direccion,
            observaciones=proveedor.observaciones,
            activo=proveedor.activo,
            bloqueado=proveedor.bloqueado,
            credito_habilitado=proveedor.credito_habilitado,
            dias_credito=proveedor.dias_credito,
            limite_credito=proveedor.limite_credito,
            saldo_actual=proveedor.saldo_actual,
            termino_pago=proveedor.termino_pago,
            metodo_pago_preferido=proveedor.metodo_pago_preferido,
            rating=proveedor.rating,
            on_time_pct=proveedor.on_time_pct,
            defect_rate_pct=proveedor.defect_rate_pct,
            created_at=proveedor.created_at,
            updated_at=proveedor.updated_at,
            created_by=proveedor.created_by,
            updated_by=proveedor.updated_by,
            contactos=[
                ProveedorContactoResponse(
                    id=contacto.id,
                    nombre=contacto.nombre,
                    cargo=contacto.cargo,
                    email=contacto.email,
                    telefono=contacto.telefono,
                    whatsapp=contacto.whatsapp,
                    notas=contacto.notas,
                    principal=contacto.principal,
                    proveedor_id=contacto.proveedor_id
                ) for contacto in proveedor.contactos
            ],
            direcciones=[
                ProveedorDireccionResponse(
                    id=direccion.id,
                    etiqueta=direccion.etiqueta,
                    pais=direccion.pais,
                    departamento=direccion.departamento,
                    municipio=direccion.municipio,
                    linea1=direccion.linea1,
                    linea2=direccion.linea2,
                    codigo_postal=direccion.codigo_postal,
                    es_facturacion=direccion.es_facturacion,
                    es_envio=direccion.es_envio,
                    proveedor_id=direccion.proveedor_id
                ) for direccion in proveedor.direcciones
            ],
            bancos=[
                ProveedorBancoResponse(
                    id=banco.id,
                    banco=banco.banco,
                    tipo_cuenta=banco.tipo_cuenta,
                    numero_cuenta=banco.numero_cuenta,
                    titular=banco.titular,
                    moneda=banco.moneda,
                    swift_aba=banco.swift_aba,
                    proveedor_id=banco.proveedor_id
                ) for banco in proveedor.bancos
            ]
        )

    def _proveedor_to_list_response(self, proveedor: Proveedor) -> ProveedorListResponse:
        """Convierte una entidad Proveedor a ProveedorListResponse (resumido)"""
        return ProveedorListResponse(
            id=proveedor.id,
            codigo=proveedor.codigo,
            nombre_legal=proveedor.nombre_legal,
            nombre_comercial=proveedor.nombre_comercial,
            nit=proveedor.nit,
            email=proveedor.email,
            telefono=proveedor.telefono,
            categoria=proveedor.categoria,
            activo=proveedor.activo,
            bloqueado=proveedor.bloqueado,
            credito_habilitado=proveedor.credito_habilitado,
            limite_credito=proveedor.limite_credito,
            saldo_actual=proveedor.saldo_actual,
            rating=proveedor.rating,
            created_at=proveedor.created_at
        )

    # ========================
    # OPERACIONES CRUD BÁSICAS
    # ========================

    async def create_proveedor(
        self, 
        proveedor_data: ProveedorCreate, 
        created_by: Optional[int] = None
    ) -> ProveedorResponse:
        """Crea un nuevo proveedor con validaciones de negocio"""
        
        # Validar campos únicos
        validation_errors = []

        if await self.proveedor_repository.exists_by_nit(proveedor_data.nit):
            validation_errors.append(f"Ya existe un proveedor con el NIT: {proveedor_data.nit}")

        if await self.proveedor_repository.exists_by_email(proveedor_data.email):
            validation_errors.append(f"Ya existe un proveedor con el email: {proveedor_data.email}")

        if validation_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Errores de validación",
                    "errors": validation_errors
                }
            )

        # Crear entidad desde el schema
        proveedor = Proveedor.create_new(
            nombre_legal=proveedor_data.nombre_legal,
            nit=proveedor_data.nit,
            email=proveedor_data.email,
            telefono=proveedor_data.telefono,
            categoria=proveedor_data.categoria,
            tipo_persona=proveedor_data.tipo_persona,
            nombre_comercial=proveedor_data.nombre_comercial,
            website=proveedor_data.website,
            pais=proveedor_data.pais,
            departamento=proveedor_data.departamento,
            municipio=proveedor_data.municipio,
            direccion=proveedor_data.direccion,
            observaciones=proveedor_data.observaciones,
            created_by=created_by
        )

        # Configurar crédito si está habilitado
        if proveedor_data.credito_habilitado:
            proveedor.habilitar_credito(
                dias_credito=proveedor_data.dias_credito,
                limite_credito=proveedor_data.limite_credito,
                updated_by=created_by
            )

        # Agregar contactos, direcciones y bancos
        for contacto_data in proveedor_data.contactos:
            contacto = ProveedorContacto(
                id=None,
                nombre=contacto_data.nombre,
                cargo=contacto_data.cargo,
                email=contacto_data.email,
                telefono=contacto_data.telefono,
                whatsapp=contacto_data.whatsapp,
                notas=contacto_data.notas,
                principal=contacto_data.principal
            )
            proveedor.agregar_contacto(contacto)

        for direccion_data in proveedor_data.direcciones:
            direccion = ProveedorDireccion(
                id=None,
                etiqueta=direccion_data.etiqueta,
                pais=direccion_data.pais,
                departamento=direccion_data.departamento,
                municipio=direccion_data.municipio,
                linea1=direccion_data.linea1,
                linea2=direccion_data.linea2,
                codigo_postal=direccion_data.codigo_postal,
                es_facturacion=direccion_data.es_facturacion,
                es_envio=direccion_data.es_envio
            )
            proveedor.agregar_direccion(direccion)

        for banco_data in proveedor_data.bancos:
            banco = ProveedorBanco(
                id=None,
                banco=banco_data.banco,
                tipo_cuenta=banco_data.tipo_cuenta,
                numero_cuenta=banco_data.numero_cuenta,
                titular=banco_data.titular,
                moneda=banco_data.moneda,
                swift_aba=banco_data.swift_aba
            )
            proveedor.agregar_banco(banco)

        # Guardar en repositorio
        created_proveedor = await self.proveedor_repository.create(proveedor)
        return self._proveedor_to_response(created_proveedor)

    async def get_proveedor_by_id(self, proveedor_id: int) -> ProveedorResponse:
        """Obtiene un proveedor por ID"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )
        return self._proveedor_to_response(proveedor)

    async def update_proveedor(
        self,
        proveedor_id: int,
        proveedor_data: ProveedorUpdate,
        updated_by: Optional[int] = None
    ) -> ProveedorResponse:
        """Actualiza un proveedor existente"""
        
        # Verificar que existe
        existing_proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not existing_proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        # Validar campos únicos si se están cambiando
        validation_errors = []
        
        if proveedor_data.nit and proveedor_data.nit != existing_proveedor.nit:
            if await self.proveedor_repository.exists_by_nit(proveedor_data.nit, proveedor_id):
                validation_errors.append(f"Ya existe otro proveedor con el NIT: {proveedor_data.nit}")

        if proveedor_data.email and proveedor_data.email != existing_proveedor.email:
            if await self.proveedor_repository.exists_by_email(proveedor_data.email, proveedor_id):
                validation_errors.append(f"Ya existe otro proveedor con el email: {proveedor_data.email}")

        if validation_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Errores de validación",
                    "errors": validation_errors
                }
            )

        # Actualizar campos del proveedor
        update_data = proveedor_data.dict(exclude_unset=True)
        if update_data:
            for field, value in update_data.items():
                if hasattr(existing_proveedor, field):
                    setattr(existing_proveedor, field, value)
            
            existing_proveedor.updated_by = updated_by

        # Aplicar lógica de crédito si es necesario
        if proveedor_data.credito_habilitado is not None:
            if proveedor_data.credito_habilitado:
                existing_proveedor.habilitar_credito(
                    dias_credito=proveedor_data.dias_credito or existing_proveedor.dias_credito,
                    limite_credito=proveedor_data.limite_credito or existing_proveedor.limite_credito,
                    updated_by=updated_by
                )
            else:
                existing_proveedor.deshabilitar_credito(updated_by)

        # Actualizar en repositorio
        updated_proveedor = await self.proveedor_repository.update(proveedor_id, existing_proveedor)
        return self._proveedor_to_response(updated_proveedor)

    async def delete_proveedor(self, proveedor_id: int, deleted_by: Optional[int] = None) -> Dict[str, str]:
        """Elimina un proveedor (soft delete)"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        # Verificar si puede ser eliminado
        can_delete, reason = await self.proveedor_repository.can_be_deleted(proveedor_id)
        if not can_delete:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No se puede eliminar el proveedor: {reason}"
            )

        await self.proveedor_repository.soft_delete(proveedor_id, deleted_by)
        return {"message": f"Proveedor {proveedor.nombre_legal} eliminado correctamente"}

    async def restore_proveedor(
        self, 
        proveedor_id: int, 
        updated_by: Optional[int] = None
    ) -> ProveedorResponse:
        """Restaura un proveedor eliminado"""
        # Verificar que el proveedor eliminado existe
        proveedor = await self.proveedor_repository.get_by_id_include_deleted(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )
        
        if not proveedor.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El proveedor no está eliminado"
            )

        await self.proveedor_repository.restore(proveedor_id, updated_by)
        restored_proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        return self._proveedor_to_response(restored_proveedor)

    # ========================
    # LISTADO Y BÚSQUEDA
    # ========================

    async def get_proveedores_paginated(
        self, 
        params: ProveedorListParams
    ) -> ProveedorPaginatedResponse:
        """Obtiene proveedores paginados con filtros"""
        
        proveedores, total, has_next, has_prev = await self.proveedor_repository.get_paginated(
            page=params.page,
            limit=params.limit,
            search=params.search,
            activo=params.activo,
            bloqueado=params.bloqueado,
            categoria=params.categoria,
            termino_pago=params.termino_pago,
            credito_habilitado=params.credito_habilitado,
            tipo_persona=params.tipo_persona,
            dias_credito_min=params.dias_credito_min,
            dias_credito_max=params.dias_credito_max,
            limite_credito_min=params.limite_credito_min,
            limite_credito_max=params.limite_credito_max,
            rating_min=params.rating_min,
            rating_max=params.rating_max,
            sucursal_id=params.sucursal_id,
            pais=params.pais,
            departamento=params.departamento,
            sort_by=params.sort_by,
            sort_order=params.sort_order
        )

        proveedor_responses = [
            self._proveedor_to_list_response(proveedor) 
            for proveedor in proveedores
        ]

        return ProveedorPaginatedResponse(
            proveedores=proveedor_responses,
            total=total,
            page=params.page,
            limit=params.limit,
            has_next=has_next,
            has_prev=has_prev,
            total_pages=0  # Se calcula automáticamente en el validador
        )

    async def search_proveedores(
        self,
        query: str,
        limit: int = 10
    ) -> List[ProveedorListResponse]:
        """Búsqueda rápida de proveedores"""
        proveedores = await self.proveedor_repository.search_proveedores(
            query=query,
            limit=limit
        )
        
        return [
            self._proveedor_to_list_response(proveedor) 
            for proveedor in proveedores
        ]

    # ========================
    # ACTIVACIÓN/DESACTIVACIÓN Y BLOQUEO/DESBLOQUEO
    # ========================

    async def activate_proveedor(
        self, 
        proveedor_id: int, 
        updated_by: Optional[int] = None
    ) -> ProveedorStatusResponse:
        """Activa un proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        await self.proveedor_repository.set_activo(proveedor_id, True, updated_by)
        
        return ProveedorStatusResponse(
            id=proveedor_id,
            activo=True,
            bloqueado=proveedor.bloqueado,
            message=f"Proveedor {proveedor.nombre_legal} activado correctamente"
        )

    async def deactivate_proveedor(
        self, 
        proveedor_id: int, 
        updated_by: Optional[int] = None
    ) -> ProveedorStatusResponse:
        """Desactiva un proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        await self.proveedor_repository.set_activo(proveedor_id, False, updated_by)
        
        return ProveedorStatusResponse(
            id=proveedor_id,
            activo=False,
            bloqueado=proveedor.bloqueado,
            message=f"Proveedor {proveedor.nombre_legal} desactivado correctamente"
        )

    async def block_proveedor(
        self, 
        proveedor_id: int, 
        updated_by: Optional[int] = None
    ) -> ProveedorStatusResponse:
        """Bloquea un proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        await self.proveedor_repository.set_bloqueado(proveedor_id, True, updated_by)
        
        return ProveedorStatusResponse(
            id=proveedor_id,
            activo=proveedor.activo,
            bloqueado=True,
            message=f"Proveedor {proveedor.nombre_legal} bloqueado correctamente"
        )

    async def unblock_proveedor(
        self, 
        proveedor_id: int, 
        updated_by: Optional[int] = None
    ) -> ProveedorStatusResponse:
        """Desbloquea un proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        await self.proveedor_repository.set_bloqueado(proveedor_id, False, updated_by)
        
        return ProveedorStatusResponse(
            id=proveedor_id,
            activo=proveedor.activo,
            bloqueado=False,
            message=f"Proveedor {proveedor.nombre_legal} desbloqueado correctamente"
        )

    # ========================
    # GESTIÓN DE CRÉDITO
    # ========================

    async def update_proveedor_credito(
        self,
        proveedor_id: int,
        credito_data: ProveedorCreditoRequest,
        updated_by: Optional[int] = None
    ) -> ProveedorResponse:
        """Actualiza la configuración de crédito del proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        # Verificar que no sea consumidor final excepcional
        if (proveedor.tipo_persona == TipoPersonaEnum.CONSUMIDOR_FINAL_EXCEPCIONAL and 
            credito_data.credito_habilitado):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un consumidor final excepcional no puede tener crédito"
            )

        # Aplicar cambios de crédito
        if credito_data.credito_habilitado:
            proveedor.habilitar_credito(
                dias_credito=credito_data.dias_credito,
                limite_credito=credito_data.limite_credito,
                updated_by=updated_by
            )
        else:
            proveedor.deshabilitar_credito(updated_by)

        # Actualizar en repositorio
        updated_proveedor = await self.proveedor_repository.update(proveedor_id, proveedor)
        return self._proveedor_to_response(updated_proveedor)

    # ========================
    # ESTADO DE CUENTA
    # ========================

    async def get_estado_cuenta_proveedor(self, proveedor_id: int) -> ProveedorEstadoCuentaResponse:
        """Obtiene el estado de cuenta del proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        estado_cuenta = await self.proveedor_repository.get_estado_cuenta(proveedor_id)
        if not estado_cuenta:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="No se pudo obtener el estado de cuenta"
            )

        return ProveedorEstadoCuentaResponse(
            proveedor_id=estado_cuenta.proveedor_id,
            saldo_actual=estado_cuenta.saldo_actual,
            limite_credito=estado_cuenta.limite_credito,
            disponible=estado_cuenta.disponible,
            facturas_abiertas=estado_cuenta.facturas_abiertas,
            facturas_vencidas=estado_cuenta.facturas_vencidas,
            dias_promedio_pago=estado_cuenta.dias_promedio_pago,
            total_comprado_mes=estado_cuenta.total_comprado_mes,
            total_comprado_anio=estado_cuenta.total_comprado_anio
        )

    # ========================
    # GESTIÓN DE CONTACTOS
    # ========================

    async def add_proveedor_contacto(
        self,
        proveedor_id: int,
        contacto_data: ProveedorContactoCreate
    ) -> ProveedorContactoResponse:
        """Agrega un contacto al proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        contacto = ProveedorContacto(
            id=None,
            nombre=contacto_data.nombre,
            cargo=contacto_data.cargo,
            email=contacto_data.email,
            telefono=contacto_data.telefono,
            whatsapp=contacto_data.whatsapp,
            notas=contacto_data.notas,
            principal=contacto_data.principal
        )

        created_contacto = await self.proveedor_repository.add_contacto(proveedor_id, contacto)
        
        return ProveedorContactoResponse(
            id=created_contacto.id,
            nombre=created_contacto.nombre,
            cargo=created_contacto.cargo,
            email=created_contacto.email,
            telefono=created_contacto.telefono,
            whatsapp=created_contacto.whatsapp,
            notas=created_contacto.notas,
            principal=created_contacto.principal,
            proveedor_id=created_contacto.proveedor_id
        )

    async def update_proveedor_contacto(
        self,
        contacto_id: int,
        contacto_data: ProveedorContactoUpdate
    ) -> ProveedorContactoResponse:
        """Actualiza un contacto del proveedor"""
        update_data = contacto_data.dict(exclude_unset=True)
        updated_contacto = await self.proveedor_repository.update_contacto(contacto_id, update_data)
        
        if not updated_contacto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Contacto con ID {contacto_id} no encontrado"
            )

        return ProveedorContactoResponse(
            id=updated_contacto.id,
            nombre=updated_contacto.nombre,
            cargo=updated_contacto.cargo,
            email=updated_contacto.email,
            telefono=updated_contacto.telefono,
            whatsapp=updated_contacto.whatsapp,
            notas=updated_contacto.notas,
            principal=updated_contacto.principal,
            proveedor_id=updated_contacto.proveedor_id
        )

    async def delete_proveedor_contacto(self, contacto_id: int) -> Dict[str, str]:
        """Elimina un contacto del proveedor"""
        success = await self.proveedor_repository.delete_contacto(contacto_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Contacto con ID {contacto_id} no encontrado"
            )

        return {"message": "Contacto eliminado correctamente"}

    # ========================
    # GESTIÓN DE DIRECCIONES
    # ========================

    async def add_proveedor_direccion(
        self,
        proveedor_id: int,
        direccion_data: ProveedorDireccionCreate
    ) -> ProveedorDireccionResponse:
        """Agrega una dirección al proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        direccion = ProveedorDireccion(
            id=None,
            etiqueta=direccion_data.etiqueta,
            pais=direccion_data.pais,
            departamento=direccion_data.departamento,
            municipio=direccion_data.municipio,
            linea1=direccion_data.linea1,
            linea2=direccion_data.linea2,
            codigo_postal=direccion_data.codigo_postal,
            es_facturacion=direccion_data.es_facturacion,
            es_envio=direccion_data.es_envio
        )

        created_direccion = await self.proveedor_repository.add_direccion(proveedor_id, direccion)
        
        return ProveedorDireccionResponse(
            id=created_direccion.id,
            etiqueta=created_direccion.etiqueta,
            pais=created_direccion.pais,
            departamento=created_direccion.departamento,
            municipio=created_direccion.municipio,
            linea1=created_direccion.linea1,
            linea2=created_direccion.linea2,
            codigo_postal=created_direccion.codigo_postal,
            es_facturacion=created_direccion.es_facturacion,
            es_envio=created_direccion.es_envio,
            proveedor_id=created_direccion.proveedor_id
        )

    async def update_proveedor_direccion(
        self,
        direccion_id: int,
        direccion_data: ProveedorDireccionUpdate
    ) -> ProveedorDireccionResponse:
        """Actualiza una dirección del proveedor"""
        update_data = direccion_data.dict(exclude_unset=True)
        updated_direccion = await self.proveedor_repository.update_direccion(direccion_id, update_data)
        
        if not updated_direccion:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dirección con ID {direccion_id} no encontrada"
            )

        return ProveedorDireccionResponse(
            id=updated_direccion.id,
            etiqueta=updated_direccion.etiqueta,
            pais=updated_direccion.pais,
            departamento=updated_direccion.departamento,
            municipio=updated_direccion.municipio,
            linea1=updated_direccion.linea1,
            linea2=updated_direccion.linea2,
            codigo_postal=updated_direccion.codigo_postal,
            es_facturacion=updated_direccion.es_facturacion,
            es_envio=updated_direccion.es_envio,
            proveedor_id=updated_direccion.proveedor_id
        )

    async def delete_proveedor_direccion(self, direccion_id: int) -> Dict[str, str]:
        """Elimina una dirección del proveedor"""
        success = await self.proveedor_repository.delete_direccion(direccion_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dirección con ID {direccion_id} no encontrada"
            )

        return {"message": "Dirección eliminada correctamente"}

    # ========================
    # GESTIÓN DE BANCOS
    # ========================

    async def add_proveedor_banco(
        self,
        proveedor_id: int,
        banco_data: ProveedorBancoCreate
    ) -> ProveedorBancoResponse:
        """Agrega una cuenta bancaria al proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        banco = ProveedorBanco(
            id=None,
            banco=banco_data.banco,
            tipo_cuenta=banco_data.tipo_cuenta,
            numero_cuenta=banco_data.numero_cuenta,
            titular=banco_data.titular,
            moneda=banco_data.moneda,
            swift_aba=banco_data.swift_aba
        )

        created_banco = await self.proveedor_repository.add_banco(proveedor_id, banco)
        
        return ProveedorBancoResponse(
            id=created_banco.id,
            banco=created_banco.banco,
            tipo_cuenta=created_banco.tipo_cuenta,
            numero_cuenta=created_banco.numero_cuenta,
            titular=created_banco.titular,
            moneda=created_banco.moneda,
            swift_aba=created_banco.swift_aba,
            proveedor_id=created_banco.proveedor_id
        )

    async def update_proveedor_banco(
        self,
        banco_id: int,
        banco_data: ProveedorBancoUpdate
    ) -> ProveedorBancoResponse:
        """Actualiza una cuenta bancaria del proveedor"""
        update_data = banco_data.dict(exclude_unset=True)
        updated_banco = await self.proveedor_repository.update_banco(banco_id, update_data)
        
        if not updated_banco:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cuenta bancaria con ID {banco_id} no encontrada"
            )

        return ProveedorBancoResponse(
            id=updated_banco.id,
            banco=updated_banco.banco,
            tipo_cuenta=updated_banco.tipo_cuenta,
            numero_cuenta=updated_banco.numero_cuenta,
            titular=updated_banco.titular,
            moneda=updated_banco.moneda,
            swift_aba=updated_banco.swift_aba,
            proveedor_id=updated_banco.proveedor_id
        )

    async def delete_proveedor_banco(self, banco_id: int) -> Dict[str, str]:
        """Elimina una cuenta bancaria del proveedor"""
        success = await self.proveedor_repository.delete_banco(banco_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cuenta bancaria con ID {banco_id} no encontrada"
            )

        return {"message": "Cuenta bancaria eliminada correctamente"}

    # ========================
    # RELACIONES CON SUCURSALES
    # ========================

    async def link_proveedor_sucursal(
        self,
        proveedor_id: int,
        sucursal_id: int,
        link_data: ProveedorSucursalLink
    ) -> Dict[str, str]:
        """Asocia un proveedor a una sucursal"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        success = await self.proveedor_repository.link_to_sucursal(
            proveedor_id=proveedor_id,
            sucursal_id=sucursal_id,
            condiciones_especiales=link_data.condiciones_especiales,
            dias_visita=link_data.dias_visita
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya existe la asociación entre el proveedor y la sucursal"
            )

        return {"message": "Proveedor asociado a la sucursal correctamente"}

    async def unlink_proveedor_sucursal(
        self,
        proveedor_id: int,
        sucursal_id: int
    ) -> Dict[str, str]:
        """Desasocia un proveedor de una sucursal"""
        success = await self.proveedor_repository.unlink_from_sucursal(proveedor_id, sucursal_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No existe la asociación entre el proveedor y la sucursal"
            )

        return {"message": "Proveedor desasociado de la sucursal correctamente"}

    async def get_sucursales_by_proveedor(self, proveedor_id: int) -> List[Dict[str, Any]]:
        """Obtiene las sucursales asociadas al proveedor"""
        proveedor = await self.proveedor_repository.get_by_id(proveedor_id)
        if not proveedor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Proveedor con ID {proveedor_id} no encontrado"
            )

        return await self.proveedor_repository.get_sucursales_by_proveedor(proveedor_id)

    # ========================
    # IMPORTACIÓN Y ESTADÍSTICAS
    # ========================

    async def import_proveedores(
        self,
        import_data: ProveedorImportRequest,
        created_by: Optional[int] = None
    ) -> ProveedorImportResponse:
        """Importa proveedores masivamente"""
        proveedores_data = [proveedor.dict() for proveedor in import_data.proveedores]
        
        # Validar datos
        valid_data, validation_errors = await self.proveedor_repository.validate_import_data(proveedores_data)
        
        if import_data.validate_only:
            return ProveedorImportResponse(
                total_processed=len(proveedores_data),
                total_imported=0,
                total_errors=len(validation_errors),
                errors=[f"Fila {error['row']}: {', '.join(error['errors'])}" for error in validation_errors]
            )

        # Importar datos válidos
        if valid_data:
            imported_count, import_errors = await self.proveedor_repository.bulk_import(valid_data, created_by)
        else:
            imported_count = 0
            import_errors = []

        all_errors = [f"Fila {error['row']}: {', '.join(error['errors'])}" for error in validation_errors] + import_errors

        return ProveedorImportResponse(
            total_processed=len(proveedores_data),
            total_imported=imported_count,
            total_errors=len(all_errors),
            errors=all_errors
        )

    async def get_proveedores_stats(self) -> ProveedorStatsResponse:
        """Obtiene estadísticas generales de proveedores"""
        stats = await self.proveedor_repository.get_proveedores_stats()
        
        return ProveedorStatsResponse(
            total=stats["total"],
            activos=stats["activos"],
            inactivos=stats["inactivos"],
            con_credito=stats["con_credito"],
            por_categoria=stats["por_categoria"],
            promedio_rating=stats["promedio_rating"],
            promedio_on_time_pct=stats["promedio_on_time_pct"],
            promedio_defect_rate_pct=stats["promedio_defect_rate_pct"]
        )