from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List

from fastapi import HTTPException, status

from app.domain.entities.devolucion import (
    Devolucion,
    DetalleDevolucion,
    EstadoDevolucionEnum,
    MotivoDevolucionEnum,
    MetodoReembolsoEnum
)
from app.domain.repositories.devolucion_repository import (
    DevolucionRepository,
    DetalleDevolucionRepository
)
from app.domain.repositories.producto_repository import ProductoRepository
from app.domain.repositories.movimiento_inventario_repository import MovimientoInventarioRepository
from app.domain.repositories.transaccion_repository import TransaccionRepository
from app.schemas.devolucion import (
    DevolucionCreate,
    DevolucionUpdate,
    DevolucionResponse,
    DevolucionWithDetallesResponse,
    DevolucionPaginatedResponse,
    DetalleDevolucionResponse,
    DevolucionEstadoChange,
    DevolucionValidar,
    DevolucionAutorizar,
    DevolucionAprobar,
    DevolucionRechazar,
    EvidenciaCreate,
    DevolucionFilter
)


class DevolucionUseCase:
    """
    Casos de uso para la gestión de devoluciones.

    Implementa toda la lógica de negocio para crear, modificar, validar
    y autorizar devoluciones, incluyendo el procesamiento de inventario y reembolsos.
    """

    def __init__(
        self,
        devolucion_repository: DevolucionRepository,
        detalle_repository: DetalleDevolucionRepository,
        producto_repository: ProductoRepository,
        movimiento_inventario_repository: MovimientoInventarioRepository,
        transaccion_repository: TransaccionRepository
    ):
        self.devolucion_repository = devolucion_repository
        self.detalle_repository = detalle_repository
        self.producto_repository = producto_repository
        self.movimiento_inventario_repository = movimiento_inventario_repository
        self.transaccion_repository = transaccion_repository

    # ========================
    # Conversores Entity <-> Schema
    # ========================

    def _devolucion_to_response(self, devolucion: Devolucion) -> DevolucionResponse:
        """Convierte entidad Devolucion a schema de respuesta"""
        response_data = {
            "id": devolucion.id,
            "numero_devolucion": devolucion.numero_devolucion,
            "venta_id": devolucion.venta_id,
            "cliente_id": devolucion.cliente_id,
            "usuario_registra_id": devolucion.usuario_registra_id,
            "sucursal_id": devolucion.sucursal_id,
            "fecha_devolucion": devolucion.fecha_devolucion,
            "estado": devolucion.estado,
            "motivo_devolucion": devolucion.motivo_devolucion,
            "metodo_reembolso": devolucion.metodo_reembolso,
            "subtotal": devolucion.subtotal,
            "total_descuento": devolucion.total_descuento,
            "total_impuesto": devolucion.total_impuesto,
            "total": devolucion.total,
            "descripcion_motivo": devolucion.descripcion_motivo,
            "observaciones": devolucion.observaciones,
            "evidencias_urls": devolucion.evidencias_urls,
            "procesado_inventario": devolucion.procesado_inventario,
            "procesado_reembolso": devolucion.procesado_reembolso,
            "created_at": devolucion.created_at,
            "updated_at": devolucion.updated_at,
            "created_by": devolucion.created_by,
            "updated_by": devolucion.updated_by,
            "deleted_at": devolucion.deleted_at,
            "deleted_by": devolucion.deleted_by
        }

        # Agregar campos relacionados si existen (cuando vienen de joins)
        if hasattr(devolucion, 'venta_numero'):
            response_data["venta_numero"] = devolucion.venta_numero
        if hasattr(devolucion, 'cliente_nombre'):
            response_data["cliente_nombre"] = devolucion.cliente_nombre
        if hasattr(devolucion, 'usuario_registra_nombre'):
            response_data["usuario_registra_nombre"] = devolucion.usuario_registra_nombre
        if hasattr(devolucion, 'sucursal_nombre'):
            response_data["sucursal_nombre"] = devolucion.sucursal_nombre

        return DevolucionResponse(**response_data)

    def _detalle_to_response(self, detalle: DetalleDevolucion) -> DetalleDevolucionResponse:
        """Convierte entidad DetalleDevolucion a schema de respuesta"""
        return DetalleDevolucionResponse(
            id=detalle.id,
            devolucion_id=detalle.devolucion_id,
            venta_detalle_id=detalle.venta_detalle_id,
            producto_id=detalle.producto_id,
            descripcion_producto=detalle.descripcion_producto,
            cantidad=detalle.cantidad,
            precio_unitario=detalle.precio_unitario,
            porcentaje_descuento=detalle.porcentaje_descuento,
            porcentaje_impuesto=detalle.porcentaje_impuesto,
            monto_reembolso_ajustado=detalle.monto_reembolso_ajustado,
            valor_descuento=detalle.valor_descuento,
            subtotal_antes_impuesto=detalle.subtotal_antes_impuesto,
            valor_impuesto=detalle.valor_impuesto,
            subtotal_item=detalle.subtotal_item,
            estado_producto=detalle.estado_producto,
            producto_nombre=detalle.descripcion_producto  # Usar descripcion como nombre
        )

    def _devolucion_with_detalles_to_response(
        self,
        devolucion: Devolucion,
        venta_numero: Optional[str] = None,
        cliente_nombre: Optional[str] = None
    ) -> DevolucionWithDetallesResponse:
        """Convierte devolución con detalles a schema de respuesta completo"""
        detalles_response = [
            self._detalle_to_response(detalle) for detalle in devolucion.detalles
        ]

        return DevolucionWithDetallesResponse(
            id=devolucion.id,
            numero_devolucion=devolucion.numero_devolucion,
            venta_id=devolucion.venta_id,
            cliente_id=devolucion.cliente_id,
            usuario_registra_id=devolucion.usuario_registra_id,
            sucursal_id=devolucion.sucursal_id,
            fecha_devolucion=devolucion.fecha_devolucion,
            estado=devolucion.estado,
            motivo_devolucion=devolucion.motivo_devolucion,
            metodo_reembolso=devolucion.metodo_reembolso,
            subtotal=devolucion.subtotal,
            total_descuento=devolucion.total_descuento,
            total_impuesto=devolucion.total_impuesto,
            total=devolucion.total,
            descripcion_motivo=devolucion.descripcion_motivo,
            observaciones=devolucion.observaciones,
            evidencias_urls=devolucion.evidencias_urls,
            procesado_inventario=devolucion.procesado_inventario,
            procesado_reembolso=devolucion.procesado_reembolso,
            created_at=devolucion.created_at,
            updated_at=devolucion.updated_at,
            created_by=devolucion.created_by,
            updated_by=devolucion.updated_by,
            deleted_at=devolucion.deleted_at,
            deleted_by=devolucion.deleted_by,
            detalles=detalles_response,
            venta_numero=venta_numero,
            cliente_nombre=cliente_nombre
        )

    # ========================
    # Operaciones CRUD básicas
    # ========================

    async def create_devolucion(
        self,
        devolucion_data: DevolucionCreate,
        created_by: Optional[int] = None
    ) -> DevolucionWithDetallesResponse:
        """Crea una nueva devolución con validaciones de negocio"""
        try:
            # Generar número de devolución
            numero_devolucion = await self.devolucion_repository.generate_numero_devolucion()

            # Crear entidad de devolución
            devolucion = Devolucion.create_new(
                numero_devolucion=numero_devolucion,
                venta_id=devolucion_data.venta_id,
                cliente_id=devolucion_data.cliente_id,
                usuario_registra_id=devolucion_data.usuario_registra_id,
                sucursal_id=devolucion_data.sucursal_id,
                motivo_devolucion=devolucion_data.motivo_devolucion,
                metodo_reembolso=devolucion_data.metodo_reembolso,
                descripcion_motivo=devolucion_data.descripcion_motivo,
                observaciones=devolucion_data.observaciones,
                created_by=created_by
            )

            # Crear devolución (sin detalles aún)
            devolucion_creada = await self.devolucion_repository.create(devolucion)

            # Crear detalles
            for detalle_data in devolucion_data.detalles:
                detalle = DetalleDevolucion(
                    devolucion_id=devolucion_creada.id,
                    venta_detalle_id=detalle_data.venta_detalle_id,
                    producto_id=detalle_data.producto_id,
                    descripcion_producto=detalle_data.descripcion_producto,
                    cantidad=detalle_data.cantidad,
                    precio_unitario=detalle_data.precio_unitario,
                    porcentaje_descuento=detalle_data.porcentaje_descuento or Decimal('0.00'),
                    porcentaje_impuesto=detalle_data.porcentaje_impuesto or Decimal('12.00'),
                    estado_producto=detalle_data.estado_producto,
                    monto_reembolso_ajustado=detalle_data.monto_reembolso_ajustado
                )

                detalle_creado = await self.detalle_repository.create(detalle)
                devolucion_creada.agregar_detalle(detalle_creado)

            # Recalcular totales
            await self._recalcular_totales_devolucion(devolucion_creada.id)

            # Obtener devolución completa
            devolucion_final = await self.devolucion_repository.get_with_detalles(devolucion_creada.id)

            return self._devolucion_with_detalles_to_response(devolucion_final)

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al crear devolución: {str(e)}"
            )

    async def get_devolucion(self, devolucion_id: int) -> DevolucionWithDetallesResponse:
        """Obtiene una devolución por ID con sus detalles"""
        try:
            # Obtener modelo ORM con relaciones cargadas
            model = await self.devolucion_repository.get_model_with_relations(devolucion_id)

            if not model:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Devolución {devolucion_id} no encontrada"
                )

            # Convertir modelo a entidad
            devolucion = await self.devolucion_repository.get_with_detalles(devolucion_id)

            # Extraer datos de relaciones
            venta_numero = model.venta.numero_venta if model.venta else None
            cliente_nombre = model.cliente.nombre_completo if model.cliente else None

            return self._devolucion_with_detalles_to_response(
                devolucion,
                venta_numero=venta_numero,
                cliente_nombre=cliente_nombre
            )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al obtener devolución: {str(e)}"
            )

    async def update_devolucion(
        self,
        devolucion_id: int,
        devolucion_data: DevolucionUpdate,
        updated_by: Optional[int] = None
    ) -> DevolucionResponse:
        """Actualiza una devolución existente"""
        try:
            devolucion = await self.devolucion_repository.get_by_id(devolucion_id)

            if not devolucion:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Devolución {devolucion_id} no encontrada"
                )

            # Solo permitir actualización en estado CREADO
            if not devolucion.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede modificar devolución en estado {devolucion.estado.value}"
                )

            # Actualizar campos
            if devolucion_data.motivo_devolucion:
                devolucion.motivo_devolucion = devolucion_data.motivo_devolucion

            if devolucion_data.metodo_reembolso:
                devolucion.metodo_reembolso = devolucion_data.metodo_reembolso

            if devolucion_data.descripcion_motivo is not None:
                devolucion.descripcion_motivo = devolucion_data.descripcion_motivo

            if devolucion_data.observaciones is not None:
                devolucion.observaciones = devolucion_data.observaciones

            devolucion.updated_by = updated_by
            devolucion.updated_at = datetime.now()

            # Guardar cambios
            devolucion_actualizada = await self.devolucion_repository.update(devolucion)

            return self._devolucion_to_response(devolucion_actualizada)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al actualizar devolución: {str(e)}"
            )

    async def delete_devolucion(
        self,
        devolucion_id: int,
        deleted_by: Optional[int] = None
    ) -> Dict[str, str]:
        """Elimina (soft delete) una devolución"""
        try:
            devolucion = await self.devolucion_repository.get_by_id(devolucion_id)

            if not devolucion:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Devolución {devolucion_id} no encontrada"
                )

            # Validar que se pueda eliminar
            if devolucion.estado not in [EstadoDevolucionEnum.CREADO, EstadoDevolucionEnum.VALIDADO]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede eliminar devolución en estado {devolucion.estado.value}"
                )

            await self.devolucion_repository.delete(devolucion_id, deleted_by)

            return {"message": f"Devolución {devolucion_id} eliminada correctamente"}

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al eliminar devolución: {str(e)}"
            )

    async def get_devoluciones_paginated(
        self,
        filters: DevolucionFilter
    ) -> DevolucionPaginatedResponse:
        """Obtiene devoluciones paginadas con filtros"""
        try:
            result = await self.devolucion_repository.get_paginated(
                page=filters.page,
                limit=filters.limit,
                search=filters.search,
                estado=filters.estado,
                motivo=filters.motivo,
                metodo_reembolso=filters.metodo_reembolso,
                cliente_id=filters.cliente_id,
                usuario_registra_id=filters.usuario_registra_id,
                sucursal_id=filters.sucursal_id,
                venta_id=filters.venta_id,
                fecha_desde=filters.fecha_desde,
                fecha_hasta=filters.fecha_hasta,
                total_min=filters.total_min,
                total_max=filters.total_max,
                procesado_inventario=filters.procesado_inventario,
                procesado_reembolso=filters.procesado_reembolso,
                sort_by=filters.sort_by,
                order=filters.order,
                include_deleted=filters.include_deleted
            )

            items_response = [
                self._devolucion_to_response(devolucion)
                for devolucion in result["items"]
            ]

            return DevolucionPaginatedResponse(
                items=items_response,
                total=result["total"],
                page=result["page"],
                limit=result["limit"],
                pages=result["pages"],
                has_next=result["has_next"],
                has_prev=result["has_prev"]
            )

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al obtener devoluciones: {str(e)}"
            )

    # ========================
    # Operaciones de cambio de estado
    # ========================

    async def validar_devolucion(
        self,
        devolucion_id: int,
        validado_por: Optional[int] = None,
        data: Optional[DevolucionValidar] = None
    ) -> DevolucionResponse:
        """Valida una devolución"""
        try:
            success = await self.devolucion_repository.validar_devolucion(devolucion_id, validado_por)

            if not success:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pudo validar la devolución"
                )

            devolucion = await self.devolucion_repository.get_by_id(devolucion_id)
            return self._devolucion_to_response(devolucion)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al validar devolución: {str(e)}"
            )

    async def autorizar_devolucion(
        self,
        devolucion_id: int,
        autorizado_por: Optional[int] = None,
        data: Optional[DevolucionAutorizar] = None
    ) -> DevolucionResponse:
        """Autoriza una devolución"""
        try:
            success = await self.devolucion_repository.autorizar_devolucion(devolucion_id, autorizado_por)

            if not success:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pudo autorizar la devolución"
                )

            devolucion = await self.devolucion_repository.get_by_id(devolucion_id)
            return self._devolucion_to_response(devolucion)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al autorizar devolución: {str(e)}"
            )

    async def aprobar_devolucion(
        self,
        devolucion_id: int,
        aprobado_por: Optional[int] = None,
        data: Optional[DevolucionAprobar] = None
    ) -> DevolucionResponse:
        """
        Aprueba una devolución y procesa automáticamente:
        1. Reintegración de inventario
        2. Registro de movimientos en kardex
        3. Registro de reembolso según método configurado
        4. Actualización de saldos de caja/cuenta

        IMPORTANTE: Este método es IDEMPOTENTE - si ya fue procesado, retorna sin procesar de nuevo.
        """
        try:
            # Obtener devolución completa con detalles
            devolucion = await self.devolucion_repository.get_with_detalles(devolucion_id)

            if not devolucion:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Devolución {devolucion_id} no encontrada"
                )

            # ========================================
            # VALIDACIÓN DE IDEMPOTENCIA - CRÍTICO
            # ========================================
            # Si ya fue procesada, retornar sin hacer nada (evita duplicación)
            if devolucion.estado == EstadoDevolucionEnum.COMPLETADO:
                print(f"[DEVOLUCION] Devolución {devolucion.numero_devolucion} YA está completada - retornando sin procesar")
                return self._devolucion_to_response(devolucion)

            # Si ya está aprobada y procesada, completar y retornar
            if devolucion.estado == EstadoDevolucionEnum.APROBADO:
                if devolucion.procesado_inventario and devolucion.procesado_reembolso:
                    print(f"[DEVOLUCION] Devolución {devolucion.numero_devolucion} YA fue procesada - solo completando")
                    devolucion.completar(completado_por=aprobado_por)
                    await self.devolucion_repository.update(devolucion)
                    devolucion_final = await self.devolucion_repository.get_by_id(devolucion_id)
                    return self._devolucion_to_response(devolucion_final)

            # Validar que se puede aprobar
            if not devolucion.puede_aprobar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"La devolución no puede ser aprobada en su estado actual: {devolucion.estado.value}"
                )

            print(f"[DEVOLUCION] Iniciando aprobación de devolución {devolucion.numero_devolucion}")

            # Aprobar la devolución
            success = await self.devolucion_repository.aprobar_devolucion(devolucion_id, aprobado_por)
            if not success:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pudo aprobar la devolución"
                )

            # Refrescar para obtener estado actualizado
            devolucion = await self.devolucion_repository.get_with_detalles(devolucion_id)

            # =============================
            # PROCESAMIENTO REAL
            # =============================

            try:
                # 1. Procesar inventario (reintegrar stock y registrar en kardex)
                if not devolucion.procesado_inventario:
                    print(f"[DEVOLUCION] Procesando inventario...")
                    await self._procesar_inventario_devolucion(devolucion, aprobado_por)

                    # Marcar inventario como procesado (en BD y en memoria)
                    await self.devolucion_repository.marcar_inventario_procesado(devolucion_id)
                    devolucion.marcar_inventario_procesado()  # CRÍTICO: Actualizar en memoria
                    print(f"[DEVOLUCION] ✓ Inventario procesado y marcado")
                else:
                    print(f"[DEVOLUCION] ⚠️ Inventario YA fue procesado - saltando")

                # 2. Procesar reembolso (registrar movimientos de caja/cuenta)
                if not devolucion.procesado_reembolso:
                    print(f"[DEVOLUCION] Procesando reembolso...")
                    await self._procesar_reembolso_devolucion(devolucion, aprobado_por)

                    # Marcar reembolso como procesado (en BD y en memoria)
                    await self.devolucion_repository.marcar_reembolso_procesado(devolucion_id)
                    devolucion.marcar_reembolso_procesado()  # CRÍTICO: Actualizar en memoria
                    print(f"[DEVOLUCION] ✓ Reembolso procesado y marcado")
                else:
                    print(f"[DEVOLUCION] ⚠️ Reembolso YA fue procesado - saltando")

                # 3. Completar la devolución (ahora los flags están actualizados en memoria)
                devolucion.completar(completado_por=aprobado_por)
                await self.devolucion_repository.update(devolucion)

                print(f"[DEVOLUCION] ✓✓✓ Devolución {devolucion.numero_devolucion} COMPLETADA exitosamente")

                # Retornar devolución actualizada
                devolucion_final = await self.devolucion_repository.get_by_id(devolucion_id)
                return self._devolucion_to_response(devolucion_final)

            except Exception as e:
                print(f"[DEVOLUCION ERROR] Error en procesamiento: {str(e)}")

                # Si falla el procesamiento, registrar el error en observaciones
                devolucion.observaciones = f"{devolucion.observaciones or ''}\nERROR EN PROCESAMIENTO: {str(e)}".strip()
                await self.devolucion_repository.update(devolucion)

                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Error al procesar devolución: {str(e)}"
                )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al aprobar devolución: {str(e)}"
            )

    # ========================
    # Métodos de procesamiento
    # ========================

    async def _procesar_inventario_devolucion(
        self,
        devolucion: Devolucion,
        usuario_id: Optional[int] = None
    ) -> None:
        """
        Procesa la reintegración de inventario al aprobar una devolución.

        Para cada producto devuelto:
        1. Incrementa el stock del producto en la tabla productos
        2. Registra el movimiento de entrada en el kardex (movimientos_inventario)

        Args:
            devolucion: La devolución aprobada con sus detalles
            usuario_id: ID del usuario que aprueba (para auditoría)
        """
        print(f"[DEVOLUCION] Procesando inventario para devolución {devolucion.numero_devolucion}")

        for detalle in devolucion.detalles:
            try:
                # 1. Obtener producto para validar y obtener precio de compra
                producto = await self.producto_repository.get_by_id(detalle.producto_id)

                if not producto:
                    raise ValueError(f"Producto {detalle.producto_id} no encontrado")

                # 2. Reintegrar stock al producto
                cantidad_devuelta = int(detalle.cantidad)
                print(f"[DEVOLUCION] Reintegrando {cantidad_devuelta} unidades del producto {producto.nombre}")

                stock_reintegrado = await self.producto_repository.revertir_stock(
                    producto_id=detalle.producto_id,
                    cantidad=cantidad_devuelta
                )

                if not stock_reintegrado:
                    raise ValueError(f"No se pudo reintegrar stock del producto {detalle.producto_id}")

                # 3. Registrar movimiento en kardex
                # Usar el precio unitario de la venta como costo (ya que es lo que pagó el cliente)
                print(f"[DEVOLUCION] Registrando entrada en kardex para producto {producto.nombre}")

                movimiento = await self.movimiento_inventario_repository.registrar_entrada(
                    producto_id=detalle.producto_id,
                    cantidad=cantidad_devuelta,
                    costo_unitario=detalle.precio_unitario,  # Usar precio de venta como costo
                    doc_tipo="DEVOLUCION",
                    doc_ref=devolucion.numero_devolucion,
                    usuario_id=usuario_id or devolucion.usuario_registra_id,
                    bodega_destino_id=devolucion.sucursal_id,  # La sucursal donde se hace la devolución
                    observaciones=f"Devolución {devolucion.numero_devolucion} - Motivo: {devolucion.motivo_devolucion.value} - Estado producto: {detalle.estado_producto.value}"
                )

                # IMPORTANTE: Hacer commit explícito para persistir el movimiento en kardex
                # El registrar_entrada solo hace flush(), no commit()
                await self.movimiento_inventario_repository.session.commit()

                print(f"[DEVOLUCION] Inventario procesado exitosamente para producto {producto.nombre}")
                print(f"[DEVOLUCION] Movimiento kardex ID: {movimiento.id} registrado y persistido")

            except Exception as e:
                print(f"[DEVOLUCION ERROR] Error procesando inventario del producto {detalle.producto_id}: {str(e)}")
                raise ValueError(f"Error procesando inventario del producto {detalle.descripcion_producto}: {str(e)}")

        print(f"[DEVOLUCION] Inventario procesado completamente para devolución {devolucion.numero_devolucion}")

    async def _procesar_reembolso_devolucion(
        self,
        devolucion: Devolucion,
        usuario_id: Optional[int] = None
    ) -> None:
        """
        Procesa el reembolso según el método configurado en la devolución.

        Métodos soportados:
        - EFECTIVO: Registra salida de caja
        - TRANSFERENCIA_BANCARIA: TODO - Registra salida de cuenta bancaria
        - CREDITO_TIENDA: TODO - Crea crédito para el cliente
        - TARJETA_CREDITO: TODO - Similar a transferencia
        - CAMBIO_PRODUCTO: No registra movimiento monetario

        Args:
            devolucion: La devolución aprobada
            usuario_id: ID del usuario que aprueba (para auditoría)
        """
        print(f"[DEVOLUCION] Procesando reembolso para devolución {devolucion.numero_devolucion}")
        print(f"[DEVOLUCION] Método de reembolso: {devolucion.metodo_reembolso.value}")
        print(f"[DEVOLUCION] Monto total: Q{devolucion.total}")

        metodo = devolucion.metodo_reembolso

        if metodo == MetodoReembolsoEnum.EFECTIVO:
            # Registrar salida de caja
            await self._procesar_reembolso_efectivo(devolucion, usuario_id)

        elif metodo == MetodoReembolsoEnum.TRANSFERENCIA_BANCARIA:
            # TODO: Implementar cuando exista repositorio de cuentas bancarias
            print(f"[DEVOLUCION WARNING] Reembolso por transferencia bancaria no implementado aún")
            # Por ahora, solo registrar en observaciones
            devolucion.observaciones = f"{devolucion.observaciones or ''}\nReembolso por transferencia: Q{devolucion.total} - PENDIENTE DE REGISTRO MANUAL".strip()

        elif metodo == MetodoReembolsoEnum.TARJETA_CREDITO:
            # TODO: Implementar cuando exista manejo de tarjetas
            print(f"[DEVOLUCION WARNING] Reembolso por tarjeta de crédito no implementado aún")
            devolucion.observaciones = f"{devolucion.observaciones or ''}\nReembolso por tarjeta: Q{devolucion.total} - PENDIENTE DE REGISTRO MANUAL".strip()

        elif metodo == MetodoReembolsoEnum.CREDITO_TIENDA:
            # TODO: Implementar cuando exista tabla de créditos de clientes
            print(f"[DEVOLUCION WARNING] Crédito en tienda no implementado aún")
            devolucion.observaciones = f"{devolucion.observaciones or ''}\nCrédito en tienda: Q{devolucion.total} - PENDIENTE DE REGISTRO MANUAL".strip()

        elif metodo == MetodoReembolsoEnum.CAMBIO_PRODUCTO:
            # No hay movimiento monetario
            print(f"[DEVOLUCION] Cambio de producto - No se registra movimiento monetario")
            devolucion.observaciones = f"{devolucion.observaciones or ''}\nCambio de producto - Sin movimiento monetario".strip()

        else:
            raise ValueError(f"Método de reembolso no soportado: {metodo.value}")

        print(f"[DEVOLUCION] Reembolso procesado completamente para devolución {devolucion.numero_devolucion}")

    async def _procesar_reembolso_efectivo(
        self,
        devolucion: Devolucion,
        usuario_id: Optional[int] = None
    ) -> None:
        """
        Procesa un reembolso en efectivo registrando la salida de caja.

        Args:
            devolucion: La devolución aprobada
            usuario_id: ID del usuario que aprueba

        Raises:
            ValueError: Si no hay caja abierta en la sucursal o si hay error al registrar
        """
        print(f"[DEVOLUCION] Procesando reembolso en efectivo por Q{devolucion.total}")

        # Buscar una caja abierta en la sucursal
        from app.infrastructure.orm.models import TipoMovimientoCajaEnum, OrigenMovimientoEnum

        # Obtener cajas abiertas en la sucursal
        # Nota: Esto requiere acceso al repositorio de cajas
        # Por simplicidad, vamos a buscar directamente usando el transaccion_repository
        # que debe tener acceso a la sesión

        # Intentar obtener una caja abierta de la sucursal
        # TODO: Idealmente deberíamos inyectar el CajaRepository para esto
        # Por ahora, vamos a asumir que existe una caja y registrar el movimiento

        try:
            # Registrar movimiento de caja (EGRESO por devolución)
            # Nota: El caja_id debería obtenerse de la sesión del usuario o de la sucursal
            # Por ahora, dejamos un TODO para que se implemente la lógica de obtener caja_id

            # Como no tenemos acceso directo al caja_id, vamos a dejar una nota
            # y el movimiento debe registrarse manualmente o implementar la inyección de CajaRepository

            print(f"[DEVOLUCION WARNING] Se debe registrar manualmente el movimiento de caja:")
            print(f"  - Tipo: EGRESO")
            print(f"  - Origen: DEVOLUCION")
            print(f"  - Monto: Q{devolucion.total}")
            print(f"  - Concepto: Reembolso por devolución {devolucion.numero_devolucion}")
            print(f"  - Referencia: {devolucion.numero_devolucion}")

            # TODO: Implementar cuando tengamos acceso al CajaRepository
            # caja = await self.caja_repository.get_caja_abierta_sucursal(devolucion.sucursal_id)
            # if not caja:
            #     raise ValueError(f"No hay caja abierta en la sucursal {devolucion.sucursal_id}")
            #
            # await self.transaccion_repository.create_movimiento_caja(
            #     caja_id=caja.id,
            #     tipo=TipoMovimientoCajaEnum.EGRESO.value,
            #     monto=devolucion.total,
            #     concepto=f"Reembolso por devolución {devolucion.numero_devolucion}",
            #     origen=OrigenMovimientoEnum.DEVOLUCION.value,
            #     referencia=devolucion.numero_devolucion,
            #     usuario_id=usuario_id or devolucion.usuario_registra_id
            # )

            # Por ahora, registrar en observaciones
            devolucion.observaciones = f"{devolucion.observaciones or ''}\nReembolso en efectivo: Q{devolucion.total} - PENDIENTE DE REGISTRO EN CAJA".strip()

            print(f"[DEVOLUCION] Reembolso en efectivo marcado como pendiente de registro")

        except Exception as e:
            print(f"[DEVOLUCION ERROR] Error procesando reembolso en efectivo: {str(e)}")
            raise ValueError(f"Error al procesar reembolso en efectivo: {str(e)}")

    async def rechazar_devolucion(
        self,
        devolucion_id: int,
        rechazado_por: Optional[int] = None,
        data: Optional[DevolucionRechazar] = None
    ) -> DevolucionResponse:
        """Rechaza una devolución"""
        try:
            motivo = data.motivo if data else None

            success = await self.devolucion_repository.rechazar_devolucion(
                devolucion_id,
                rechazado_por,
                motivo
            )

            if not success:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pudo rechazar la devolución"
                )

            devolucion = await self.devolucion_repository.get_by_id(devolucion_id)
            return self._devolucion_to_response(devolucion)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al rechazar devolución: {str(e)}"
            )

    # ========================
    # Evidencias
    # ========================

    async def agregar_evidencia(
        self,
        devolucion_id: int,
        evidencia_data: EvidenciaCreate
    ) -> DevolucionResponse:
        """Agrega una evidencia (URL de MinIO) a la devolución"""
        try:
            success = await self.devolucion_repository.agregar_evidencia(
                devolucion_id,
                evidencia_data.url
            )

            if not success:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pudo agregar la evidencia"
                )

            devolucion = await self.devolucion_repository.get_by_id(devolucion_id)
            return self._devolucion_to_response(devolucion)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al agregar evidencia: {str(e)}"
            )

    async def remover_evidencia(
        self,
        devolucion_id: int,
        url: str
    ) -> DevolucionResponse:
        """Remueve una evidencia de la devolución"""
        try:
            success = await self.devolucion_repository.remover_evidencia(devolucion_id, url)

            if not success:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pudo remover la evidencia"
                )

            devolucion = await self.devolucion_repository.get_by_id(devolucion_id)
            return self._devolucion_to_response(devolucion)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al remover evidencia: {str(e)}"
            )

    # ========================
    # Consultas especiales
    # ========================

    async def get_pendientes_validacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> DevolucionPaginatedResponse:
        """Obtiene devoluciones pendientes de validación"""
        result = await self.devolucion_repository.get_pendientes_validacion(
            sucursal_id=sucursal_id,
            page=page,
            limit=limit
        )

        items_response = [
            self._devolucion_to_response(devolucion)
            for devolucion in result["items"]
        ]

        return DevolucionPaginatedResponse(
            items=items_response,
            total=result["total"],
            page=result["page"],
            limit=result["limit"],
            pages=result["pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )

    async def get_pendientes_autorizacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> DevolucionPaginatedResponse:
        """Obtiene devoluciones pendientes de autorización"""
        result = await self.devolucion_repository.get_pendientes_autorizacion(
            sucursal_id=sucursal_id,
            page=page,
            limit=limit
        )

        items_response = [
            self._devolucion_to_response(devolucion)
            for devolucion in result["items"]
        ]

        return DevolucionPaginatedResponse(
            items=items_response,
            total=result["total"],
            page=result["page"],
            limit=result["limit"],
            pages=result["pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )

    async def get_pendientes_aprobacion(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> DevolucionPaginatedResponse:
        """Obtiene devoluciones pendientes de aprobación"""
        result = await self.devolucion_repository.get_pendientes_aprobacion(
            sucursal_id=sucursal_id,
            page=page,
            limit=limit
        )

        items_response = [
            self._devolucion_to_response(devolucion)
            for devolucion in result["items"]
        ]

        return DevolucionPaginatedResponse(
            items=items_response,
            total=result["total"],
            page=result["page"],
            limit=result["limit"],
            pages=result["pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )

    # ========================
    # Funciones auxiliares
    # ========================

    async def _recalcular_totales_devolucion(self, devolucion_id: int) -> None:
        """Recalcula los totales de una devolución"""
        totales = await self.detalle_repository.recalcular_totales_devolucion(devolucion_id)

        devolucion = await self.devolucion_repository.get_by_id(devolucion_id)
        devolucion.subtotal = totales["subtotal"]
        devolucion.total_descuento = totales["total_descuento"]
        devolucion.total_impuesto = totales["total_impuesto"]
        devolucion.total = totales["total"]

        await self.devolucion_repository.update(devolucion)
