from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List

from fastapi import HTTPException, status

from app.domain.entities.cliente import Cliente, GeneroEnum
from app.domain.repositories.cliente_repository import ClienteRepository
from app.schemas.cliente import (
    ClienteCreate,
    ClienteUpdate,
    ClienteResponse,
    ClientePaginatedResponse,
    ClienteListItem,
    ClienteListParams,
    ClienteCreditoUpdate,
    ClienteOperationResult,
    ClienteValidationError,
    ClienteEstadisticas
)


class ClienteUseCase:
    def __init__(self, cliente_repository: ClienteRepository):
        self.cliente_repository = cliente_repository

    def _cliente_to_response(self, cliente: Cliente) -> ClienteResponse:
        """Convert Cliente entity to response schema"""
        return ClienteResponse(
            id=cliente.id,
            codigo=cliente.codigo,
            nombres=cliente.nombres,
            apellidos=cliente.apellidos,
            nombre_completo=cliente.nombre_completo,
            email=cliente.email,
            telefono=cliente.telefono,
            nit=cliente.nit,
            dpi=cliente.dpi,
            fecha_nacimiento=cliente.fecha_nacimiento,
            genero=cliente.genero,
            tiene_credito=cliente.tiene_credito,
            limite_credito=cliente.limite_credito,
            plazo_max_meses=cliente.plazo_max_meses,
            score_riesgo=cliente.score_riesgo,
            lista_negra=cliente.lista_negra,
            sucursal_id=cliente.sucursal_id,
            is_status=cliente.is_status,
            created_at=cliente.created_at,
            updated_at=cliente.updated_at,
            created_by=cliente.created_by,
            updated_by=cliente.updated_by,
            es_mayor_de_edad=cliente.es_mayor_de_edad,
            puede_solicitar_credito=cliente.puede_solicitar_credito,
            esta_bloqueado_para_credito=cliente.esta_bloqueado_para_credito
        )

    def _cliente_to_list_item(self, cliente: Cliente) -> ClienteListItem:
        """Convert Cliente entity to list item schema"""
        return ClienteListItem(
            id=cliente.id,
            codigo=cliente.codigo,
            nombre_completo=cliente.nombre_completo,
            email=cliente.email,
            telefono=cliente.telefono,
            tiene_credito=cliente.tiene_credito,
            limite_credito=cliente.limite_credito,
            score_riesgo=cliente.score_riesgo,
            lista_negra=cliente.lista_negra,
            is_status=cliente.is_status,
            sucursal_id=cliente.sucursal_id,
            created_at=cliente.created_at
        )

    async def create_cliente(self, cliente_data: ClienteCreate, created_by: Optional[int] = None) -> ClienteResponse:
        """Create a new cliente with business validations"""
        
        # Validate unique fields
        validation_errors = []

        if cliente_data.email:
            if await self.cliente_repository.exists_by_email(cliente_data.email):
                validation_errors.append(
                    ClienteValidationError(
                        field="email",
                        message="El email ya está registrado",
                        code="EMAIL_EXISTS"
                    )
                )

        if await self.cliente_repository.exists_by_telefono(cliente_data.telefono):
            validation_errors.append(
                ClienteValidationError(
                    field="telefono",
                    message="El teléfono ya está registrado",
                    code="TELEFONO_EXISTS"
                )
            )

        if cliente_data.nit and cliente_data.nit.upper() != 'CF':
            if await self.cliente_repository.exists_by_nit(cliente_data.nit):
                validation_errors.append(
                    ClienteValidationError(
                        field="nit",
                        message="El NIT ya está registrado",
                        code="NIT_EXISTS"
                    )
                )

        if cliente_data.dpi:
            if await self.cliente_repository.exists_by_dpi(cliente_data.dpi):
                validation_errors.append(
                    ClienteValidationError(
                        field="dpi",
                        message="El DPI ya está registrado",
                        code="DPI_EXISTS"
                    )
                )

        # Validate sucursal if provided
        if cliente_data.sucursal_id:
            if not await self.cliente_repository.validate_sucursal_exists_and_active(cliente_data.sucursal_id):
                validation_errors.append(
                    ClienteValidationError(
                        field="sucursal_id",
                        message="La sucursal no existe o está inactiva",
                        code="SUCURSAL_INVALID"
                    )
                )

        if validation_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Errores de validación",
                    "errors": [error.dict() for error in validation_errors]
                }
            )

        try:
            # Create entity using factory method
            cliente = Cliente.create_new(
                nombres=cliente_data.nombres,
                apellidos=cliente_data.apellidos,
                telefono=cliente_data.telefono,
                email=cliente_data.email,
                nit=cliente_data.nit,
                dpi=cliente_data.dpi,
                fecha_nacimiento=cliente_data.fecha_nacimiento,
                genero=cliente_data.genero,
                sucursal_id=cliente_data.sucursal_id,
                created_by=created_by
            )

            # Save to database
            created_cliente = await self.cliente_repository.create(cliente)
            return self._cliente_to_response(created_cliente)

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

    async def get_cliente_by_id(self, cliente_id: int) -> Optional[ClienteResponse]:
        """Get cliente by ID"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            return None
        
        return self._cliente_to_response(cliente)

    async def get_cliente_by_codigo(self, codigo: str) -> Optional[ClienteResponse]:
        """Get cliente by código"""
        cliente = await self.cliente_repository.get_by_codigo(codigo)
        if not cliente:
            return None
        
        return self._cliente_to_response(cliente)

    async def update_cliente(
        self, 
        cliente_id: int, 
        cliente_data: ClienteUpdate,
        updated_by: Optional[int] = None
    ) -> ClienteResponse:
        """Update cliente with business validations"""
        
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente or cliente.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        # Validate unique fields if they are being updated
        validation_errors = []

        if cliente_data.email and cliente_data.email != cliente.email:
            if await self.cliente_repository.exists_by_email(cliente_data.email, exclude_id=cliente_id):
                validation_errors.append(
                    ClienteValidationError(
                        field="email",
                        message="El email ya está en uso por otro cliente",
                        code="EMAIL_EXISTS"
                    )
                )

        if cliente_data.telefono and cliente_data.telefono != cliente.telefono:
            if await self.cliente_repository.exists_by_telefono(cliente_data.telefono, exclude_id=cliente_id):
                validation_errors.append(
                    ClienteValidationError(
                        field="telefono",
                        message="El teléfono ya está en uso por otro cliente",
                        code="TELEFONO_EXISTS"
                    )
                )

        if cliente_data.nit and cliente_data.nit != cliente.nit and cliente_data.nit.upper() != 'CF':
            if await self.cliente_repository.exists_by_nit(cliente_data.nit, exclude_id=cliente_id):
                validation_errors.append(
                    ClienteValidationError(
                        field="nit",
                        message="El NIT ya está en uso por otro cliente",
                        code="NIT_EXISTS"
                    )
                )

        if cliente_data.dpi and cliente_data.dpi != cliente.dpi:
            if await self.cliente_repository.exists_by_dpi(cliente_data.dpi, exclude_id=cliente_id):
                validation_errors.append(
                    ClienteValidationError(
                        field="dpi",
                        message="El DPI ya está en uso por otro cliente",
                        code="DPI_EXISTS"
                    )
                )

        # Validate sucursal if provided
        if cliente_data.sucursal_id and cliente_data.sucursal_id != cliente.sucursal_id:
            if not await self.cliente_repository.validate_sucursal_exists_and_active(cliente_data.sucursal_id):
                validation_errors.append(
                    ClienteValidationError(
                        field="sucursal_id",
                        message="La sucursal no existe o está inactiva",
                        code="SUCURSAL_INVALID"
                    )
                )

        if validation_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Errores de validación",
                    "errors": [error.dict() for error in validation_errors]
                }
            )

        try:
            # Update fields
            if cliente_data.nombres is not None:
                cliente.nombres = cliente_data.nombres
            if cliente_data.apellidos is not None:
                cliente.apellidos = cliente_data.apellidos
            if cliente_data.email is not None:
                cliente.email = cliente_data.email
            if cliente_data.telefono is not None:
                cliente.telefono = cliente_data.telefono
            if cliente_data.nit is not None:
                cliente.nit = cliente_data.nit
            if cliente_data.dpi is not None:
                cliente.dpi = cliente_data.dpi
            if cliente_data.fecha_nacimiento is not None:
                cliente.fecha_nacimiento = cliente_data.fecha_nacimiento
            if cliente_data.genero is not None:
                cliente.genero = cliente_data.genero
            if cliente_data.sucursal_id is not None:
                cliente.sucursal_id = cliente_data.sucursal_id
            if cliente_data.is_status is not None:
                if cliente_data.is_status:
                    cliente.activar(updated_by)
                else:
                    cliente.desactivar(updated_by)
            
            cliente.updated_by = updated_by

            # Re-validate entity after updates
            cliente._validar_campos_requeridos()
            cliente._validar_formatos()
            cliente._validar_reglas_credito()
            cliente._normalizar_campos()

            updated_cliente = await self.cliente_repository.update(cliente)
            return self._cliente_to_response(updated_cliente)

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

    async def get_clientes_paginated(self, params: ClienteListParams) -> ClientePaginatedResponse:
        """Get paginated clientes with filters"""
        result = await self.cliente_repository.get_paginated(
            page=params.page,
            limit=params.limit,
            search=params.search,
            is_status=params.is_status,
            tiene_credito=params.tiene_credito,
            lista_negra=params.lista_negra,
            sucursal_id=params.sucursal_id,
            score_min=params.score_min,
            score_max=params.score_max,
            plazo_max_meses=params.plazo_max_meses,
            created_from=params.created_from,
            created_to=params.created_to,
            sort_by=params.sort_by,
            order=params.order,
            include_deleted=params.include_deleted
        )

        items = [self._cliente_to_list_item(cliente) for cliente in result["items"]]

        return ClientePaginatedResponse(
            items=items,
            total=result["total"],
            page=result["page"],
            limit=result["limit"],
            pages=result["pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )

    async def soft_delete_cliente(self, cliente_id: int, deleted_by: Optional[int] = None) -> ClienteOperationResult:
        """Soft delete cliente"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if cliente.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El cliente ya está eliminado"
            )

        success = await self.cliente_repository.soft_delete(cliente_id, deleted_by)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo eliminar el cliente"
            )

        return ClienteOperationResult(
            success=True,
            message="Cliente eliminado exitosamente",
            cliente_id=cliente_id
        )

    async def restore_cliente(self, cliente_id: int, updated_by: Optional[int] = None) -> ClienteOperationResult:
        """Restore soft deleted cliente"""
        cliente = await self.cliente_repository.get_by_id_include_deleted(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if not cliente.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El cliente no está eliminado"
            )

        success = await self.cliente_repository.restore(cliente_id, updated_by)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo restaurar el cliente"
            )

        return ClienteOperationResult(
            success=True,
            message="Cliente restaurado exitosamente",
            cliente_id=cliente_id
        )

    async def activate_cliente(self, cliente_id: int, updated_by: Optional[int] = None) -> ClienteOperationResult:
        """Activate cliente"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if cliente.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede activar un cliente eliminado. Primero restaurarlo."
            )

        if cliente.is_status:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El cliente ya está activo"
            )

        success = await self.cliente_repository.activate(cliente_id, updated_by)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo activar el cliente"
            )

        return ClienteOperationResult(
            success=True,
            message="Cliente activado exitosamente",
            cliente_id=cliente_id
        )

    async def deactivate_cliente(self, cliente_id: int, updated_by: Optional[int] = None) -> ClienteOperationResult:
        """Deactivate cliente and their credit if applicable"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if cliente.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede desactivar un cliente eliminado"
            )

        if not cliente.is_status:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El cliente ya está inactivo"
            )

        success = await self.cliente_repository.deactivate(cliente_id, updated_by)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo desactivar el cliente"
            )

        message = "Cliente desactivado exitosamente"
        if cliente.tiene_credito:
            message += " y su crédito ha sido revocado"

        return ClienteOperationResult(
            success=True,
            message=message,
            cliente_id=cliente_id
        )

    async def actualizar_credito(
        self, 
        cliente_id: int, 
        credito_data: ClienteCreditoUpdate,
        updated_by: Optional[int] = None
    ) -> ClienteOperationResult:
        """Update cliente credit configuration"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if cliente.deleted_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede otorgar crédito a un cliente eliminado"
            )

        if not cliente.puede_solicitar_credito:
            reasons = []
            if not cliente.is_status:
                reasons.append("está inactivo")
            if cliente.lista_negra:
                reasons.append("está en lista negra")
            if not cliente.es_mayor_de_edad:
                reasons.append("es menor de edad")
            
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No se puede otorgar crédito porque el cliente {' y '.join(reasons)}"
            )

        try:
            cliente.actualizar_credito(
                limite_credito=credito_data.limite_credito,
                plazo_max_meses=credito_data.plazo_max_meses,
                updated_by=updated_by
            )

            await self.cliente_repository.update(cliente)

            return ClienteOperationResult(
                success=True,
                message=f"Crédito actualizado: Q{credito_data.limite_credito} por {credito_data.plazo_max_meses} meses",
                cliente_id=cliente_id
            )

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

    async def desactivar_credito(self, cliente_id: int, updated_by: Optional[int] = None) -> ClienteOperationResult:
        """Deactivate cliente credit"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if not cliente.tiene_credito:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El cliente no tiene crédito activo"
            )

        cliente.desactivar_credito(updated_by)
        await self.cliente_repository.update(cliente)

        return ClienteOperationResult(
            success=True,
            message="Crédito desactivado exitosamente",
            cliente_id=cliente_id
        )

    async def agregar_a_lista_negra(self, cliente_id: int, updated_by: Optional[int] = None) -> ClienteOperationResult:
        """Add cliente to blacklist and deactivate credit"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if cliente.lista_negra:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El cliente ya está en lista negra"
            )

        had_credit = cliente.tiene_credito
        cliente.agregar_a_lista_negra(updated_by)
        await self.cliente_repository.update(cliente)

        message = "Cliente agregado a lista negra"
        if had_credit:
            message += " y su crédito ha sido revocado"

        return ClienteOperationResult(
            success=True,
            message=message,
            cliente_id=cliente_id
        )

    async def quitar_de_lista_negra(self, cliente_id: int, updated_by: Optional[int] = None) -> ClienteOperationResult:
        """Remove cliente from blacklist"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        if not cliente.lista_negra:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El cliente no está en lista negra"
            )

        cliente.quitar_de_lista_negra(updated_by)
        await self.cliente_repository.update(cliente)

        return ClienteOperationResult(
            success=True,
            message="Cliente removido de lista negra",
            cliente_id=cliente_id
        )

    # Business-specific queries

    async def get_clientes_con_credito(
        self, 
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> ClientePaginatedResponse:
        """Get clientes with active credit"""
        result = await self.cliente_repository.get_clientes_con_credito(sucursal_id, page, limit)
        
        items = [self._cliente_to_list_item(cliente) for cliente in result["items"]]

        return ClientePaginatedResponse(
            items=items,
            total=result["total"],
            page=result["page"],
            limit=result["limit"],
            pages=result["pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )

    async def get_clientes_lista_negra(self, page: int = 1, limit: int = 20) -> ClientePaginatedResponse:
        """Get clientes in blacklist"""
        result = await self.cliente_repository.get_clientes_lista_negra(page, limit)
        
        items = [self._cliente_to_list_item(cliente) for cliente in result["items"]]

        return ClientePaginatedResponse(
            items=items,
            total=result["total"],
            page=result["page"],
            limit=result["limit"],
            pages=result["pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )

    async def get_clientes_sin_actividad(
        self, 
        dias: int = 90,
        page: int = 1,
        limit: int = 20
    ) -> ClientePaginatedResponse:
        """Get clientes without activity in specified days"""
        result = await self.cliente_repository.get_clientes_sin_actividad(dias, page, limit)
        
        items = [self._cliente_to_list_item(cliente) for cliente in result["items"]]

        return ClientePaginatedResponse(
            items=items,
            total=result["total"],
            page=result["page"],
            limit=result["limit"],
            pages=result["pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )

    async def get_estadisticas_credito(self) -> ClienteEstadisticas:
        """Get credit statistics"""
        stats = await self.cliente_repository.get_estadisticas_credito()

        return ClienteEstadisticas(
            total_clientes=stats["total_clientes"],
            clientes_activos=stats["clientes_activos"],
            clientes_con_credito=stats["clientes_con_credito"],
            clientes_lista_negra=stats["clientes_lista_negra"],
            limite_credito_total=stats["limite_credito_total"],
            promedio_score_riesgo=stats["promedio_score_riesgo"],
            promedio_limite_credito=stats["promedio_limite_credito"]
        )

    # ========================
    # MÉTODOS DE AUTENTICACIÓN
    # ========================

    async def create_cliente_with_auth(
        self,
        cliente_data: ClienteCreate,
        password_hash: str,
        email_verification_token: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> ClienteResponse:
        """Create a new cliente with authentication data"""

        # Validar que el email no exista
        if await self.cliente_repository.exists_by_email(cliente_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está registrado"
            )

        # Crear entidad cliente
        cliente = Cliente.create_new(
            nombres=cliente_data.nombres,
            apellidos=cliente_data.apellidos,
            telefono=cliente_data.telefono,
            email=cliente_data.email,
            nit=cliente_data.nit,
            dpi=cliente_data.dpi,
            fecha_nacimiento=cliente_data.fecha_nacimiento,
            genero=cliente_data.genero,
            sucursal_id=cliente_data.sucursal_id,
            created_by=created_by
        )

        # Establecer datos de autenticación
        cliente.establecer_password(password_hash)
        if email_verification_token:
            cliente.generar_token_verificacion(email_verification_token)

        # Guardar en repositorio
        saved_cliente = await self.cliente_repository.create(cliente)
        return self._cliente_to_response(saved_cliente)

    async def get_cliente_by_email(self, email: str) -> Optional[ClienteResponse]:
        """Get cliente by email for authentication"""
        cliente = await self.cliente_repository.get_by_email(email)
        if not cliente:
            return None
        return self._cliente_to_response(cliente)

    async def registro_intento_login_exitoso(self, cliente_id: int) -> None:
        """Register successful login attempt"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente no encontrado"
            )

        cliente.registro_intento_login_exitoso()
        await self.cliente_repository.update(cliente)

    async def registro_intento_login_fallido(self, cliente_id: int) -> None:
        """Register failed login attempt"""
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            return  # No revelar que el cliente no existe

        cliente.registro_intento_login_fallido()
        await self.cliente_repository.update(cliente)

    async def verificar_email(self, verification_token: str) -> bool:
        """Verify cliente email with token"""
        cliente = await self.cliente_repository.get_by_verification_token(verification_token)
        if not cliente:
            return False

        cliente.verificar_email()
        await self.cliente_repository.update(cliente)
        return True

    async def solicitar_reset_password(self, email: str) -> None:
        """Request password reset for cliente"""
        cliente = await self.cliente_repository.get_by_email(email)
        if not cliente:
            return  # No revelar que el email no existe

        # Generar token de reset (esto debería ser un token único)
        import secrets
        reset_token = secrets.token_urlsafe(32)

        cliente.generar_token_reset_password(reset_token)
        await self.cliente_repository.update(cliente)

        # TODO: Enviar email con el token de reset
        # await self.email_service.enviar_reset_password(email, reset_token)

    async def reset_password(self, reset_token: str, new_password_hash: str) -> bool:
        """Reset cliente password with token"""
        cliente = await self.cliente_repository.get_by_reset_token(reset_token)
        if not cliente or not cliente.token_reset_valido:
            return False

        cliente.establecer_password(new_password_hash)
        cliente.limpiar_token_reset_password()
        await self.cliente_repository.update(cliente)
        return True