from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any, List

from fastapi import HTTPException, status

from app.domain.entities.compra import Compra, DetalleCompra, EstadoCompraEnum, TipoCompraEnum
from app.domain.repositories.compra_repository import CompraRepository, DetalleCompraRepository
from app.schemas.compra import (
    CompraCreate,
    CompraUpdate,
    CompraResponse,
    CompraPaginatedResponse,
    CompraListItem,
    CompraListParams,
    CompraOperationResult,
    CompraValidationError,
    CompraEstadisticas,
    DetalleCompraCreate,
    DetalleCompraUpdate,
    DetalleCompraResponse,
    CompraWithDetalles,
    CompraCambioEstado,
    CompraCambioEstadoGeneral,
    CompraValidacion,
    CompraAutorizacion
)


class CompraUseCase:
    """
    Casos de uso para la gestión de compras.

    Implementa toda la lógica de negocio para crear, modificar, validar
    y autorizar compras, incluyendo el procesamiento de inventario y caja.
    """

    def __init__(
        self,
        compra_repository: CompraRepository,
        detalle_repository: DetalleCompraRepository
    ):
        self.compra_repository = compra_repository
        self.detalle_repository = detalle_repository

    # ========================
    # Conversores Entity <-> Schema
    # ========================

    def _compra_to_response(self, compra: Compra) -> CompraResponse:
        """Convierte entidad Compra a schema de respuesta"""
        return CompraResponse(
            id=compra.id,
            numero_compra=compra.numero_compra,
            proveedor_id=compra.proveedor_id,
            proveedor_nombre=getattr(compra, 'proveedor_nombre', None),
            comprador_id=compra.comprador_id,
            comprador_nombre=getattr(compra, 'comprador_nombre', None),
            sucursal_id=compra.sucursal_id,
            sucursal_nombre=getattr(compra, 'sucursal_nombre', None),
            caja_id=compra.caja_id,
            caja_nombre=getattr(compra, 'caja_nombre', None),
            fecha_compra=compra.fecha_compra,
            estado=compra.estado,
            tipo_compra=compra.tipo_compra,
            porcentaje_impuesto=compra.porcentaje_impuesto,
            subtotal=compra.subtotal,
            total_descuento=compra.total_descuento,
            total_impuesto=compra.total_impuesto,
            total=compra.total,
            observaciones=compra.observaciones,
            numero_factura_proveedor=getattr(compra, 'numero_factura_proveedor', None),
            fecha_vencimiento=getattr(compra, 'fecha_vencimiento', None),
            procesado_inventario=compra.procesado_inventario,
            procesado_caja=compra.procesado_caja,
            created_at=compra.created_at,
            updated_at=compra.updated_at,
            created_by=compra.created_by,
            updated_by=compra.updated_by,
            puede_modificar=compra.puede_modificar,
            puede_validar=compra.puede_validar,
            puede_autorizar=compra.puede_autorizar,
            puede_anular=compra.puede_anular
        )

    def _compra_to_list_item(self, compra: Compra) -> CompraListItem:
        """Convierte entidad Compra a item de lista"""
        return CompraListItem(
            id=compra.id,
            numero_compra=compra.numero_compra,
            proveedor_id=compra.proveedor_id,
            proveedor_nombre=getattr(compra, 'proveedor_nombre', None),
            comprador_id=compra.comprador_id,
            sucursal_id=compra.sucursal_id,
            fecha_compra=compra.fecha_compra,
            estado=compra.estado,
            tipo_compra=compra.tipo_compra,
            total=compra.total,
            procesado_inventario=compra.procesado_inventario,
            procesado_caja=compra.procesado_caja,
            created_at=compra.created_at
        )

    def _detalle_to_response(self, detalle: DetalleCompra) -> DetalleCompraResponse:
        """Convierte entidad DetalleCompra a schema de respuesta"""
        return DetalleCompraResponse(
            id=detalle.id,
            compra_id=detalle.compra_id,
            producto_id=detalle.producto_id,
            descripcion_producto=detalle.descripcion_producto,
            cantidad=detalle.cantidad,
            costo_unitario=detalle.costo_unitario,
            porcentaje_descuento=detalle.porcentaje_descuento,
            valor_descuento=detalle.valor_descuento,
            porcentaje_impuesto=detalle.porcentaje_impuesto,
            valor_impuesto=detalle.valor_impuesto,
            subtotal_antes_impuesto=detalle.subtotal_antes_impuesto,
            subtotal_item=detalle.subtotal_item
        )

    def _compra_with_detalles_to_response(self, compra: Compra) -> CompraWithDetalles:
        """Convierte compra con detalles a schema de respuesta completo"""
        detalles_response = [
            self._detalle_to_response(detalle) for detalle in compra.detalles
        ]

        return CompraWithDetalles(
            compra=self._compra_to_response(compra),
            detalles=detalles_response
        )

    # ========================
    # Operaciones CRUD básicas
    # ========================

    async def create_compra(
        self,
        compra_data: CompraCreate,
        created_by: Optional[int] = None
    ) -> CompraResponse:
        """Crea una nueva compra con validaciones de negocio"""
        try:
            # Validar relaciones
            await self._validate_compra_relationships(compra_data)

            # Generar número de compra
            numero_compra = await self.compra_repository.generate_numero_compra()

            # Crear entidad de compra
            compra = Compra.create_new(
                numero_compra=numero_compra,
                proveedor_id=compra_data.proveedor_id,
                comprador_id=compra_data.comprador_id,
                sucursal_id=compra_data.sucursal_id,
                caja_id=compra_data.caja_id,
                tipo_compra=compra_data.tipo_compra,
                porcentaje_impuesto=compra_data.porcentaje_impuesto or Decimal('12.00'),
                observaciones=compra_data.observaciones,
                created_by=created_by
            )

            # Guardar en repositorio
            compra_creada = await self.compra_repository.create(compra)

            return self._compra_to_response(compra_creada)

        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al crear compra: {str(e)}"
            )

    async def get_compra_by_id(self, compra_id: int) -> CompraResponse:
        """Obtiene una compra por ID"""
        compra = await self.compra_repository.get_by_id(compra_id)

        if not compra:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Compra con ID {compra_id} no encontrada"
            )

        return self._compra_to_response(compra)

    async def get_compra_with_detalles(self, compra_id: int) -> CompraWithDetalles:
        """Obtiene una compra con todos sus detalles"""
        compra = await self.compra_repository.get_with_detalles(compra_id)

        if not compra:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Compra con ID {compra_id} no encontrada"
            )

        return self._compra_with_detalles_to_response(compra)

    async def get_compra_by_numero(self, numero_compra: str) -> CompraResponse:
        """Obtiene una compra por número"""
        compra = await self.compra_repository.get_by_numero_compra(numero_compra)

        if not compra:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Compra con número {numero_compra} no encontrada"
            )

        return self._compra_to_response(compra)

    async def update_compra(
        self,
        compra_id: int,
        compra_data: CompraUpdate,
        updated_by: Optional[int] = None
    ) -> CompraResponse:
        """Actualiza una compra existente"""
        try:
            # Obtener compra existente
            compra = await self.compra_repository.get_by_id(compra_id)
            if not compra:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compra con ID {compra_id} no encontrada"
                )

            # Validar que se puede modificar
            if not compra.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede modificar una compra en estado {compra.estado.value}"
                )

            # Actualizar campos permitidos
            if compra_data.proveedor_id is not None:
                compra.proveedor_id = compra_data.proveedor_id

            if compra_data.tipo_compra is not None:
                compra.tipo_compra = compra_data.tipo_compra

            if compra_data.observaciones is not None:
                compra.observaciones = compra_data.observaciones

            if compra_data.porcentaje_impuesto is not None:
                compra.porcentaje_impuesto = compra_data.porcentaje_impuesto

            compra.updated_by = updated_by
            compra.updated_at = datetime.now()

            # Guardar cambios de la compra primero
            await self.compra_repository.update(compra)

            # Manejar actualización de detalles si se proporcionan
            if compra_data.detalles is not None:
                # Eliminar detalles existentes
                await self.detalle_repository.delete_by_compra_id(compra_id)

                # Crear nuevos detalles
                for detalle_data in compra_data.detalles:
                    # Calcular valores del detalle
                    subtotal_antes_descuento = detalle_data.cantidad * detalle_data.costo_unitario
                    descuento_porcentaje = detalle_data.porcentaje_descuento or Decimal('0.00')
                    valor_descuento = (subtotal_antes_descuento * descuento_porcentaje) / Decimal('100')
                    subtotal_antes_impuesto = subtotal_antes_descuento - valor_descuento
                    valor_impuesto = (subtotal_antes_impuesto * compra.porcentaje_impuesto) / Decimal('100')
                    subtotal_item = subtotal_antes_impuesto + valor_impuesto

                    detalle = DetalleCompra(
                        compra_id=compra_id,
                        producto_id=detalle_data.producto_id,
                        descripcion_producto=detalle_data.descripcion_producto,
                        cantidad=detalle_data.cantidad,
                        costo_unitario=detalle_data.costo_unitario,
                        porcentaje_descuento=descuento_porcentaje,
                        valor_descuento=valor_descuento,
                        porcentaje_impuesto=compra.porcentaje_impuesto,
                        valor_impuesto=valor_impuesto,
                        subtotal_antes_impuesto=subtotal_antes_impuesto,
                        subtotal_item=subtotal_item
                    )
                    await self.detalle_repository.create(detalle)

                # Recalcular y actualizar totales de la compra
                totales = await self.compra_repository.recalcular_totales_compra(compra_id)

                # Obtener la compra nuevamente y actualizar sus totales
                compra_actualizada = await self.compra_repository.get_by_id(compra_id)
                compra_actualizada.subtotal = totales["subtotal"]
                compra_actualizada.total_descuento = totales["total_descuento"]
                compra_actualizada.total_impuesto = totales["total_impuesto"]
                compra_actualizada.total = totales["total"]
                await self.compra_repository.update(compra_actualizada)

            # Obtener la compra actualizada con todos los cambios
            compra_final = await self.compra_repository.get_by_id(compra_id)
            return self._compra_to_response(compra_final)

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
                detail=f"Error al actualizar compra: {str(e)}"
            )

    async def delete_compra(self, compra_id: int) -> CompraOperationResult:
        """Elimina una compra (soft delete)"""
        try:
            # Verificar que la compra existe
            compra = await self.compra_repository.get_by_id(compra_id)
            if not compra:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compra con ID {compra_id} no encontrada"
                )

            # Validar que se puede eliminar
            if not compra.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede eliminar una compra en estado {compra.estado.value}"
                )

            # Eliminar compra
            success = await self.compra_repository.delete(compra_id)

            return CompraOperationResult(
                success=success,
                message="Compra eliminada exitosamente" if success else "No se pudo eliminar la compra",
                compra_id=compra_id
            )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al eliminar compra: {str(e)}"
            )

    # ========================
    # Gestión de detalles
    # ========================

    async def agregar_detalle(
        self,
        compra_id: int,
        detalle_data: DetalleCompraCreate
    ) -> DetalleCompraResponse:
        """Agrega un detalle a una compra"""
        try:
            # Verificar que la compra existe y se puede modificar
            compra = await self.compra_repository.get_by_id(compra_id)
            if not compra:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compra con ID {compra_id} no encontrada"
                )

            if not compra.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se pueden agregar detalles a una compra en estado {compra.estado.value}"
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

            # Obtener costo actual del producto si no se especifica
            costo_unitario = detalle_data.costo_unitario
            if not costo_unitario:
                try:
                    costo_actual = await self.detalle_repository.get_costo_actual_producto(detalle_data.producto_id)
                    if not costo_actual:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"No se pudo obtener el costo del producto {detalle_data.producto_id}"
                        )
                    costo_unitario = costo_actual
                except HTTPException:
                    raise
                except Exception as e:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Error al obtener costo del producto {detalle_data.producto_id}: {str(e)}"
                    )

            # Crear detalle
            try:
                detalle = DetalleCompra(
                    id=None,
                    compra_id=compra_id,
                    producto_id=detalle_data.producto_id,
                    descripcion_producto=detalle_data.descripcion_producto,
                    cantidad=detalle_data.cantidad,
                    costo_unitario=costo_unitario,
                    porcentaje_descuento=detalle_data.porcentaje_descuento or Decimal('0.00'),
                    porcentaje_impuesto=detalle_data.porcentaje_impuesto or compra.porcentaje_impuesto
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

            # Recalcular totales de la compra
            await self._recalcular_totales_compra(compra_id)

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
        detalle_data: DetalleCompraUpdate
    ) -> DetalleCompraResponse:
        """Actualiza un detalle de compra"""
        try:
            # Obtener detalle existente
            detalle = await self.detalle_repository.get_by_id(detalle_id)
            if not detalle:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Detalle con ID {detalle_id} no encontrado"
                )

            # Verificar que la compra se puede modificar
            compra = await self.compra_repository.get_by_id(detalle.compra_id)
            if not compra or not compra.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pueden modificar detalles de esta compra"
                )

            # Actualizar campos
            if detalle_data.cantidad is not None:
                detalle.actualizar_cantidad(detalle_data.cantidad)

            if detalle_data.costo_unitario is not None:
                detalle.actualizar_costo(detalle_data.costo_unitario)

            if detalle_data.porcentaje_descuento is not None:
                detalle.aplicar_descuento(detalle_data.porcentaje_descuento)

            if detalle_data.porcentaje_impuesto is not None:
                detalle.actualizar_impuesto(detalle_data.porcentaje_impuesto)

            # Guardar cambios
            detalle_actualizado = await self.detalle_repository.update(detalle)

            # Recalcular totales de la compra
            await self._recalcular_totales_compra(detalle.compra_id)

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

    async def eliminar_detalle(self, detalle_id: int) -> CompraOperationResult:
        """Elimina un detalle de compra"""
        try:
            # Obtener detalle
            detalle = await self.detalle_repository.get_by_id(detalle_id)
            if not detalle:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Detalle con ID {detalle_id} no encontrado"
                )

            compra_id = detalle.compra_id

            # Verificar que la compra se puede modificar
            compra = await self.compra_repository.get_by_id(compra_id)
            if not compra or not compra.puede_modificar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se pueden eliminar detalles de esta compra"
                )

            # Eliminar detalle
            success = await self.detalle_repository.delete(detalle_id)

            if success:
                # Recalcular totales de la compra
                await self._recalcular_totales_compra(compra_id)

            return CompraOperationResult(
                success=success,
                message="Detalle eliminado exitosamente" if success else "No se pudo eliminar el detalle",
                compra_id=compra_id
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

    async def validar_compra(
        self,
        compra_id: int,
        validacion_data: CompraValidacion,
        validado_por: Optional[int] = None
    ) -> CompraOperationResult:
        """Valida una compra y procesa inventario"""
        try:
            # Obtener compra con detalles
            compra = await self.compra_repository.get_with_detalles(compra_id)
            if not compra:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compra con ID {compra_id} no encontrada"
                )

            # Validar que se puede validar
            if not compra.puede_validar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede validar una compra en estado {compra.estado.value}"
                )

            # Validar capacidad de almacenamiento
            if validacion_data.validar_capacidad:
                capacidad_disponible = await self.compra_repository.validate_capacidad_disponible(compra.detalles, compra.sucursal_id)
                productos_sin_capacidad = [
                    producto_id for producto_id, tiene_capacidad in capacidad_disponible.items()
                    if not tiene_capacidad
                ]

                if productos_sin_capacidad:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"No hay capacidad suficiente para los productos: {productos_sin_capacidad}"
                    )

            # Cambiar estado a validado
            compra.validar(validado_por)
            await self.compra_repository.update(compra)

            # Procesar inventario si se solicita
            if validacion_data.procesar_inventario:
                await self.compra_repository.marcar_inventario_procesado(compra_id)

            return CompraOperationResult(
                success=True,
                message="Compra validada exitosamente",
                compra_id=compra_id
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
                detail=f"Error al validar compra: {str(e)}"
            )

    async def autorizar_compra(
        self,
        compra_id: int,
        autorizacion_data: CompraAutorizacion,
        autorizado_por: Optional[int] = None
    ) -> CompraOperationResult:
        """Autoriza una compra y procesa caja"""
        try:
            # Obtener compra
            compra = await self.compra_repository.get_by_id(compra_id)
            if not compra:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compra con ID {compra_id} no encontrada"
                )

            # Validar que se puede autorizar
            if not compra.puede_autorizar:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede autorizar una compra en estado {compra.estado.value}"
                )

            # Cambiar estado a autorizado
            compra.autorizar(autorizado_por)
            await self.compra_repository.update(compra)

            # Procesar caja si se solicita
            if autorizacion_data.procesar_caja:
                await self.compra_repository.marcar_caja_procesada(compra_id)

            return CompraOperationResult(
                success=True,
                message="Compra autorizada exitosamente",
                compra_id=compra_id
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
                detail=f"Error al autorizar compra: {str(e)}"
            )

    async def anular_compra(
        self,
        compra_id: int,
        cambio_data: CompraCambioEstado,
        anulado_por: Optional[int] = None
    ) -> CompraOperationResult:
        """Anula una compra y revierte procesamientos"""
        try:
            # Obtener compra
            compra = await self.compra_repository.get_by_id(compra_id)
            if not compra:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compra con ID {compra_id} no encontrada"
                )

            # Validar que se puede anular
            if not compra.puede_anular:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No se puede anular una compra en estado {compra.estado.value}"
                )

            # Anular compra
            compra.anular(anulado_por, cambio_data.observaciones)
            await self.compra_repository.update(compra)

            # Reversar procesamientos si es necesario
            if compra.procesado_inventario:
                await self.compra_repository.reversar_inventario(compra_id)

            if compra.procesado_caja:
                await self.compra_repository.reversar_caja(compra_id)

            return CompraOperationResult(
                success=True,
                message="Compra anulada exitosamente",
                compra_id=compra_id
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
                detail=f"Error al anular compra: {str(e)}"
            )

    async def cambiar_estado_compra(
        self,
        compra_id: int,
        cambio_data: CompraCambioEstadoGeneral,
        cambiado_por: Optional[int] = None
    ) -> CompraOperationResult:
        """Cambia el estado de una compra a RECIBIDO o CERRADO"""
        try:
            # Obtener compra
            compra = await self.compra_repository.get_by_id(compra_id)
            if not compra:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compra con ID {compra_id} no encontrada"
                )

            # Validar estado actual y transición
            nuevo_estado = cambio_data.estado
            estado_actual = compra.estado

            # Validaciones de transición de estado
            if nuevo_estado not in [EstadoCompraEnum.RECIBIDO, EstadoCompraEnum.CERRADO]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Estado {nuevo_estado.value} no es válido para este endpoint. Use endpoints específicos para validar, autorizar o anular."
                )

            # Verificar secuencia válida
            if estado_actual == EstadoCompraEnum.AUTORIZADO and nuevo_estado == EstadoCompraEnum.RECIBIDO:
                pass  # Válido: AUTORIZADO → RECIBIDO
            elif estado_actual == EstadoCompraEnum.RECIBIDO and nuevo_estado == EstadoCompraEnum.CERRADO:
                pass  # Válido: RECIBIDO → CERRADO
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Transición de estado inválida: {estado_actual.value} → {nuevo_estado.value}. "
                           f"Secuencia válida: AUTORIZADO → RECIBIDO → CERRADO"
                )

            # Cambiar estado
            compra.estado = nuevo_estado
            compra.updated_at = datetime.now()

            # Guardar cambios
            await self.compra_repository.update(compra)

            return CompraOperationResult(
                success=True,
                message=f"Estado de compra cambiado a {nuevo_estado.value} exitosamente",
                compra_id=compra_id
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
                detail=f"Error al cambiar estado de compra: {str(e)}"
            )

    # ========================
    # Consultas y listados
    # ========================

    async def get_compras_paginated(
        self,
        params: CompraListParams
    ) -> CompraPaginatedResponse:
        """Obtiene compras paginadas con filtros"""
        try:
            result = await self.compra_repository.get_paginated(
                page=params.page,
                limit=params.limit,
                search=params.search,
                estado=params.estado,
                tipo_compra=params.tipo_compra,
                proveedor_id=params.proveedor_id,
                comprador_id=params.comprador_id,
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

            items = [self._compra_to_list_item(compra) for compra in result["items"]]

            return CompraPaginatedResponse(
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
                detail=f"Error al obtener compras: {str(e)}"
            )

    async def get_compras_por_estado(
        self,
        estado: EstadoCompraEnum,
        page: int = 1,
        limit: int = 20,
        sucursal_id: Optional[int] = None
    ) -> CompraPaginatedResponse:
        """Obtiene compras filtradas por estado"""
        try:
            result = await self.compra_repository.get_by_estado(
                estado=estado,
                page=page,
                limit=limit,
                sucursal_id=sucursal_id
            )

            items = [self._compra_to_list_item(compra) for compra in result["items"]]

            return CompraPaginatedResponse(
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
                detail=f"Error al obtener compras por estado: {str(e)}"
            )

    # ========================
    # Reportes y estadísticas
    # ========================

    async def get_estadisticas_compras(
        self,
        fecha_desde: date,
        fecha_hasta: date,
        sucursal_id: Optional[int] = None
    ) -> CompraEstadisticas:
        """Obtiene estadísticas de compras para un período"""
        try:
            stats = await self.compra_repository.get_estadisticas_compras(
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta,
                sucursal_id=sucursal_id
            )

            return CompraEstadisticas(
                total_compras=stats["total_compras"],
                monto_total=stats["monto_total"],
                promedio_compra=stats["promedio_compra"],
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

    async def _validate_compra_relationships(self, compra_data: CompraCreate) -> None:
        """Valida que todas las relaciones de la compra existan y estén activas"""
        validation_errors = []

        # Validar proveedor
        if not await self.compra_repository.validate_proveedor_exists_and_active(compra_data.proveedor_id):
            validation_errors.append(
                CompraValidationError(
                    field="proveedor_id",
                    message="Proveedor no existe o no está activo",
                    code="PROVEEDOR_INVALID"
                )
            )

        # Validar comprador
        if not await self.compra_repository.validate_comprador_exists_and_active(compra_data.comprador_id):
            validation_errors.append(
                CompraValidationError(
                    field="comprador_id",
                    message="Comprador no existe o no está activo",
                    code="COMPRADOR_INVALID"
                )
            )

        # Validar sucursal
        if not await self.compra_repository.validate_sucursal_exists_and_active(compra_data.sucursal_id):
            validation_errors.append(
                CompraValidationError(
                    field="sucursal_id",
                    message="Sucursal no existe o no está activa",
                    code="SUCURSAL_INVALID"
                )
            )

        # Validar caja
        if not await self.compra_repository.validate_caja_exists_and_can_operate(compra_data.caja_id):
            validation_errors.append(
                CompraValidationError(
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

    async def _recalcular_totales_compra(self, compra_id: int) -> None:
        """Recalcula los totales de una compra basado en sus detalles"""
        try:
            # Obtener totales calculados de los detalles
            totales = await self.detalle_repository.recalcular_totales_compra(compra_id)

            # Actualizar la compra
            compra = await self.compra_repository.get_by_id(compra_id)
            if compra:
                compra.subtotal = totales["subtotal"]
                compra.total_descuento = totales["total_descuento"]
                compra.total_impuesto = totales["total_impuesto"]
                compra.total = totales["total"]

                await self.compra_repository.update(compra)

        except Exception as e:
            # Log el error pero no fallar la operación principal
            print(f"Error al recalcular totales de compra {compra_id}: {str(e)}")


class DetalleCompraUseCase:
    """
    Casos de uso específicos para detalles de compra.

    Complementa CompraUseCase con operaciones específicas
    de gestión de detalles de manera independiente.
    """

    def __init__(self, detalle_repository: DetalleCompraRepository):
        self.detalle_repository = detalle_repository

    def _detalle_to_response(self, detalle: DetalleCompra) -> DetalleCompraResponse:
        """Convierte entidad DetalleCompra a schema de respuesta"""
        return DetalleCompraResponse(
            id=detalle.id,
            compra_id=detalle.compra_id,
            producto_id=detalle.producto_id,
            descripcion_producto=detalle.descripcion_producto,
            cantidad=detalle.cantidad,
            costo_unitario=detalle.costo_unitario,
            porcentaje_descuento=detalle.porcentaje_descuento,
            valor_descuento=detalle.valor_descuento,
            porcentaje_impuesto=detalle.porcentaje_impuesto,
            valor_impuesto=detalle.valor_impuesto,
            subtotal_antes_impuesto=detalle.subtotal_antes_impuesto,
            subtotal_item=detalle.subtotal_item
        )

    async def get_detalles_by_compra(self, compra_id: int) -> List[DetalleCompraResponse]:
        """Obtiene todos los detalles de una compra"""
        try:
            detalles = await self.detalle_repository.get_by_compra_id(compra_id)
            return [self._detalle_to_response(detalle) for detalle in detalles]

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al obtener detalles de compra: {str(e)}"
            )

    async def get_detalle_by_id(self, detalle_id: int) -> DetalleCompraResponse:
        """Obtiene un detalle específico por ID"""
        detalle = await self.detalle_repository.get_by_id(detalle_id)

        if not detalle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Detalle con ID {detalle_id} no encontrado"
            )

        return self._detalle_to_response(detalle)
