from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, timedelta

from app.domain.entities.carrito import Carrito, CarritoItem
from app.domain.repositories.carrito_repository import CarritoRepository
from app.domain.repositories.cliente_repository import ClienteRepository
from app.domain.repositories.producto_repository import ProductoRepository


class CarritoUseCases:
    """
    Casos de uso para la gestión de carritos temporales.

    Maneja toda la lógica de negocio relacionada con carritos de compras,
    incluyendo creación, modificación y conversión a ventas.
    """

    def __init__(
        self,
        carrito_repository: CarritoRepository,
        cliente_repository: ClienteRepository,
        producto_repository: ProductoRepository
    ):
        self.carrito_repository = carrito_repository
        self.cliente_repository = cliente_repository
        self.producto_repository = producto_repository

    # ========================
    # Gestión básica de carrito
    # ========================

    async def obtener_carrito_cliente(self, cliente_id: int) -> Optional[Carrito]:
        """
        Obtiene el carrito activo de un cliente.
        Si no tiene carrito, retorna None.
        """
        # Verificar que el cliente existe
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} no encontrado")

        return await self.carrito_repository.get_by_cliente_id(cliente_id)

    async def crear_carrito_cliente(self, cliente_id: int) -> Carrito:
        """
        Crea un nuevo carrito para un cliente.
        Si ya tiene un carrito activo, lo retorna.
        """
        # Verificar que el cliente existe
        cliente = await self.cliente_repository.get_by_id(cliente_id)
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} no encontrado")

        # Verificar si ya tiene un carrito activo
        carrito_existente = await self.carrito_repository.get_by_cliente_id(cliente_id)
        if carrito_existente:
            return carrito_existente

        # Crear nuevo carrito
        nuevo_carrito = Carrito.crear_nuevo(cliente_id)
        return await self.carrito_repository.create(nuevo_carrito)

    async def obtener_o_crear_carrito(self, cliente_id: int) -> Carrito:
        """
        Obtiene el carrito del cliente o crea uno nuevo si no existe.
        Método conveniente para la mayoría de operaciones.
        """
        carrito = await self.obtener_carrito_cliente(cliente_id)
        if not carrito:
            carrito = await self.crear_carrito_cliente(cliente_id)
        return carrito

    # ========================
    # Gestión de items
    # ========================

    async def agregar_producto(
        self,
        cliente_id: int,
        producto_id: int,
        cantidad: int = 1
    ) -> Carrito:
        """
        Agrega un producto al carrito del cliente.
        Si el producto ya existe, actualiza la cantidad.
        """
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")

        # Verificar que el producto existe y está activo
        producto = await self.producto_repository.get_by_id(producto_id)
        if not producto:
            raise ValueError(f"Producto con ID {producto_id} no encontrado")

        if not producto.is_status:
            raise ValueError(f"El producto {producto.nombre} no está disponible")

        # Obtener o crear carrito
        carrito = await self.obtener_o_crear_carrito(cliente_id)

        # Agregar item al carrito
        await self.carrito_repository.agregar_item(
            carrito_id=carrito.id,
            producto_id=producto.id,
            cantidad=cantidad,
            nombre_producto=producto.nombre,
            precio_unitario=float(producto.precio_unitario),
            imagen_url=producto.imagen_principal.url if producto.imagen_principal else None,
            codigo_producto=producto.codigo
        )

        # Retornar carrito actualizado
        return await self.carrito_repository.get_carrito_con_items(carrito.id)

    async def actualizar_cantidad_producto(
        self,
        cliente_id: int,
        producto_id: int,
        nueva_cantidad: int
    ) -> Carrito:
        """
        Actualiza la cantidad de un producto en el carrito.
        Si la cantidad es 0, remueve el producto.
        """
        # Obtener carrito del cliente
        carrito = await self.obtener_carrito_cliente(cliente_id)
        if not carrito:
            raise ValueError("El cliente no tiene un carrito activo")

        # Actualizar cantidad
        success = await self.carrito_repository.actualizar_cantidad_item(
            carrito_id=carrito.id,
            producto_id=producto_id,
            nueva_cantidad=nueva_cantidad
        )

        if not success:
            raise ValueError("Producto no encontrado en el carrito")

        # Retornar carrito actualizado
        return await self.carrito_repository.get_carrito_con_items(carrito.id)

    async def remover_producto(self, cliente_id: int, producto_id: int) -> Carrito:
        """
        Remueve un producto específico del carrito.
        """
        # Obtener carrito del cliente
        carrito = await self.obtener_carrito_cliente(cliente_id)
        if not carrito:
            raise ValueError("El cliente no tiene un carrito activo")

        # Remover item
        success = await self.carrito_repository.remover_item(
            carrito_id=carrito.id,
            producto_id=producto_id
        )

        if not success:
            raise ValueError("Producto no encontrado en el carrito")

        # Retornar carrito actualizado
        return await self.carrito_repository.get_carrito_con_items(carrito.id)

    async def limpiar_carrito(self, cliente_id: int) -> bool:
        """
        Limpia todos los productos del carrito del cliente.
        """
        # Obtener carrito del cliente
        carrito = await self.obtener_carrito_cliente(cliente_id)
        if not carrito:
            return True  # No hay carrito que limpiar

        # Limpiar carrito
        return await self.carrito_repository.limpiar_carrito(carrito.id)

    # ========================
    # Validaciones y verificaciones
    # ========================

    async def validar_carrito_para_checkout(self, cliente_id: int) -> Dict[str, Any]:
        """
        Valida que el carrito esté listo para proceder al checkout.

        Returns:
            Dict con 'valido' (bool) y 'errores' (List[str])
        """
        # Obtener carrito con items
        carrito = await self.obtener_carrito_cliente(cliente_id)
        if not carrito:
            return {
                "valido": False,
                "errores": ["No hay carrito activo para este cliente"]
            }

        carrito_completo = await self.carrito_repository.get_carrito_con_items(carrito.id)
        if not carrito_completo:
            return {
                "valido": False,
                "errores": ["Error al cargar el carrito"]
            }

        # Validar usando la lógica de la entidad
        errores = carrito_completo.validar_para_checkout()

        # Validaciones adicionales de negocio
        for item in carrito_completo.items:
            # Verificar que el producto sigue existiendo y activo
            producto = await self.producto_repository.get_by_id(item.producto_id)
            if not producto:
                errores.append(f"El producto '{item.nombre_producto}' ya no está disponible")
            elif not producto.is_status:
                errores.append(f"El producto '{item.nombre_producto}' ya no está activo")

        return {
            "valido": len(errores) == 0,
            "errores": errores,
            "carrito": carrito_completo if len(errores) == 0 else None
        }

    # ========================
    # Conversión y finalización
    # ========================

    async def convertir_carrito_a_venta(self, cliente_id: int) -> bool:
        """
        Convierte el carrito a una venta (marca como procesado).
        Este método se llamará después de crear la venta exitosamente.
        """
        carrito = await self.obtener_carrito_cliente(cliente_id)
        if not carrito:
            return False

        return await self.carrito_repository.convertir_a_venta(carrito.id)

    # ========================
    # Mantenimiento y limpieza
    # ========================

    async def limpiar_carritos_expirados(self) -> int:
        """
        Limpia carritos que han expirado.
        Método para ejecutar periódicamente.
        """
        return await self.carrito_repository.limpiar_carritos_expirados()

    async def obtener_carritos_por_expirar(self, horas: int = 24) -> List[Carrito]:
        """
        Obtiene carritos que van a expirar pronto.
        Útil para enviar notificaciones de recordatorio.
        """
        return await self.carrito_repository.get_carritos_por_expirar(horas)

    # ========================
    # Estadísticas y reportes
    # ========================

    async def obtener_estadisticas_carritos(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas generales de carritos.
        """
        return await self.carrito_repository.get_estadisticas_carritos()

    async def obtener_productos_mas_agregados(self, limite: int = 10) -> List[dict]:
        """
        Obtiene los productos que más se agregan a carritos.
        """
        return await self.carrito_repository.get_productos_mas_agregados(limite)

    # ========================
    # Métodos de sincronización con frontend
    # ========================

    async def sincronizar_carrito_frontend(
        self,
        cliente_id: int,
        items_frontend: List[Dict[str, Any]]
    ) -> Carrito:
        """
        Sincroniza el carrito del frontend (localStorage) con el backend.

        Args:
            cliente_id: ID del cliente
            items_frontend: Lista de items del frontend con formato:
                [{"producto_id": int, "cantidad": int}, ...]

        Returns:
            Carrito sincronizado
        """
        # Obtener o crear carrito
        carrito = await self.obtener_o_crear_carrito(cliente_id)

        # Limpiar carrito actual
        await self.limpiar_carrito(cliente_id)

        # Agregar items del frontend
        for item_data in items_frontend:
            try:
                await self.agregar_producto(
                    cliente_id=cliente_id,
                    producto_id=item_data["producto_id"],
                    cantidad=item_data["cantidad"]
                )
            except Exception as e:
                # Log error pero continúa con otros items
                print(f"Error sincronizando item {item_data}: {e}")
                continue

        # Retornar carrito actualizado
        return await self.carrito_repository.get_carrito_con_items(carrito.id)

    async def obtener_resumen_carrito(self, cliente_id: int) -> Dict[str, Any]:
        """
        Obtiene un resumen completo del carrito para mostrar en frontend.
        """
        carrito = await self.obtener_carrito_cliente(cliente_id)
        if not carrito:
            return {
                "tiene_carrito": False,
                "items": [],
                "cantidad_total": 0,
                "subtotal": 0,
                "impuestos": 0,
                "descuentos": 0,
                "total": 0
            }

        carrito_completo = await self.carrito_repository.get_carrito_con_items(carrito.id)

        return {
            "tiene_carrito": True,
            "carrito_id": carrito_completo.id,
            "items": [
                {
                    "id": item.id,
                    "producto_id": item.producto_id,
                    "nombre_producto": item.nombre_producto,
                    "codigo_producto": item.codigo_producto,
                    "precio_unitario": float(item.precio_unitario),
                    "cantidad": item.cantidad,
                    "subtotal": float(item.subtotal),
                    "imagen_url": item.imagen_url
                }
                for item in carrito_completo.items
            ],
            "cantidad_total": carrito_completo.cantidad_total_items,
            "subtotal": float(carrito_completo.subtotal),
            "impuestos": float(carrito_completo.impuestos),
            "descuentos": float(carrito_completo.descuentos),
            "total": float(carrito_completo.total),
            "created_at": carrito_completo.created_at.isoformat() if carrito_completo.created_at else None,
            "expires_at": carrito_completo.expires_at.isoformat() if carrito_completo.expires_at else None
        }
