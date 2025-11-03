"""
Servicio de validación de stock en tiempo real.

Proporciona validaciones de inventario dinámicas para el frontend,
permitiendo validar disponibilidad antes de procesar pedidos.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import asyncio

from app.domain.repositories.producto_repository import ProductoRepository
from app.domain.repositories.carrito_repository import CarritoRepository


class StockValidationService:
    """
    Servicio para validaciones de stock en tiempo real.

    Proporciona métodos para validar disponibilidad de productos
    tanto individual como en lote, con cache temporal para optimización.
    """

    def __init__(
        self,
        producto_repository: ProductoRepository,
        carrito_repository: CarritoRepository
    ):
        self.producto_repository = producto_repository
        self.carrito_repository = carrito_repository
        # Cache simple en memoria con TTL de 30 segundos
        self._stock_cache = {}
        self._cache_ttl = 30

    async def validar_stock_producto(
        self,
        producto_id: int,
        cantidad_solicitada: int,
        usar_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Valida stock disponible para un producto específico.

        Args:
            producto_id: ID del producto a validar
            cantidad_solicitada: Cantidad que se desea
            usar_cache: Si usar cache para optimizar consultas

        Returns:
            Dict con información de disponibilidad:
            {
                'disponible': bool,
                'stock_actual': int,
                'cantidad_solicitada': int,
                'mensaje': str
            }
        """
        try:
            # Verificar cache si está habilitado
            if usar_cache:
                stock_actual = await self._get_stock_from_cache(producto_id)
            else:
                stock_actual = await self.producto_repository.obtener_stock_actual(producto_id)

            if stock_actual is None:
                return {
                    'disponible': False,
                    'stock_actual': 0,
                    'cantidad_solicitada': cantidad_solicitada,
                    'mensaje': 'Producto no encontrado'
                }

            disponible = stock_actual >= cantidad_solicitada

            mensaje = self._generar_mensaje_stock(disponible, stock_actual, cantidad_solicitada)

            return {
                'disponible': disponible,
                'stock_actual': stock_actual,
                'cantidad_solicitada': cantidad_solicitada,
                'mensaje': mensaje
            }

        except Exception as e:
            return {
                'disponible': False,
                'stock_actual': 0,
                'cantidad_solicitada': cantidad_solicitada,
                'mensaje': f'Error validando stock: {str(e)}'
            }

    async def validar_stock_carrito(
        self,
        cliente_id: int,
        incluir_detalles: bool = True
    ) -> Dict[str, Any]:
        """
        Valida stock para todos los productos en el carrito de un cliente.

        Args:
            cliente_id: ID del cliente
            incluir_detalles: Si incluir detalles por producto

        Returns:
            Dict con resultado de validación del carrito completo
        """
        try:
            # Obtener carrito del cliente
            carrito = await self.carrito_repository.get_by_cliente_id(cliente_id)

            if not carrito or not carrito.items:
                return {
                    'valido': True,
                    'mensaje': 'Carrito vacío',
                    'items_validados': 0,
                    'productos_sin_stock': [],
                    'detalles': []
                }

            # Validar cada item del carrito
            items_validados = 0
            productos_sin_stock = []
            detalles = []
            todo_valido = True

            for item in carrito.items:
                validacion = await self.validar_stock_producto(
                    item.producto_id,
                    item.cantidad,
                    usar_cache=True
                )

                items_validados += 1

                if not validacion['disponible']:
                    todo_valido = False
                    productos_sin_stock.append({
                        'producto_id': item.producto_id,
                        'nombre': item.nombre_producto,
                        'cantidad_solicitada': item.cantidad,
                        'stock_disponible': validacion['stock_actual']
                    })

                if incluir_detalles:
                    detalles.append({
                        'producto_id': item.producto_id,
                        'nombre': item.nombre_producto,
                        'cantidad_solicitada': item.cantidad,
                        'stock_disponible': validacion['stock_actual'],
                        'disponible': validacion['disponible'],
                        'mensaje': validacion['mensaje']
                    })

            mensaje = self._generar_mensaje_carrito(todo_valido, len(productos_sin_stock))

            resultado = {
                'valido': todo_valido,
                'mensaje': mensaje,
                'items_validados': items_validados,
                'productos_sin_stock': productos_sin_stock
            }

            if incluir_detalles:
                resultado['detalles'] = detalles

            return resultado

        except Exception as e:
            return {
                'valido': False,
                'mensaje': f'Error validando carrito: {str(e)}',
                'items_validados': 0,
                'productos_sin_stock': [],
                'detalles': []
            }

    async def validar_stock_multiple(
        self,
        productos_cantidades: List[Dict[str, int]]
    ) -> Dict[str, Any]:
        """
        Valida stock para múltiples productos en una sola llamada.

        Args:
            productos_cantidades: Lista de dicts con producto_id y cantidad

        Returns:
            Dict con resultados de validación para todos los productos
        """
        try:
            resultados = []
            todo_valido = True
            productos_sin_stock = []

            # Validar en paralelo para mejor performance
            validaciones = await asyncio.gather(*[
                self.validar_stock_producto(item['producto_id'], item['cantidad'])
                for item in productos_cantidades
            ])

            for i, validacion in enumerate(validaciones):
                item_original = productos_cantidades[i]
                resultado_item = {
                    'producto_id': item_original['producto_id'],
                    'cantidad_solicitada': item_original['cantidad'],
                    **validacion
                }
                resultados.append(resultado_item)

                if not validacion['disponible']:
                    todo_valido = False
                    productos_sin_stock.append(resultado_item)

            return {
                'valido': todo_valido,
                'productos_validados': len(productos_cantidades),
                'productos_sin_stock': len(productos_sin_stock),
                'resultados': resultados,
                'mensaje': f'Validación completa: {len(productos_cantidades)} productos'
            }

        except Exception as e:
            return {
                'valido': False,
                'productos_validados': 0,
                'productos_sin_stock': 0,
                'resultados': [],
                'mensaje': f'Error en validación múltiple: {str(e)}'
            }

    async def obtener_stock_actualizado(
        self,
        productos_ids: List[int],
        forzar_refresh: bool = False
    ) -> Dict[int, int]:
        """
        Obtiene stock actualizado para una lista de productos.

        Args:
            productos_ids: Lista de IDs de productos
            forzar_refresh: Si forzar actualización ignorando cache

        Returns:
            Dict con producto_id como key y stock actual como value
        """
        try:
            stocks = {}

            for producto_id in productos_ids:
                if forzar_refresh:
                    # Limpiar cache para este producto
                    self._invalidar_cache_producto(producto_id)

                stock = await self._get_stock_from_cache(producto_id)
                stocks[producto_id] = stock if stock is not None else 0

            return stocks

        except Exception as e:
            print(f"Error obteniendo stocks actualizados: {e}")
            return {producto_id: 0 for producto_id in productos_ids}

    async def verificar_disponibilidad_inmediata(
        self,
        producto_id: int,
        cantidad: int
    ) -> bool:
        """
        Verificación simple y rápida de disponibilidad.

        Args:
            producto_id: ID del producto
            cantidad: Cantidad requerida

        Returns:
            True si hay stock suficiente, False si no
        """
        try:
            return await self.producto_repository.verificar_stock_disponible(producto_id, cantidad)
        except Exception:
            return False

    # =============================
    # Métodos privados de cache
    # =============================

    async def _get_stock_from_cache(self, producto_id: int) -> Optional[int]:
        """Obtiene stock del cache o de base de datos si no está en cache."""
        now = datetime.now()
        cache_key = f"stock_{producto_id}"

        # Verificar si está en cache y no ha expirado
        if cache_key in self._stock_cache:
            cache_entry = self._stock_cache[cache_key]
            if (now - cache_entry['timestamp']).seconds < self._cache_ttl:
                return cache_entry['stock']

        # No está en cache o expiró, obtener de BD
        stock = await self.producto_repository.obtener_stock_actual(producto_id)

        # Guardar en cache
        self._stock_cache[cache_key] = {
            'stock': stock,
            'timestamp': now
        }

        return stock

    def _invalidar_cache_producto(self, producto_id: int) -> None:
        """Invalida el cache para un producto específico."""
        cache_key = f"stock_{producto_id}"
        if cache_key in self._stock_cache:
            del self._stock_cache[cache_key]

    def _limpiar_cache_expirado(self) -> None:
        """Limpia entradas de cache expiradas."""
        now = datetime.now()
        keys_to_remove = []

        for key, entry in self._stock_cache.items():
            if (now - entry['timestamp']).seconds >= self._cache_ttl:
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self._stock_cache[key]

    # =============================
    # Métodos de mensajes
    # =============================

    def _generar_mensaje_stock(
        self,
        disponible: bool,
        stock_actual: int,
        cantidad_solicitada: int
    ) -> str:
        """Genera mensaje descriptivo para validación de stock individual."""
        if disponible:
            if stock_actual == cantidad_solicitada:
                return f"Stock exacto disponible ({stock_actual} unidades)"
            else:
                return f"Stock suficiente (disponible: {stock_actual}, solicitado: {cantidad_solicitada})"
        else:
            if stock_actual == 0:
                return "Producto agotado"
            else:
                return f"Stock insuficiente (disponible: {stock_actual}, solicitado: {cantidad_solicitada})"

    def _generar_mensaje_carrito(self, todo_valido: bool, productos_sin_stock: int) -> str:
        """Genera mensaje para validación de carrito completo."""
        if todo_valido:
            return "Todos los productos están disponibles"
        else:
            if productos_sin_stock == 1:
                return "1 producto no tiene stock suficiente"
            else:
                return f"{productos_sin_stock} productos no tienen stock suficiente"