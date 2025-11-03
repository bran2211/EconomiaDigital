from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime

from app.domain.entities.producto_stock import ProductoStock, MovimientoStock
from app.domain.repositories.producto_stock_repository import ProductoStockRepository
from app.core.exceptions import ValidationException, NotFoundException, ConflictException


class ProductoStockUseCases:
    """
    Casos de uso para la gestión de stock de productos por sucursal.
    
    Contiene toda la lógica de negocio relacionada con:
    - Gestión de inventario por sucursal
    - Transferencias entre sucursales
    - Ajustes de stock
    - Reportes y consultas de disponibilidad
    """
    
    def __init__(self, stock_repository: ProductoStockRepository):
        self.stock_repository = stock_repository

    # ========================
    # Consultas de stock
    # ========================
    
    async def get_stock_producto_sucursal(
        self, 
        producto_id: int, 
        branch_id: int
    ) -> Optional[ProductoStock]:
        """Obtiene el stock de un producto en una sucursal específica"""
        return await self.stock_repository.get_by_producto_branch(producto_id, branch_id)
    
    async def get_stock_producto_todas_sucursales(self, producto_id: int) -> List[ProductoStock]:
        """Obtiene el stock de un producto en todas las sucursales"""
        return await self.stock_repository.get_stock_by_producto(producto_id)
    
    async def get_inventario_sucursal(self, branch_id: int) -> List[ProductoStock]:
        """Obtiene todo el inventario de una sucursal"""
        return await self.stock_repository.get_stock_by_branch(branch_id)
    
    async def get_stock_total_producto(self, producto_id: int) -> int:
        """Obtiene el stock total de un producto sumando todas las sucursales"""
        return await self.stock_repository.get_stock_total_producto(producto_id)

    async def verificar_disponibilidad_producto(
        self,
        producto_id: int,
        branch_id: int,
        cantidad_requerida: int
    ) -> Dict[str, Any]:
        """
        Verifica la disponibilidad de un producto en una sucursal.
        
        Returns:
            Dict con información detallada de disponibilidad
        """
        stock = await self.stock_repository.get_by_producto_branch(producto_id, branch_id)
        
        if not stock:
            return {
                'disponible': False,
                'stock_actual': 0,
                'cantidad_requerida': cantidad_requerida,
                'faltante': cantidad_requerida,
                'mensaje': 'Producto sin stock en esta sucursal'
            }
        
        disponible = stock.cantidad >= cantidad_requerida
        faltante = max(0, cantidad_requerida - stock.cantidad)
        
        return {
            'disponible': disponible,
            'stock_actual': stock.cantidad,
            'cantidad_requerida': cantidad_requerida,
            'faltante': faltante,
            'stock_minimo': stock.stock_minimo,
            'stock_maximo': stock.stock_maximo,
            'tiene_stock_bajo': stock.tiene_stock_bajo,
            'mensaje': 'Stock disponible' if disponible else f'Stock insuficiente. Faltan {faltante} unidades'
        }

    # ========================
    # Operaciones de stock
    # ========================
    
    async def inicializar_stock_producto(
        self,
        producto_id: int,
        branch_id: int,
        cantidad_inicial: int,
        stock_minimo: Optional[int] = None,
        stock_maximo: Optional[int] = None,
        motivo: str = "Inicialización de stock",
        created_by: Optional[int] = None
    ) -> ProductoStock:
        """
        Inicializa el stock de un producto en una sucursal.
        
        Esta operación solo debe usarse para productos nuevos o 
        para establecer stock por primera vez en una sucursal.
        """
        # Verificar que no exista stock previo
        stock_existente = await self.stock_repository.get_by_producto_branch(producto_id, branch_id)
        if stock_existente:
            raise ConflictException(
                f"Ya existe stock para el producto {producto_id} en la sucursal {branch_id}. "
                "Use ajustar_stock para modificar cantidades existentes."
            )
        
        # Validar parámetros
        if cantidad_inicial < 0:
            raise ValidationException("La cantidad inicial no puede ser negativa")
        
        # Crear stock inicial
        stock = await self.stock_repository.create_or_update_stock(
            producto_id=producto_id,
            branch_id=branch_id,
            cantidad=cantidad_inicial,
            stock_minimo=stock_minimo,
            stock_maximo=stock_maximo,
            created_by=created_by
        )
        
        # Registrar movimiento si hay cantidad inicial
        if cantidad_inicial > 0:
            movimiento = MovimientoStock(
                producto_id=producto_id,
                branch_id=branch_id,
                tipo_movimiento='ENTRADA',
                cantidad=cantidad_inicial,
                cantidad_anterior=0,
                cantidad_nueva=cantidad_inicial,
                motivo=motivo,
                referencia='INIT',
                created_by=created_by
            )
            await self.stock_repository.registrar_movimiento(movimiento)
        
        return stock

    async def ajustar_stock_producto(
        self,
        producto_id: int,
        branch_id: int,
        nueva_cantidad: int,
        motivo: str,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Ajusta el stock de un producto a una cantidad específica.
        
        Returns:
            Dict con información del ajuste realizado
        """
        if nueva_cantidad < 0:
            raise ValidationException("La nueva cantidad no puede ser negativa")
        
        # Obtener stock actual
        stock_anterior = await self.stock_repository.get_by_producto_branch(producto_id, branch_id)
        cantidad_anterior = stock_anterior.cantidad if stock_anterior else 0
        
        # Realizar ajuste
        stock_nuevo = await self.stock_repository.ajustar_stock(
            producto_id=producto_id,
            branch_id=branch_id,
            nueva_cantidad=nueva_cantidad,
            motivo=motivo,
            referencia=referencia,
            observaciones=observaciones,
            created_by=created_by
        )
        
        diferencia = nueva_cantidad - cantidad_anterior
        tipo_ajuste = 'incremento' if diferencia > 0 else 'decremento' if diferencia < 0 else 'sin_cambio'
        
        return {
            'stock_actualizado': stock_nuevo,
            'cantidad_anterior': cantidad_anterior,
            'cantidad_nueva': nueva_cantidad,
            'diferencia': diferencia,
            'tipo_ajuste': tipo_ajuste,
            'mensaje': f'Stock ajustado de {cantidad_anterior} a {nueva_cantidad} ({diferencia:+d} unidades)'
        }

    async def entrada_stock(
        self,
        producto_id: int,
        branch_id: int,
        cantidad: int,
        motivo: str = "Entrada de mercancía",
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> Dict[str, Any]:
        """Registra una entrada de stock (compras, devoluciones, etc.)"""
        if cantidad <= 0:
            raise ValidationException("La cantidad de entrada debe ser positiva")
        
        stock_anterior = await self.stock_repository.get_by_producto_branch(producto_id, branch_id)
        cantidad_anterior = stock_anterior.cantidad if stock_anterior else 0
        
        stock_nuevo = await self.stock_repository.incrementar_stock(
            producto_id=producto_id,
            branch_id=branch_id,
            cantidad=cantidad,
            tipo_movimiento='ENTRADA',
            motivo=motivo,
            referencia=referencia,
            observaciones=observaciones,
            created_by=created_by
        )
        
        return {
            'stock_actualizado': stock_nuevo,
            'cantidad_anterior': cantidad_anterior,
            'cantidad_nueva': stock_nuevo.cantidad,
            'cantidad_entrada': cantidad,
            'mensaje': f'Entrada registrada: +{cantidad} unidades (Stock: {cantidad_anterior} → {stock_nuevo.cantidad})'
        }

    async def salida_stock(
        self,
        producto_id: int,
        branch_id: int,
        cantidad: int,
        motivo: str = "Venta",
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None,
        validar_disponibilidad: bool = True
    ) -> Dict[str, Any]:
        """Registra una salida de stock (ventas, transferencias, etc.)"""
        if cantidad <= 0:
            raise ValidationException("La cantidad de salida debe ser positiva")
        
        # Validar disponibilidad si se requiere
        if validar_disponibilidad:
            disponibilidad = await self.verificar_disponibilidad_producto(
                producto_id, branch_id, cantidad
            )
            if not disponibilidad['disponible']:
                raise ValidationException(disponibilidad['mensaje'])
        
        stock_anterior = await self.stock_repository.get_by_producto_branch(producto_id, branch_id)
        
        stock_nuevo = await self.stock_repository.decrementar_stock(
            producto_id=producto_id,
            branch_id=branch_id,
            cantidad=cantidad,
            tipo_movimiento='SALIDA',
            motivo=motivo,
            referencia=referencia,
            observaciones=observaciones,
            created_by=created_by
        )
        
        return {
            'stock_actualizado': stock_nuevo,
            'cantidad_anterior': stock_anterior.cantidad,
            'cantidad_nueva': stock_nuevo.cantidad,
            'cantidad_salida': cantidad,
            'mensaje': f'Salida registrada: -{cantidad} unidades (Stock: {stock_anterior.cantidad} → {stock_nuevo.cantidad})'
        }

    # ========================
    # Transferencias entre sucursales
    # ========================
    
    async def transferir_stock_entre_sucursales(
        self,
        producto_id: int,
        branch_origen_id: int,
        branch_destino_id: int,
        cantidad: int,
        motivo: str = "Transferencia entre sucursales",
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Transfiere stock de un producto entre sucursales.
        
        Returns:
            Dict con información completa de la transferencia
        """
        if cantidad <= 0:
            raise ValidationException("La cantidad a transferir debe ser positiva")
        
        if branch_origen_id == branch_destino_id:
            raise ValidationException("No se puede transferir a la misma sucursal")
        
        # Verificar disponibilidad en origen
        disponibilidad = await self.verificar_disponibilidad_producto(
            producto_id, branch_origen_id, cantidad
        )
        if not disponibilidad['disponible']:
            raise ValidationException(
                f"Stock insuficiente en sucursal origen. {disponibilidad['mensaje']}"
            )
        
        # Generar referencia única si no se proporciona
        if not referencia:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            referencia = f"TRANS-{producto_id}-{branch_origen_id}-{branch_destino_id}-{timestamp}"
        
        # Realizar transferencia
        resultado_transferencia = await self.stock_repository.transferir_stock(
            producto_id=producto_id,
            branch_origen_id=branch_origen_id,
            branch_destino_id=branch_destino_id,
            cantidad=cantidad,
            motivo=motivo,
            referencia=referencia,
            observaciones=observaciones,
            created_by=created_by
        )
        
        return {
            'transferencia_exitosa': True,
            'stock_origen': resultado_transferencia['origen'],
            'stock_destino': resultado_transferencia['destino'],
            'cantidad_transferida': cantidad,
            'referencia': referencia,
            'mensaje': f'Transferencia completada: {cantidad} unidades del producto {producto_id} de sucursal {branch_origen_id} a {branch_destino_id}'
        }

    async def validar_transferencia(
        self,
        producto_id: int,
        branch_origen_id: int,
        branch_destino_id: int,
        cantidad: int
    ) -> Dict[str, Any]:
        """
        Valida si una transferencia es posible sin ejecutarla.
        
        Returns:
            Dict con validaciones y recomendaciones
        """
        errores = []
        advertencias = []
        
        # Validaciones básicas
        if cantidad <= 0:
            errores.append("La cantidad debe ser positiva")
        
        if branch_origen_id == branch_destino_id:
            errores.append("No se puede transferir a la misma sucursal")
        
        # Verificar que existan las sucursales
        if not await self.stock_repository.existe_branch(branch_origen_id):
            errores.append(f"Sucursal origen {branch_origen_id} no existe")
        
        if not await self.stock_repository.existe_branch(branch_destino_id):
            errores.append(f"Sucursal destino {branch_destino_id} no existe")
        
        # Verificar que exista el producto
        if not await self.stock_repository.existe_producto(producto_id):
            errores.append(f"Producto {producto_id} no existe")
        
        # Verificar disponibilidad en origen
        if not errores:  # Solo si no hay errores previos
            disponibilidad = await self.verificar_disponibilidad_producto(
                producto_id, branch_origen_id, cantidad
            )
            
            if not disponibilidad['disponible']:
                errores.append(f"Stock insuficiente en origen: {disponibilidad['mensaje']}")
            elif disponibilidad['stock_actual'] - cantidad <= (disponibilidad.get('stock_minimo') or 0):
                advertencias.append(
                    f"La transferencia dejará el stock origen por debajo del mínimo recomendado"
                )
        
        es_valida = len(errores) == 0
        
        return {
            'es_valida': es_valida,
            'errores': errores,
            'advertencias': advertencias,
            'puede_proceder': es_valida,
            'recomendaciones': [
                "Verificar que la transferencia sea realmente necesaria",
                "Confirmar que el producto llegue en buenas condiciones",
                "Registrar la transferencia en el sistema de la sucursal destino"
            ] if es_valida else []
        }

    # ========================
    # Reportes y estadísticas
    # ========================
    
    async def get_resumen_stock_producto(self, producto_id: int) -> Dict[str, Any]:
        """Obtiene un resumen completo del stock de un producto"""
        stocks_sucursales = await self.stock_repository.get_stock_by_producto(producto_id)
        
        if not stocks_sucursales:
            return {
                'producto_id': producto_id,
                'total_stock': 0,
                'sucursales_con_stock': 0,
                'sucursales_sin_stock': 0,
                'stock_por_sucursal': [],
                'alertas': ['Producto sin stock en ninguna sucursal']
            }
        
        total_stock = sum(stock.cantidad for stock in stocks_sucursales)
        sucursales_con_stock = len([s for s in stocks_sucursales if s.cantidad > 0])
        sucursales_sin_stock = len([s for s in stocks_sucursales if s.cantidad == 0])
        
        # Detectar alertas
        alertas = []
        stock_bajo = [s for s in stocks_sucursales if s.tiene_stock_bajo]
        if stock_bajo:
            alertas.append(f"{len(stock_bajo)} sucursal(es) con stock bajo")
        
        sin_stock = [s for s in stocks_sucursales if s.esta_sin_stock]
        if sin_stock:
            alertas.append(f"{len(sin_stock)} sucursal(es) sin stock")
        
        return {
            'producto_id': producto_id,
            'total_stock': total_stock,
            'sucursales_con_stock': sucursales_con_stock,
            'sucursales_sin_stock': sucursales_sin_stock,
            'stock_por_sucursal': [
                {
                    'branch_id': stock.branch_id,
                    'cantidad': stock.cantidad,
                    'stock_minimo': stock.stock_minimo,
                    'stock_maximo': stock.stock_maximo,
                    'tiene_stock_bajo': stock.tiene_stock_bajo,
                    'esta_sin_stock': stock.esta_sin_stock
                } for stock in stocks_sucursales
            ],
            'alertas': alertas
        }

    async def get_productos_stock_critico(
        self,
        branch_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Obtiene productos con stock crítico (sin stock o por debajo del mínimo).
        
        Args:
            branch_id: ID de sucursal específica (opcional)
        """
        if branch_id:
            stocks = await self.stock_repository.get_stock_by_branch(branch_id)
        else:
            # Obtener todos los stocks
            stocks = await self.stock_repository.get_all()
        
        productos_criticos = []
        
        for stock in stocks:
            if stock.esta_sin_stock or stock.tiene_stock_bajo:
                productos_criticos.append({
                    'producto_id': stock.producto_id,
                    'branch_id': stock.branch_id,
                    'cantidad_actual': stock.cantidad,
                    'stock_minimo': stock.stock_minimo,
                    'stock_maximo': stock.stock_maximo,
                    'tipo_alerta': 'SIN_STOCK' if stock.esta_sin_stock else 'STOCK_BAJO',
                    'prioridad': 'ALTA' if stock.esta_sin_stock else 'MEDIA',
                    'recomendacion': 'Reabastecer urgentemente' if stock.esta_sin_stock else 'Revisar reabastecimiento'
                })
        
        # Ordenar por prioridad (sin stock primero)
        productos_criticos.sort(key=lambda x: (x['tipo_alerta'] != 'SIN_STOCK', x['cantidad_actual']))
        
        return productos_criticos