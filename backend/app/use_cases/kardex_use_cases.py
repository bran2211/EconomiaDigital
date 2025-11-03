from typing import List, Optional, Dict, Any
from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException

from app.domain.entities.movimiento_inventario import MovimientoInventario, TipoMovimientoInventario
from app.domain.repositories.movimiento_inventario_repository import MovimientoInventarioRepository
from app.domain.repositories.producto_repository import ProductoRepository
from app.domain.repositories.branch_repository import BranchRepository
from app.infrastructure.repositories.stock_kardex_repository_impl import StockKardexRepositoryImpl


class KardexUseCases:
    """
    Casos de uso para la gestión del Kardex (movimientos de inventario).

    Esta clase contiene toda la lógica de negocio relacionada con el kardex,
    siguiendo los principios de Clean Architecture.
    """

    def __init__(
        self,
        movimiento_repository: MovimientoInventarioRepository,
        producto_repository: ProductoRepository,
        branch_repository: BranchRepository,
        session  # Para inyectar la sesión de SQLAlchemy
    ):
        self.movimiento_repository = movimiento_repository
        self.producto_repository = producto_repository
        self.branch_repository = branch_repository
        self.stock_kardex_repository = StockKardexRepositoryImpl(session)

    async def get_kardex_producto(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[str]] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """
        Obtiene el kardex completo de un producto.

        Args:
            producto_id: ID del producto
            bodega_id: Filtrar por bodega específica
            fecha_desde: Fecha de inicio del filtro
            fecha_hasta: Fecha de fin del filtro
            tipos: Lista de tipos de movimiento a incluir
            page: Número de página
            page_size: Tamaño de página

        Returns:
            Dict con la información del kardex formateada para el frontend

        Raises:
            HTTPException: Si el producto no existe
        """

        # Validar que el producto existe
        producto = await self.producto_repository.get_by_id(producto_id)
        if not producto:
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )

        # Validar bodega si se especifica
        if bodega_id:
            bodega = await self.branch_repository.get_by_id(bodega_id)
            if not bodega:
                raise HTTPException(
                    status_code=404,
                    detail=f"Bodega con ID {bodega_id} no encontrada"
                )

        # Convertir tipos de string a enum
        tipos_enum = None
        if tipos:
            try:
                tipos_enum = [TipoMovimientoInventario(tipo.upper()) for tipo in tipos]
            except ValueError as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Tipo de movimiento inválido: {str(e)}"
                )

        # Obtener kardex del repositorio correcto (movimientos_stock)
        kardex_data = await self.stock_kardex_repository.get_kardex_producto(
            producto_id=producto_id,
            bodega_id=bodega_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            tipos=tipos_enum,
            page=page,
            page_size=page_size
        )

        # Obtener stock actual del producto
        stock_actual = await self._get_stock_actual_producto(producto_id, bodega_id)

        # Formatear respuesta
        return {
            "producto": {
                "id": producto.id,
                "codigo": producto.codigo,
                "nombre": producto.nombre,
                "marca": producto.marca,
                "modelo": producto.modelo,
                "stock_actual": stock_actual
            },
            "filtros": {
                "bodega_id": bodega_id,
                "fecha_desde": fecha_desde.isoformat() if fecha_desde else None,
                "fecha_hasta": fecha_hasta.isoformat() if fecha_hasta else None,
                "tipos": tipos
            },
            "items": kardex_data["items"],
            "totales": kardex_data["totales"],
            "pagination": kardex_data["pagination"]
        }

    async def registrar_entrada(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        usuario_id: int,
        bodega_destino_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """
        Registra una entrada de inventario.

        Args:
            producto_id: ID del producto
            cantidad: Cantidad a ingresar
            costo_unitario: Costo unitario del producto
            doc_tipo: Tipo de documento (ej: COMPRA, DEVOLUCION)
            doc_ref: Referencia del documento
            usuario_id: ID del usuario que registra el movimiento
            bodega_destino_id: ID de la bodega destino
            observaciones: Observaciones adicionales

        Returns:
            MovimientoInventario creado

        Raises:
            HTTPException: Si hay errores de validación
        """

        # Validaciones
        await self._validar_producto_existe(producto_id)

        if bodega_destino_id:
            await self._validar_bodega_existe(bodega_destino_id)

        if cantidad <= 0:
            raise HTTPException(
                status_code=400,
                detail="La cantidad debe ser mayor a 0"
            )

        if costo_unitario <= 0:
            raise HTTPException(
                status_code=400,
                detail="El costo unitario debe ser mayor a 0"
            )

        # Registrar entrada
        try:
            movimiento = await self.movimiento_repository.registrar_entrada(
                producto_id=producto_id,
                cantidad=cantidad,
                costo_unitario=costo_unitario,
                doc_tipo=doc_tipo,
                doc_ref=doc_ref,
                usuario_id=usuario_id,
                bodega_destino_id=bodega_destino_id,
                observaciones=observaciones
            )

            return movimiento

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error al registrar entrada: {str(e)}"
            )

    async def registrar_salida(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_tipo: str,
        doc_ref: str,
        usuario_id: int,
        bodega_origen_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """
        Registra una salida de inventario.

        Args:
            producto_id: ID del producto
            cantidad: Cantidad a sacar
            costo_unitario: Costo unitario del producto
            doc_tipo: Tipo de documento (ej: VENTA, DEVOLUCION)
            doc_ref: Referencia del documento
            usuario_id: ID del usuario que registra el movimiento
            bodega_origen_id: ID de la bodega origen
            observaciones: Observaciones adicionales

        Returns:
            MovimientoInventario creado

        Raises:
            HTTPException: Si hay errores de validación o stock insuficiente
        """

        # Validaciones
        await self._validar_producto_existe(producto_id)

        if bodega_origen_id:
            await self._validar_bodega_existe(bodega_origen_id)

        if cantidad <= 0:
            raise HTTPException(
                status_code=400,
                detail="La cantidad debe ser mayor a 0"
            )

        if costo_unitario <= 0:
            raise HTTPException(
                status_code=400,
                detail="El costo unitario debe ser mayor a 0"
            )

        # Verificar stock disponible
        stock_disponible = await self.movimiento_repository.verificar_stock_disponible(
            producto_id=producto_id,
            cantidad_requerida=cantidad,
            bodega_id=bodega_origen_id
        )

        if not stock_disponible:
            stock_actual = await self.movimiento_repository.calcular_saldo_actual(
                producto_id, bodega_origen_id
            )
            raise HTTPException(
                status_code=400,
                detail=f"Stock insuficiente. Stock actual: {stock_actual}, cantidad requerida: {cantidad}"
            )

        # Registrar salida
        try:
            movimiento = await self.movimiento_repository.registrar_salida(
                producto_id=producto_id,
                cantidad=cantidad,
                costo_unitario=costo_unitario,
                doc_tipo=doc_tipo,
                doc_ref=doc_ref,
                usuario_id=usuario_id,
                bodega_origen_id=bodega_origen_id,
                observaciones=observaciones
            )

            return movimiento

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error al registrar salida: {str(e)}"
            )

    async def registrar_ajuste(
        self,
        producto_id: int,
        cantidad_ajuste: int,
        costo_unitario: Decimal,
        doc_ref: str,
        usuario_id: int,
        bodega_id: Optional[int] = None,
        observaciones: Optional[str] = None
    ) -> MovimientoInventario:
        """
        Registra un ajuste de inventario (positivo o negativo).

        Args:
            producto_id: ID del producto
            cantidad_ajuste: Cantidad del ajuste (positivo para aumentar, negativo para disminuir)
            costo_unitario: Costo unitario del producto
            doc_ref: Referencia del documento
            usuario_id: ID del usuario que registra el movimiento
            bodega_id: ID de la bodega
            observaciones: Observaciones adicionales

        Returns:
            MovimientoInventario creado

        Raises:
            HTTPException: Si hay errores de validación
        """

        # Validaciones
        await self._validar_producto_existe(producto_id)

        if bodega_id:
            await self._validar_bodega_existe(bodega_id)

        if cantidad_ajuste == 0:
            raise HTTPException(
                status_code=400,
                detail="La cantidad de ajuste no puede ser 0"
            )

        if costo_unitario <= 0:
            raise HTTPException(
                status_code=400,
                detail="El costo unitario debe ser mayor a 0"
            )

        # Si es ajuste negativo, verificar que no se quede en negativo
        if cantidad_ajuste < 0:
            stock_actual = await self.movimiento_repository.calcular_saldo_actual(
                producto_id, bodega_id
            )
            if stock_actual + cantidad_ajuste < 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"El ajuste resultaría en stock negativo. Stock actual: {stock_actual}"
                )

        # Registrar ajuste
        try:
            movimiento = await self.movimiento_repository.registrar_ajuste(
                producto_id=producto_id,
                cantidad_ajuste=cantidad_ajuste,
                costo_unitario=costo_unitario,
                doc_ref=doc_ref,
                usuario_id=usuario_id,
                bodega_id=bodega_id,
                observaciones=observaciones
            )

            return movimiento

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error al registrar ajuste: {str(e)}"
            )

    async def registrar_transferencia(
        self,
        producto_id: int,
        cantidad: int,
        costo_unitario: Decimal,
        doc_ref: str,
        usuario_id: int,
        bodega_origen_id: int,
        bodega_destino_id: int,
        observaciones: Optional[str] = None
    ) -> List[MovimientoInventario]:
        """
        Registra una transferencia entre bodegas.

        Args:
            producto_id: ID del producto
            cantidad: Cantidad a transferir
            costo_unitario: Costo unitario del producto
            doc_ref: Referencia del documento
            usuario_id: ID del usuario que registra el movimiento
            bodega_origen_id: ID de la bodega origen
            bodega_destino_id: ID de la bodega destino
            observaciones: Observaciones adicionales

        Returns:
            Lista con los dos MovimientoInventario creados (salida y entrada)

        Raises:
            HTTPException: Si hay errores de validación
        """

        # Validaciones
        await self._validar_producto_existe(producto_id)
        await self._validar_bodega_existe(bodega_origen_id)
        await self._validar_bodega_existe(bodega_destino_id)

        if bodega_origen_id == bodega_destino_id:
            raise HTTPException(
                status_code=400,
                detail="Las bodegas de origen y destino no pueden ser iguales"
            )

        if cantidad <= 0:
            raise HTTPException(
                status_code=400,
                detail="La cantidad debe ser mayor a 0"
            )

        if costo_unitario <= 0:
            raise HTTPException(
                status_code=400,
                detail="El costo unitario debe ser mayor a 0"
            )

        # Registrar transferencia
        try:
            movimientos = await self.movimiento_repository.registrar_transferencia(
                producto_id=producto_id,
                cantidad=cantidad,
                costo_unitario=costo_unitario,
                doc_ref=doc_ref,
                usuario_id=usuario_id,
                bodega_origen_id=bodega_origen_id,
                bodega_destino_id=bodega_destino_id,
                observaciones=observaciones
            )

            return movimientos

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error al registrar transferencia: {str(e)}"
            )

    async def get_movimientos_por_documento(
        self,
        doc_tipo: str,
        doc_ref: str
    ) -> List[MovimientoInventario]:
        """
        Obtiene todos los movimientos asociados a un documento específico.

        Args:
            doc_tipo: Tipo de documento
            doc_ref: Referencia del documento

        Returns:
            Lista de MovimientoInventario
        """

        return await self.movimiento_repository.get_movimientos_por_documento(
            doc_tipo=doc_tipo,
            doc_ref=doc_ref
        )

    async def get_ultimos_movimientos(
        self,
        limite: int = 10,
        producto_id: Optional[int] = None,
        bodega_id: Optional[int] = None
    ) -> List[MovimientoInventario]:
        """
        Obtiene los últimos movimientos registrados.

        Args:
            limite: Número máximo de movimientos a retornar
            producto_id: Filtrar por producto específico
            bodega_id: Filtrar por bodega específica

        Returns:
            Lista de MovimientoInventario
        """

        return await self.movimiento_repository.get_ultimos_movimientos(
            limite=limite,
            producto_id=producto_id,
            bodega_id=bodega_id
        )

    # ========================
    # Métodos privados
    # ========================

    async def _validar_producto_existe(self, producto_id: int) -> None:
        """Valida que el producto existe"""
        if not await self.movimiento_repository.exists_producto(producto_id):
            raise HTTPException(
                status_code=404,
                detail=f"Producto con ID {producto_id} no encontrado"
            )

    async def _validar_bodega_existe(self, bodega_id: int) -> None:
        """Valida que la bodega existe"""
        if not await self.movimiento_repository.exists_bodega(bodega_id):
            raise HTTPException(
                status_code=404,
                detail=f"Bodega con ID {bodega_id} no encontrada"
            )

    async def _get_stock_actual_producto(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None
    ) -> int:
        """Obtiene el stock actual de un producto"""
        return await self.movimiento_repository.calcular_saldo_actual(
            producto_id=producto_id,
            bodega_id=bodega_id
        )