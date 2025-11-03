from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime, date

from app.domain.entities.pedido import Pedido, PedidoItem, ComprobanteTransferencia, EstadoPedido, EstadoComprobante

class PedidoRepository(ABC):
    """Repositorio abstracto para operaciones con Pedidos"""

    @abstractmethod
    async def crear_pedido(self, pedido: Pedido) -> Pedido:
        """Crear un nuevo pedido"""
        pass

    @abstractmethod
    async def obtener_por_id(self, pedido_id: int) -> Optional[Pedido]:
        """Obtener un pedido por su ID"""
        pass

    @abstractmethod
    async def obtener_por_numero(self, numero_pedido: str) -> Optional[Pedido]:
        """Obtener un pedido por su número único"""
        pass

    @abstractmethod
    async def obtener_pedidos_cliente(
        self,
        cliente_id: int,
        page: int = 1,
        limit: int = 10,
        estado: Optional[EstadoPedido] = None
    ) -> List[Pedido]:
        """Obtener pedidos de un cliente específico"""
        pass

    @abstractmethod
    async def obtener_pedidos_por_estado(
        self,
        estado: EstadoPedido,
        page: int = 1,
        limit: int = 10,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[Pedido]:
        """Obtener pedidos filtrados por estado"""
        pass

    @abstractmethod
    async def obtener_todos(
        self,
        page: int = 1,
        limit: int = 20
    ) -> List[Pedido]:
        """Obtener todos los pedidos con paginación"""
        pass

    @abstractmethod
    async def actualizar_pedido(self, pedido: Pedido) -> Pedido:
        """Actualizar un pedido existente"""
        pass

    @abstractmethod
    async def cambiar_estado(self, pedido_id: int, nuevo_estado: EstadoPedido) -> bool:
        """Cambiar el estado de un pedido"""
        pass

    @abstractmethod
    async def eliminar_pedido(self, pedido_id: int) -> bool:
        """Eliminar un pedido (soft delete)"""
        pass

    @abstractmethod
    async def contar_pedidos_cliente(self, cliente_id: int) -> int:
        """Contar total de pedidos de un cliente"""
        pass

    @abstractmethod
    async def generar_numero_pedido(self) -> str:
        """Generar número único de pedido"""
        pass

    # =============================
    # Transacciones atómicas
    # =============================

    @abstractmethod
    async def crear_pedido_transaccional(
        self,
        pedido: Pedido,
        items: List[PedidoItem],
        productos_cantidades: List[dict]
    ) -> Pedido:
        """
        Crear un pedido completo en una sola transacción atómica.

        Args:
            pedido: Datos del pedido principal
            items: Lista de items del pedido
            productos_cantidades: Lista de dicts con producto_id y cantidad para descuento de stock

        Returns:
            Pedido creado con items incluidos

        Raises:
            ValueError: Si falla alguna parte de la transacción
        """
        pass

class PedidoItemRepository(ABC):
    """Repositorio abstracto para operaciones con Items de Pedido"""

    @abstractmethod
    async def crear_item(self, item: PedidoItem) -> PedidoItem:
        """Crear un nuevo item de pedido"""
        pass

    @abstractmethod
    async def obtener_items_pedido(self, pedido_id: int) -> List[PedidoItem]:
        """Obtener todos los items de un pedido"""
        pass

    @abstractmethod
    async def obtener_item_por_id(self, item_id: int) -> Optional[PedidoItem]:
        """Obtener un item específico por ID"""
        pass

    @abstractmethod
    async def actualizar_item(self, item: PedidoItem) -> PedidoItem:
        """Actualizar un item de pedido"""
        pass

    @abstractmethod
    async def eliminar_item(self, item_id: int) -> bool:
        """Eliminar un item de pedido"""
        pass

class ComprobanteRepository(ABC):
    """Repositorio abstracto para operaciones con Comprobantes de Transferencia"""

    @abstractmethod
    async def crear_comprobante(self, comprobante: ComprobanteTransferencia) -> ComprobanteTransferencia:
        """Crear un nuevo comprobante"""
        pass

    @abstractmethod
    async def obtener_por_id(self, comprobante_id: int) -> Optional[ComprobanteTransferencia]:
        """Obtener un comprobante por su ID"""
        pass

    @abstractmethod
    async def obtener_comprobantes_pedido(self, pedido_id: int) -> List[ComprobanteTransferencia]:
        """Obtener todos los comprobantes de un pedido"""
        pass

    @abstractmethod
    async def obtener_comprobantes_pendientes(
        self,
        page: int = 1,
        limit: int = 10,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None
    ) -> List[ComprobanteTransferencia]:
        """Obtener comprobantes pendientes de validación"""
        pass

    @abstractmethod
    async def actualizar_comprobante(self, comprobante: ComprobanteTransferencia) -> ComprobanteTransferencia:
        """Actualizar un comprobante existente"""
        pass

    @abstractmethod
    async def validar_comprobante(
        self,
        comprobante_id: int,
        aprobado: bool,
        validado_por: int,
        comentarios: Optional[str] = None,
        motivo_rechazo: Optional[str] = None
    ) -> bool:
        """Validar (aprobar o rechazar) un comprobante"""
        pass

    @abstractmethod
    async def eliminar_comprobante(self, comprobante_id: int) -> bool:
        """Eliminar un comprobante"""
        pass

    @abstractmethod
    async def contar_comprobantes_pendientes(self) -> int:
        """Contar comprobantes pendientes de validación"""
        pass