from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List

from fastapi import HTTPException, status

from app.domain.entities.venta import Venta, DetalleVenta, EstadoVentaEnum, TipoVentaEnum
from app.domain.repositories.venta_repository import VentaRepository, DetalleVentaRepository
from app.schemas.venta import (
    VentaCreate,
    VentaUpdate,
    VentaResponse,
    VentaPaginatedResponse,
    VentaListItem,
    VentaListParams,
    VentaOperationResult,
    VentaValidationError,
    VentaEstadisticas,
    DetalleVentaCreate,
    DetalleVentaUpdate,
    DetalleVentaResponse,
    VentaWithDetalles,
    VentaCambioEstado,
    VentaCambioEstadoGeneral,
    VentaValidacion,
    VentaAutorizacion
)


class VentaUseCase:
    """
    Casos de uso para la gestión de ventas.

    Implementa toda la lógica de negocio para crear, modificar, validar
    y autorizar ventas, incluyendo el procesamiento de inventario y caja.
    """

    def __init__(
        self,
        venta_repository: VentaRepository,
        detalle_repository: DetalleVentaRepository
    ):
        self.venta_repository = venta_repository
        self.detalle_repository = detalle_repository

    # ========================
    # Conversores Entity <-> Schema
    # ========================

    def _venta_to_response(self, venta: Venta) -> VentaResponse:
        """Convierte entidad Venta a schema de respuesta"""
        return VentaResponse(
            id=venta.id,
            numero_venta=venta.numero_venta,
            cliente_id=venta.cliente_id,
            cliente_nombre=getattr(venta, 'cliente_nombre', None),
            vendedor_id=venta.vendedor_id,
            vendedor_nombre=getattr(venta, 'vendedor_nombre', None),
            sucursal_id=venta.sucursal_id,
            sucursal_nombre=getattr(venta, 'sucursal_nombre', None),
            caja_id=venta.caja_id,
            caja_nombre=getattr(venta, 'caja_nombre', None),
            fecha_venta=venta.fecha_venta,
            estado=venta.estado,
            tipo_venta=venta.tipo_venta,
            origen_venta=venta.origen_venta,
            pedido_id=venta.pedido_id,
            porcentaje_impuesto=venta.porcentaje_impuesto,
            subtotal=venta.subtotal,
            total_descuento=venta.total_descuento,
            total_impuesto=venta.total_impuesto,
            total=venta.total,
            observaciones=venta.observaciones,
            serie_factura=venta.serie_factura,
            numero_factura=venta.numero_factura,
            uuid_factura=venta.uuid_factura,
            fecha_autorizacion_sat=venta.fecha_autorizacion_sat,
            procesado_inventario=venta.procesado_inventario,
            procesado_caja=venta.procesado_caja,
            created_at=venta.created_at,
            updated_at=venta.updated_at,
            created_by=venta.created_by,
            updated_by=venta.updated_by,
            puede_modificar=venta.puede_modificar,
            puede_validar=venta.puede_validar,
            puede_autorizar=venta.puede_autorizar,
            puede_anular=venta.puede_anular
        )

    def _venta_to_list_item(self, venta: Venta) -> VentaListItem:
        """Convierte entidad Venta a item de lista"""
        return VentaListItem(
            id=venta.id,
            numero_venta=venta.numero_venta,
            cliente_id=venta.cliente_id,
            cliente_nombre=getattr(venta, 'cliente_nombre', None),
            vendedor_id=venta.vendedor_id,
            sucursal_id=venta.sucursal_id,
            fecha_venta=venta.fecha_venta,
            estado=venta.estado,
            tipo_venta=venta.tipo_venta,
            total=venta.total,
            procesado_inventario=venta.procesado_inventario,
            procesado_caja=venta.procesado_caja,
            created_at=venta.created_at
        )

    def _detalle_to_response(self, detalle: DetalleVenta) -> DetalleVentaResponse:
        """Convierte entidad DetalleVenta a schema de respuesta"""
        return DetalleVentaResponse(
            id=detalle.id,
            venta_id=detalle.venta_id,
            producto_id=detalle.producto_id,
            descripcion_producto=detalle.descripcion_producto,
            cantidad=detalle.cantidad,
            precio_unitario=detalle.precio_unitario,
            porcentaje_descuento=detalle.porcentaje_descuento,
            valor_descuento=detalle.valor_descuento,
            porcentaje_impuesto=detalle.porcentaje_impuesto,
            valor_impuesto=detalle.valor_impuesto,
            subtotal_antes_impuesto=detalle.subtotal_antes_impuesto,
            subtotal_item=detalle.subtotal_item
        )

    def _venta_with_detalles_to_response(self, venta: Venta) -> VentaWithDetalles:
        """Convierte venta con detalles a schema de respuesta completo"""
        detalles_response = [
            self._detalle_to_response(detalle) for detalle in venta.detalles
        ]

        return VentaWithDetalles(
            venta=self._venta_to_response(venta),
            detalles=detalles_response
        )

    # ========================
    # Operaciones CRUD básicas
    # ========================

    async def create_venta(
        self,
        venta_data: VentaCreate,
        created_by: Optional[int] = None
    ) -> VentaResponse:
        """Crea una nueva venta con validaciones de negocio"""
        try:
            # Validar relaciones
            await self._validate_venta_relationships(venta_data)

            # Generar número de venta
            numero_venta = await self.venta_repository.generate_numero_venta()

            # Crear entidad de venta
            venta = Venta.create_new(
                numero_venta=numero_venta,
                cliente_id=venta_data.cliente_id,
                vendedor_id=venta_data.vendedor_id,
                sucursal_id=venta_data.sucursal_id,
                caja_id=venta_data.caja_id,
                tipo_venta=venta_data.tipo_venta,
                porcentaje_impuesto=venta_data.porcentaje_impuesto or Decimal('12.00'),
                observaciones=venta_data.observaciones,
                created_by=created_by
            )

            # Guardar en repositorio
            venta_creada = await self.venta_repository.create(venta)

            return self._venta_to_response(venta_creada)

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al crear venta: {str(e)}"
            )

    async def get_venta_by_id(self, venta_id: int) -> VentaResponse:
        """Obtiene una venta por ID"""
        venta = await self.venta_repository.get_by_id(venta_id)

        if not venta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Venta con ID {venta_id} no encontrada"
            )

        return self._venta_to_response(venta)

    async def get_venta_with_detalles(self, venta_id: int) -> VentaWithDetalles:
        """Obtiene una venta con todos sus detalles"""
        venta = await self.venta_repository.get_with_detalles(venta_id)

        if not venta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Venta con ID {venta_id} no encontrada"
            )

        return self._venta_with_detalles_to_response(venta)

    async def get_venta_by_numero(self, numero_venta: str) -> VentaResponse:
        """Obtiene una venta por número"""
        venta = await self.venta_repository.get_by_numero_venta(numero_venta)

        if not venta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Venta con número {numero_venta} no encontrada"
            )

        return self._venta_to_response(venta)

    async def update_venta(
        self,
        venta_id: int,
        venta_data: VentaUpdate,
        updated_by: Optional[int] = None
    ) -> VentaResponse:
        """Actualiza una venta existente"""
        try:
            # Obtener venta existente
            venta = await self.venta_repository.get_by_id(venta_id)
            if not venta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Venta con ID {venta_id} no encontrada"
                )

            # Validar que se puede modificar
            if not venta.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede modificar una venta en estado {venta.estado.value}"
                )

            # Actualizar campos permitidos
            if venta_data.cliente_id is not None:
                venta.cliente_id = venta_data.cliente_id

            if venta_data.tipo_venta is not None:
                venta.tipo_venta = venta_data.tipo_venta

            if venta_data.observaciones is not None:
                venta.observaciones = venta_data.observaciones

            if venta_data.porcentaje_impuesto is not None:
                venta.porcentaje_impuesto = venta_data.porcentaje_impuesto

            venta.updated_by = updated_by
            venta.updated_at = datetime.now()

            # Guardar cambios de la venta primero
            await self.venta_repository.update(venta)

            # Manejar actualización de detalles si se proporcionan
            if venta_data.detalles is not None:
                # Eliminar detalles existentes
                await self.detalle_repository.delete_by_venta_id(venta_id)

                # Crear nuevos detalles
                for detalle_data in venta_data.detalles:
                    # Calcular valores del detalle
                    subtotal_antes_descuento = detalle_data.cantidad * detalle_data.precio_unitario
                    descuento_porcentaje = detalle_data.porcentaje_descuento or Decimal('0.00')
                    valor_descuento = (subtotal_antes_descuento * descuento_porcentaje) / Decimal('100')
                    subtotal_antes_impuesto = subtotal_antes_descuento - valor_descuento
                    valor_impuesto = (subtotal_antes_impuesto * venta.porcentaje_impuesto) / Decimal('100')
                    subtotal_item = subtotal_antes_impuesto + valor_impuesto

                    detalle = DetalleVenta(
                        venta_id=venta_id,
                        producto_id=detalle_data.producto_id,
                        descripcion_producto=detalle_data.descripcion_producto,
                        cantidad=detalle_data.cantidad,
                        precio_unitario=detalle_data.precio_unitario,
                        porcentaje_descuento=descuento_porcentaje,
                        valor_descuento=valor_descuento,
                        porcentaje_impuesto=venta.porcentaje_impuesto,
                        valor_impuesto=valor_impuesto,
                        subtotal_antes_impuesto=subtotal_antes_impuesto,
                        subtotal_item=subtotal_item
                    )
                    await self.detalle_repository.create(detalle)

                # Recalcular y actualizar totales de la venta
                totales = await self.venta_repository.recalcular_totales_venta(venta_id)

                # Obtener la venta nuevamente y actualizar sus totales
                venta_actualizada = await self.venta_repository.get_by_id(venta_id)
                venta_actualizada.subtotal = totales["subtotal"]
                venta_actualizada.total_descuento = totales["total_descuento"]
                venta_actualizada.total_impuesto = totales["total_impuesto"]
                venta_actualizada.total = totales["total"]
                await self.venta_repository.update(venta_actualizada)

            # Obtener la venta actualizada con todos los cambios
            venta_final = await self.venta_repository.get_by_id(venta_id)
            return self._venta_to_response(venta_final)

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al actualizar venta: {str(e)}"
            )

    async def delete_venta(self, venta_id: int) -> VentaOperationResult:
        """Elimina una venta (soft delete)"""
        try:
            # Verificar que la venta existe
            venta = await self.venta_repository.get_by_id(venta_id)
            if not venta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Venta con ID {venta_id} no encontrada"
                )

            # Validar que se puede eliminar
            if not venta.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede eliminar una venta en estado {venta.estado.value}"
                )

            # Eliminar venta
            success = await self.venta_repository.delete(venta_id)

            return VentaOperationResult(
                success=success,
                message="Venta eliminada exitosamente" if success else "No se pudo eliminar la venta",
                venta_id=venta_id
            )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al eliminar venta: {str(e)}"
            )

    # ========================
    # Gestión de detalles
    # ========================

    async def agregar_detalle(
        self,
        venta_id: int,
        detalle_data: DetalleVentaCreate
    ) -> DetalleVentaResponse:
        """Agrega un detalle a una venta"""
        try:
            # Verificar que la venta existe y se puede modificar
            venta = await self.venta_repository.get_by_id(venta_id)
            if not venta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Venta con ID {venta_id} no encontrada"
                )

            if not venta.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se pueden agregar detalles a una venta en estado {venta.estado.value}"
                )

            # Validar producto
            try:
                producto_valido = await self.detalle_repository.validate_producto_exists_and_active(detalle_data.producto_id)
                if not producto_valido:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Producto {detalle_data.producto_id} no existe o no está activo"
                    )
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Error al validar producto {detalle_data.producto_id}: {str(e)}"
                )

            # Obtener precio actual del producto si no se especifica
            precio_unitario = detalle_data.precio_unitario
            if not precio_unitario:
                try:
                    precio_actual = await self.detalle_repository.get_precio_actual_producto(detalle_data.producto_id)
                    if not precio_actual:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"No se pudo obtener el precio del producto {detalle_data.producto_id}"
                        )
                    precio_unitario = precio_actual
                except HTTPException:
                    raise
                except Exception as e:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Error al obtener precio del producto {detalle_data.producto_id}: {str(e)}"
                    )

            # Crear detalle
            try:
                detalle = DetalleVenta(
                    id=None,
                    venta_id=venta_id,
                    producto_id=detalle_data.producto_id,
                    descripcion_producto=detalle_data.descripcion_producto,
                    cantidad=detalle_data.cantidad,
                    precio_unitario=precio_unitario,
                    porcentaje_descuento=detalle_data.porcentaje_descuento or Decimal('0.00'),
                    porcentaje_impuesto=detalle_data.porcentaje_impuesto or venta.porcentaje_impuesto
                )
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Error al crear entidad detalle: {str(e)}"
                )

            # Guardar detalle
            try:
                detalle_creado = await self.detalle_repository.create(detalle)
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Error al guardar detalle en base de datos: {str(e)}"
                )

            # Recalcular totales de la venta
            await self._recalcular_totales_venta(venta_id)

            return self._detalle_to_response(detalle_creado)

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al agregar detalle: {str(e)}"
            )

    async def actualizar_detalle(
        self,
        detalle_id: int,
        detalle_data: DetalleVentaUpdate
    ) -> DetalleVentaResponse:
        """Actualiza un detalle de venta"""
        try:
            # Obtener detalle existente
            detalle = await self.detalle_repository.get_by_id(detalle_id)
            if not detalle:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Detalle con ID {detalle_id} no encontrado"
                )

            # Verificar que la venta se puede modificar
            venta = await self.venta_repository.get_by_id(detalle.venta_id)
            if not venta or not venta.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pueden modificar detalles de esta venta"
                )

            # Actualizar campos
            if detalle_data.cantidad is not None:
                detalle.actualizar_cantidad(detalle_data.cantidad)

            if detalle_data.precio_unitario is not None:
                detalle.actualizar_precio(detalle_data.precio_unitario)

            if detalle_data.porcentaje_descuento is not None:
                detalle.aplicar_descuento(detalle_data.porcentaje_descuento)

            if detalle_data.porcentaje_impuesto is not None:
                detalle.actualizar_impuesto(detalle_data.porcentaje_impuesto)

            # Guardar cambios
            detalle_actualizado = await self.detalle_repository.update(detalle)

            # Recalcular totales de la venta
            await self._recalcular_totales_venta(detalle.venta_id)

            return self._detalle_to_response(detalle_actualizado)

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al actualizar detalle: {str(e)}"
            )

    async def eliminar_detalle(self, detalle_id: int) -> VentaOperationResult:
        """Elimina un detalle de venta"""
        try:
            # Obtener detalle
            detalle = await self.detalle_repository.get_by_id(detalle_id)
            if not detalle:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Detalle con ID {detalle_id} no encontrado"
                )

            venta_id = detalle.venta_id

            # Verificar que la venta se puede modificar
            venta = await self.venta_repository.get_by_id(venta_id)
            if not venta or not venta.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pueden eliminar detalles de esta venta"
                )

            # Eliminar detalle
            success = await self.detalle_repository.delete(detalle_id)

            if success:
                # Recalcular totales de la venta
                await self._recalcular_totales_venta(venta_id)

            return VentaOperationResult(
                success=success,
                message="Detalle eliminado exitosamente" if success else "No se pudo eliminar el detalle",
                venta_id=venta_id
            )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al eliminar detalle: {str(e)}"
            )

    # ========================
    # Operaciones de cambio de estado
    # ========================

    async def validar_venta(
        self,
        venta_id: int,
        validacion_data: VentaValidacion,
        validado_por: Optional[int] = None
    ) -> VentaOperationResult:
        """Valida una venta y procesa inventario"""
        try:
            # Obtener venta con detalles
            venta = await self.venta_repository.get_with_detalles(venta_id)
            if not venta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Venta con ID {venta_id} no encontrada"
                )

            # Validar que se puede validar
            if not venta.puede_validar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede validar una venta en estado {venta.estado.value}"
                )

            # Validar stock disponible
            if validacion_data.validar_stock:
                stock_disponible = await self.venta_repository.validate_stock_disponible(venta.detalles, venta.sucursal_id)
                productos_sin_stock = [
                    producto_id for producto_id, tiene_stock in stock_disponible.items()
                    if not tiene_stock
                ]

                if productos_sin_stock:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"No hay stock suficiente para los productos: {productos_sin_stock}"
                    )

            # Cambiar estado a validado
            venta.validar(validado_por)
            await self.venta_repository.update(venta)

            # Procesar inventario si se solicita
            if validacion_data.procesar_inventario:
                await self.venta_repository.marcar_inventario_procesado(venta_id)

            return VentaOperationResult(
                success=True,
                message="Venta validada exitosamente",
                venta_id=venta_id
            )

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al validar venta: {str(e)}"
            )

    async def autorizar_venta(
        self,
        venta_id: int,
        autorizacion_data: VentaAutorizacion,
        autorizado_por: Optional[int] = None
    ) -> VentaOperationResult:
        """Autoriza una venta y procesa caja"""
        try:
            # Obtener venta
            venta = await self.venta_repository.get_by_id(venta_id)
            if not venta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Venta con ID {venta_id} no encontrada"
                )

            # Validar que se puede autorizar
            if not venta.puede_autorizar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede autorizar una venta en estado {venta.estado.value}"
                )

            # Cambiar estado a autorizado
            venta.autorizar(autorizado_por)
            await self.venta_repository.update(venta)

            # Procesar caja si se solicita
            if autorizacion_data.procesar_caja:
                await self.venta_repository.marcar_caja_procesada(venta_id)

            return VentaOperationResult(
                success=True,
                message="Venta autorizada exitosamente",
                venta_id=venta_id
            )

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al autorizar venta: {str(e)}"
            )

    async def anular_venta(
        self,
        venta_id: int,
        cambio_data: VentaCambioEstado,
        anulado_por: Optional[int] = None
    ) -> VentaOperationResult:
        """Anula una venta y revierte procesamientos"""
        try:
            # Obtener venta
            venta = await self.venta_repository.get_by_id(venta_id)
            if not venta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Venta con ID {venta_id} no encontrada"
                )

            # Validar que se puede anular
            if not venta.puede_anular:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede anular una venta en estado {venta.estado.value}"
                )

            # Anular venta
            venta.anular(anulado_por, cambio_data.observaciones)
            await self.venta_repository.update(venta)

            # Reversar procesamientos si es necesario
            if venta.procesado_inventario:
                await self.venta_repository.reversar_inventario(venta_id)

            if venta.procesado_caja:
                await self.venta_repository.reversar_caja(venta_id)

            return VentaOperationResult(
                success=True,
                message="Venta anulada exitosamente",
                venta_id=venta_id
            )

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al anular venta: {str(e)}"
            )

    async def cambiar_estado_venta(
        self,
        venta_id: int,
        cambio_data: VentaCambioEstadoGeneral,
        cambiado_por: Optional[int] = None
    ) -> VentaOperationResult:
        """Cambia el estado de una venta a EN_CAMINO, ENTREGADO, o CERRADO"""
        try:
            # Obtener venta
            venta = await self.venta_repository.get_by_id(venta_id)
            if not venta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Venta con ID {venta_id} no encontrada"
                )

            # Validar estado actual y transición
            nuevo_estado = cambio_data.estado
            estado_actual = venta.estado

            # Validaciones de transición de estado
            if nuevo_estado not in [EstadoVentaEnum.EN_CAMINO, EstadoVentaEnum.ENTREGADO, EstadoVentaEnum.CERRADO]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Estado {nuevo_estado.value} no es válido para este endpoint. Use endpoints específicos para validar, autorizar o anular."
                )

            # Verificar secuencia válida
            if estado_actual == EstadoVentaEnum.AUTORIZADO and nuevo_estado == EstadoVentaEnum.EN_CAMINO:
                pass  # Válido: AUTORIZADO → EN_CAMINO
            elif estado_actual == EstadoVentaEnum.EN_CAMINO and nuevo_estado == EstadoVentaEnum.ENTREGADO:
                pass  # Válido: EN_CAMINO → ENTREGADO
            elif estado_actual == EstadoVentaEnum.ENTREGADO and nuevo_estado == EstadoVentaEnum.CERRADO:
                pass  # Válido: ENTREGADO → CERRADO
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Transición de estado inválida: {estado_actual.value} → {nuevo_estado.value}. "
                           f"Secuencia válida: AUTORIZADO → EN_CAMINO → ENTREGADO → CERRADO"
                )

            # Cambiar estado
            venta.estado = nuevo_estado
            venta.updated_at = datetime.now()

            # Guardar cambios
            await self.venta_repository.update(venta)

            return VentaOperationResult(
                success=True,
                message=f"Estado de venta cambiado a {nuevo_estado.value} exitosamente",
                venta_id=venta_id
            )

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al cambiar estado de venta: {str(e)}"
            )

    # ========================
    # Consultas y listados
    # ========================

    async def get_ventas_paginated(
        self,
        params: VentaListParams
    ) -> VentaPaginatedResponse:
        """Obtiene ventas paginadas con filtros"""
        try:
            result = await self.venta_repository.get_paginated(
                page=params.page,
                limit=params.limit,
                search=params.search,
                estado=params.estado,
                tipo_venta=params.tipo_venta,
                origen_venta=params.origen_venta,
                cliente_id=params.cliente_id,
                vendedor_id=params.vendedor_id,
                sucursal_id=params.sucursal_id,
                caja_id=params.caja_id,
                fecha_desde=params.fecha_desde,
                fecha_hasta=params.fecha_hasta,
                total_min=params.total_min,
                total_max=params.total_max,
                procesado_inventario=params.procesado_inventario,
                procesado_caja=params.procesado_caja,
                sort_by=params.sort_by,
                order=params.order,
                include_deleted=params.include_deleted
            )

            items = [self._venta_to_list_item(venta) for venta in result["items"]]

            return VentaPaginatedResponse(
                items=items,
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
                detail=f"Error al obtener ventas: {str(e)}"
            )

    async def get_ventas_por_estado(
        self,
        estado: EstadoVentaEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> VentaPaginatedResponse:
        """Obtiene ventas filtradas por estado"""
        try:
            result = await self.venta_repository.get_by_estado(
                estado=estado,
                page=page,
                limit=limit,
                sucursal_id=sucursal_id
            )

            items = [self._venta_to_list_item(venta) for venta in result["items"]]

            return VentaPaginatedResponse(
                items=items,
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
                detail=f"Error al obtener ventas por estado: {str(e)}"
            )

    # ========================
    # Reportes y estadísticas
    # ========================

    async def get_estadisticas_ventas(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> VentaEstadisticas:
        """Obtiene estadísticas de ventas para un período"""
        try:
            stats = await self.venta_repository.get_estadisticas_ventas(
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta,
                sucursal_id=sucursal_id
            )

            return VentaEstadisticas(
                total_ventas=stats["total_ventas"],
                monto_total=stats["monto_total"],
                promedio_venta=stats["promedio_venta"],
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta
            )

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al obtener estadísticas: {str(e)}"
            )

    # ========================
    # Métodos auxiliares privados
    # ========================

    async def _validate_venta_relationships(self, venta_data: VentaCreate) -> None:
        """Valida que todas las relaciones de la venta existan y estén activas"""
        validation_errors = []

        # Validar cliente
        if not await self.venta_repository.validate_cliente_exists_and_active(venta_data.cliente_id):
            validation_errors.append(
                VentaValidationError(
                    field="cliente_id",
                    message="Cliente no existe o no está activo",
                    code="CLIENTE_INVALID"
                )
            )

        # Validar vendedor
        if not await self.venta_repository.validate_vendedor_exists_and_active(venta_data.vendedor_id):
            validation_errors.append(
                VentaValidationError(
                    field="vendedor_id",
                    message="Vendedor no existe o no está activo",
                    code="VENDEDOR_INVALID"
                )
            )

        # Validar sucursal
        if not await self.venta_repository.validate_sucursal_exists_and_active(venta_data.sucursal_id):
            validation_errors.append(
                VentaValidationError(
                    field="sucursal_id",
                    message="Sucursal no existe o no está activa",
                    code="SUCURSAL_INVALID"
                )
            )

        # Validar caja
        if not await self.venta_repository.validate_caja_exists_and_can_operate(venta_data.caja_id):
            validation_errors.append(
                VentaValidationError(
                    field="caja_id",
                    message="Caja no existe o no puede operar",
                    code="CAJA_INVALID"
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

    async def _recalcular_totales_venta(self, venta_id: int) -> None:
        """Recalcula los totales de una venta basado en sus detalles"""
        try:
            # Obtener totales calculados de los detalles
            totales = await self.detalle_repository.recalcular_totales_venta(venta_id)

            # Actualizar la venta
            venta = await self.venta_repository.get_by_id(venta_id)
            if venta:
                venta.subtotal = totales["subtotal"]
                venta.total_descuento = totales["total_descuento"]
                venta.total_impuesto = totales["total_impuesto"]
                venta.total = totales["total"]

                await self.venta_repository.update(venta)

        except Exception as e:
            # Log el error pero no fallar la operación principal
            print(f"Error al recalcular totales de venta {venta_id}: {str(e)}")


class DetalleVentaUseCase:
    """
    Casos de uso específicos para detalles de venta.

    Complementa VentaUseCase con operaciones específicas
    de gestión de detalles de manera independiente.
    """

    def __init__(self, detalle_repository: DetalleVentaRepository):
        self.detalle_repository = detalle_repository

    def _detalle_to_response(self, detalle: DetalleVenta) -> DetalleVentaResponse:
        """Convierte entidad DetalleVenta a schema de respuesta"""
        return DetalleVentaResponse(
            id=detalle.id,
            venta_id=detalle.venta_id,
            producto_id=detalle.producto_id,
            descripcion_producto=detalle.descripcion_producto,
            cantidad=detalle.cantidad,
            precio_unitario=detalle.precio_unitario,
            porcentaje_descuento=detalle.porcentaje_descuento,
            valor_descuento=detalle.valor_descuento,
            porcentaje_impuesto=detalle.porcentaje_impuesto,
            valor_impuesto=detalle.valor_impuesto,
            subtotal_antes_impuesto=detalle.subtotal_antes_impuesto,
            subtotal_item=detalle.subtotal_item
        )

    async def get_detalles_by_venta(self, venta_id: int) -> List[DetalleVentaResponse]:
        """Obtiene todos los detalles de una venta"""
        try:
            detalles = await self.detalle_repository.get_by_venta_id(venta_id)
            return [self._detalle_to_response(detalle) for detalle in detalles]

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al obtener detalles de venta: {str(e)}"
            )

    async def get_detalle_by_id(self, detalle_id: int) -> DetalleVentaResponse:
        """Obtiene un detalle específico por ID"""
        detalle = await self.detalle_repository.get_by_id(detalle_id)

        if not detalle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Detalle con ID {detalle_id} no encontrado"
            )

        return self._detalle_to_response(detalle)