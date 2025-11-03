from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy import func, and_, or_, text
from sqlalchemy.exc import IntegrityError

from app.domain.entities.producto_stock import ProductoStock, MovimientoStock
from app.domain.repositories.producto_stock_repository import ProductoStockRepository
from app.infrastructure.orm.models import (
    ProductoStockModel, 
    MovimientoStockModel, 
    ProductoModel, 
    BranchModel
)
from app.core.exceptions import (
    NotFoundException, 
    ValidationException, 
    ConflictException
)


class ProductoStockRepositoryImpl(ProductoStockRepository):
    """
    Implementación del repositorio de stock de productos por sucursal.
    
    Maneja todas las operaciones de inventario con validaciones de negocio
    y registros de auditoría completos.
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Operaciones básicas de stock
    # ========================
    
    async def get_by_producto_branch(
        self, 
        producto_id: int, 
        branch_id: int
    ) -> Optional[ProductoStock]:
        """Obtiene el stock de un producto en una sucursal específica"""
        query = select(ProductoStockModel).where(
            and_(
                ProductoStockModel.producto_id == producto_id,
                ProductoStockModel.branch_id == branch_id
            )
        )
        result = await self.session.execute(query)
        stock_model = result.scalar_one_or_none()
        
        if not stock_model:
            return None
            
        return self._model_to_entity(stock_model)

    async def create_or_update_stock(
        self, 
        producto_id: int, 
        branch_id: int, 
        cantidad: int,
        stock_minimo: Optional[int] = None,
        stock_maximo: Optional[int] = None,
        created_by: Optional[int] = None
    ) -> ProductoStock:
        """Crea o actualiza el stock de un producto en una sucursal"""
        # Validar que existan producto y sucursal
        await self._validate_producto_branch_exist(producto_id, branch_id)
        
        # Buscar stock existente
        existing_stock = await self.get_by_producto_branch(producto_id, branch_id)
        
        if existing_stock:
            # Actualizar stock existente
            query = select(ProductoStockModel).where(
                and_(
                    ProductoStockModel.producto_id == producto_id,
                    ProductoStockModel.branch_id == branch_id
                )
            )
            result = await self.session.execute(query)
            stock_model = result.scalar_one()
            
            stock_model.cantidad = cantidad
            stock_model.stock_minimo = stock_minimo
            stock_model.stock_maximo = stock_maximo
            stock_model.updated_at = func.now()
            stock_model.updated_by = created_by
        else:
            # Crear nuevo stock
            stock_model = ProductoStockModel(
                producto_id=producto_id,
                branch_id=branch_id,
                cantidad=cantidad,
                stock_minimo=stock_minimo,
                stock_maximo=stock_maximo,
                created_by=created_by
            )
            self.session.add(stock_model)
        
        try:
            await self.session.commit()
            await self.session.refresh(stock_model)
            
            # Actualizar el saldo del producto
            await self._actualizar_saldo_producto(producto_id)
            
            return self._model_to_entity(stock_model)
        except IntegrityError as e:
            await self.session.rollback()
            raise ValidationException(f"Error de integridad al manejar stock: {str(e)}")

    async def get_stock_by_producto(self, producto_id: int) -> List[ProductoStock]:
        """Obtiene el stock de un producto en todas las sucursales"""
        query = select(ProductoStockModel).options(
            joinedload(ProductoStockModel.branch)
        ).where(ProductoStockModel.producto_id == producto_id)
        
        result = await self.session.execute(query)
        stock_models = result.scalars().all()
        
        return [self._model_to_entity(model) for model in stock_models]

    async def get_stock_by_branch(self, branch_id: int) -> List[ProductoStock]:
        """Obtiene todo el stock de una sucursal"""
        query = select(ProductoStockModel).options(
            joinedload(ProductoStockModel.producto)
        ).where(ProductoStockModel.branch_id == branch_id)
        
        result = await self.session.execute(query)
        stock_models = result.scalars().all()
        
        return [self._model_to_entity(model) for model in stock_models]

    async def get_stock_total_producto(self, producto_id: int) -> int:
        """Obtiene el stock total de un producto sumando todas las sucursales"""
        query = select(func.coalesce(func.sum(ProductoStockModel.cantidad), 0)).where(
            ProductoStockModel.producto_id == producto_id
        )
        result = await self.session.execute(query)
        return result.scalar() or 0

    # ========================
    # Operaciones de movimientos
    # ========================

    async def ajustar_stock(
        self,
        producto_id: int,
        branch_id: int,
        nueva_cantidad: int,
        motivo: str,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> ProductoStock:
        """Ajusta el stock de un producto en una sucursal a una cantidad específica"""
        # Validar parámetros
        if nueva_cantidad < 0:
            raise ValidationException("La nueva cantidad no puede ser negativa")
        
        # Obtener o crear stock
        stock_actual = await self.get_by_producto_branch(producto_id, branch_id)
        cantidad_anterior = stock_actual.cantidad if stock_actual else 0
        
        # Crear o actualizar stock
        stock_actualizado = await self.create_or_update_stock(
            producto_id, branch_id, nueva_cantidad, 
            stock_actual.stock_minimo if stock_actual else None,
            stock_actual.stock_maximo if stock_actual else None,
            created_by
        )
        
        # Registrar movimiento
        movimiento = MovimientoStock(
            producto_id=producto_id,
            branch_id=branch_id,
            tipo_movimiento='AJUSTE',
            cantidad=abs(nueva_cantidad - cantidad_anterior),
            cantidad_anterior=cantidad_anterior,
            cantidad_nueva=nueva_cantidad,
            motivo=motivo,
            referencia=referencia,
            observaciones=observaciones,
            created_by=created_by
        )
        
        await self.registrar_movimiento(movimiento)
        
        # Actualizar el saldo del producto
        await self._actualizar_saldo_producto(producto_id)
        
        return stock_actualizado

    async def incrementar_stock(
        self,
        producto_id: int,
        branch_id: int,
        cantidad: int,
        tipo_movimiento: str = 'ENTRADA',
        motivo: Optional[str] = None,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None,
        branch_origen_id: Optional[int] = None
    ) -> ProductoStock:
        """Incrementa el stock de un producto en una sucursal"""
        if cantidad <= 0:
            raise ValidationException("La cantidad a incrementar debe ser positiva")
        
        # Obtener stock actual
        stock_actual = await self.get_by_producto_branch(producto_id, branch_id)
        cantidad_anterior = stock_actual.cantidad if stock_actual else 0
        nueva_cantidad = cantidad_anterior + cantidad
        
        # Actualizar stock
        stock_actualizado = await self.create_or_update_stock(
            producto_id, branch_id, nueva_cantidad,
            stock_actual.stock_minimo if stock_actual else None,
            stock_actual.stock_maximo if stock_actual else None,
            created_by
        )
        
        # Registrar movimiento
        # Para TRANSFERENCIA_IN, el branch_destino_id es None porque estamos en la sucursal destino
        # pero guardamos el branch_origen_id como referencia
        branch_destino_id = None
        if tipo_movimiento == 'TRANSFERENCIA_IN':
            branch_destino_id = branch_origen_id
        
        movimiento = MovimientoStock(
            producto_id=producto_id,
            branch_id=branch_id,
            tipo_movimiento=tipo_movimiento,
            cantidad=cantidad,
            cantidad_anterior=cantidad_anterior,
            cantidad_nueva=nueva_cantidad,
            motivo=motivo,
            referencia=referencia,
            observaciones=observaciones,
            created_by=created_by,
            branch_destino_id=branch_destino_id
        )
        
        await self.registrar_movimiento(movimiento)
        
        # Actualizar el saldo del producto
        await self._actualizar_saldo_producto(producto_id)
        
        return stock_actualizado

    async def decrementar_stock(
        self,
        producto_id: int,
        branch_id: int,
        cantidad: int,
        tipo_movimiento: str = 'SALIDA',
        motivo: Optional[str] = None,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None,
        branch_destino_id: Optional[int] = None
    ) -> ProductoStock:
        """Decrementa el stock de un producto en una sucursal"""
        if cantidad <= 0:
            raise ValidationException("La cantidad a decrementar debe ser positiva")
        
        # Obtener stock actual
        stock_actual = await self.get_by_producto_branch(producto_id, branch_id)
        if not stock_actual:
            raise ValidationException("No existe stock para este producto en la sucursal")
        
        if cantidad > stock_actual.cantidad:
            raise ValidationException(
                f"Stock insuficiente. Disponible: {stock_actual.cantidad}, Solicitado: {cantidad}"
            )
        
        nueva_cantidad = stock_actual.cantidad - cantidad
        
        # Actualizar stock
        stock_actualizado = await self.create_or_update_stock(
            producto_id, branch_id, nueva_cantidad,
            stock_actual.stock_minimo,
            stock_actual.stock_maximo,
            created_by
        )
        
        # Registrar movimiento
        movimiento = MovimientoStock(
            producto_id=producto_id,
            branch_id=branch_id,
            tipo_movimiento=tipo_movimiento,
            cantidad=cantidad,
            cantidad_anterior=stock_actual.cantidad,
            cantidad_nueva=nueva_cantidad,
            motivo=motivo,
            referencia=referencia,
            observaciones=observaciones,
            created_by=created_by,
            branch_destino_id=branch_destino_id
        )
        
        await self.registrar_movimiento(movimiento)
        
        # Actualizar el saldo del producto
        await self._actualizar_saldo_producto(producto_id)
        
        return stock_actualizado

    # ========================
    # Transferencias entre sucursales
    # ========================

    async def transferir_stock(
        self,
        producto_id: int,
        branch_origen_id: int,
        branch_destino_id: int,
        cantidad: int,
        motivo: Optional[str] = None,
        referencia: Optional[str] = None,
        observaciones: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> Dict[str, ProductoStock]:
        """Transfiere stock de un producto entre sucursales"""
        if cantidad <= 0:
            raise ValidationException("La cantidad a transferir debe ser positiva")
        
        if branch_origen_id == branch_destino_id:
            raise ValidationException("No se puede transferir a la misma sucursal")
        
        # Validar disponibilidad
        stock_origen = await self.get_by_producto_branch(producto_id, branch_origen_id)
        if not stock_origen:
            raise ValidationException(f"No se encontró stock del producto {producto_id} en la sucursal {branch_origen_id}")
        
        if stock_origen.cantidad < cantidad:
            raise ValidationException(
                f"Stock insuficiente en sucursal origen. "
                f"Disponible: {stock_origen.cantidad}, Solicitado: {cantidad}"
            )
        
        try:
            # Decrementar en origen
            stock_origen = await self.decrementar_stock(
                producto_id, branch_origen_id, cantidad,
                'TRANSFERENCIA_OUT', motivo, referencia, 
                f"Transferencia a sucursal {branch_destino_id}. {observaciones or ''}".strip(),
                created_by, branch_destino_id
            )
            
            # Incrementar en destino
            stock_destino = await self.incrementar_stock(
                producto_id, branch_destino_id, cantidad,
                'TRANSFERENCIA_IN', motivo, referencia,
                f"Transferencia desde sucursal {branch_origen_id}. {observaciones or ''}".strip(),
                created_by, branch_origen_id
            )
            
            # Actualizar movimientos con referencia cruzada
            await self._actualizar_transferencias_cruzadas(
                producto_id, branch_origen_id, branch_destino_id, referencia
            )
            
            # Actualizar el saldo del producto (el stock total no cambia en transferencias)
            await self._actualizar_saldo_producto(producto_id)
            
            return {
                'origen': stock_origen,
                'destino': stock_destino
            }
            
        except Exception as e:
            await self.session.rollback()
            raise ValidationException(f"Error en transferencia: {str(e)}")

    async def puede_transferir(
        self,
        producto_id: int,
        branch_origen_id: int,
        cantidad: int
    ) -> bool:
        """Verifica si se puede realizar una transferencia"""
        stock_origen = await self.get_by_producto_branch(producto_id, branch_origen_id)
        return stock_origen is not None and stock_origen.cantidad >= cantidad

    # ========================
    # Métodos de apoyo y validación
    # ========================
    
    async def _validate_producto_branch_exist(self, producto_id: int, branch_id: int):
        """Valida que existan el producto y la sucursal"""
        # Verificar producto
        producto_query = select(ProductoModel.id).where(ProductoModel.id == producto_id)
        result = await self.session.execute(producto_query)
        if not result.scalar_one_or_none():
            raise NotFoundException(f"Producto con ID {producto_id} no encontrado")
        
        # Verificar sucursal
        branch_query = select(BranchModel.id).where(BranchModel.id == branch_id)
        result = await self.session.execute(branch_query)
        if not result.scalar_one_or_none():
            raise NotFoundException(f"Sucursal con ID {branch_id} no encontrada")

    def _model_to_entity(self, model: ProductoStockModel) -> ProductoStock:
        """Convierte un modelo ORM a entidad de dominio"""
        return ProductoStock(
            id=model.id,
            producto_id=model.producto_id,
            branch_id=model.branch_id,
            cantidad=model.cantidad,
            stock_minimo=model.stock_minimo,
            stock_maximo=model.stock_maximo,
            created_at=model.created_at,
            updated_at=model.updated_at,
            created_by=model.created_by,
            updated_by=model.updated_by
        )

    def _movimiento_model_to_entity(self, model: MovimientoStockModel) -> MovimientoStock:
        """Convierte un modelo ORM de movimiento a entidad de dominio"""
        return MovimientoStock(
            id=model.id,
            producto_id=model.producto_id,
            branch_id=model.branch_id,
            tipo_movimiento=model.tipo_movimiento,
            cantidad=model.cantidad,
            cantidad_anterior=model.cantidad_anterior,
            cantidad_nueva=model.cantidad_nueva,
            motivo=model.motivo,
            referencia=model.referencia,
            branch_destino_id=model.branch_destino_id,
            observaciones=model.observaciones,
            created_at=model.created_at,
            created_by=model.created_by
        )

    async def registrar_movimiento(self, movimiento: MovimientoStock) -> MovimientoStock:
        """Registra un movimiento de stock"""
        movimiento_model = MovimientoStockModel(
            producto_id=movimiento.producto_id,
            branch_id=movimiento.branch_id,
            tipo_movimiento=movimiento.tipo_movimiento,
            cantidad=movimiento.cantidad,
            cantidad_anterior=movimiento.cantidad_anterior,
            cantidad_nueva=movimiento.cantidad_nueva,
            motivo=movimiento.motivo,
            referencia=movimiento.referencia,
            branch_destino_id=movimiento.branch_destino_id,
            observaciones=movimiento.observaciones,
            created_by=movimiento.created_by
        )
        
        self.session.add(movimiento_model)
        await self.session.commit()
        await self.session.refresh(movimiento_model)
        
        return self._movimiento_model_to_entity(movimiento_model)

    async def _actualizar_transferencias_cruzadas(
        self, 
        producto_id: int, 
        branch_origen_id: int, 
        branch_destino_id: int, 
        referencia: Optional[str]
    ):
        """Actualiza los movimientos de transferencia con referencia cruzada"""
        if not referencia:
            return
            
        # Actualizar movimiento de salida con referencia al destino
        query_out = select(MovimientoStockModel).where(
            and_(
                MovimientoStockModel.producto_id == producto_id,
                MovimientoStockModel.branch_id == branch_origen_id,
                MovimientoStockModel.tipo_movimiento == 'TRANSFERENCIA_OUT',
                MovimientoStockModel.referencia == referencia
            )
        ).order_by(MovimientoStockModel.created_at.desc())
        
        result = await self.session.execute(query_out)
        movimiento_out = result.scalar_one_or_none()
        if movimiento_out:
            movimiento_out.branch_destino_id = branch_destino_id

    async def _actualizar_saldo_producto(self, producto_id: int):
        """Actualiza el campo saldo del producto con el stock total de todas las sucursales"""
        try:
            # Calcular stock total
            stock_total = await self.get_stock_total_producto(producto_id)
            
            # Actualizar el campo saldo del producto
            update_query = select(ProductoModel).where(ProductoModel.id == producto_id)
            result = await self.session.execute(update_query)
            producto = result.scalar_one_or_none()
            
            if producto:
                producto.saldo = stock_total
                await self.session.commit()
                
        except Exception as e:
            await self.session.rollback()
            # Log the error but don't raise it to avoid breaking the main operation
            print(f"Warning: Error updating product saldo: {e}")

    # Implementar métodos restantes del repositorio...
    
    async def verificar_disponibilidad(
        self,
        producto_id: int,
        branch_id: int,
        cantidad_requerida: int
    ) -> bool:
        """Verifica si hay suficiente stock disponible"""
        stock = await self.get_by_producto_branch(producto_id, branch_id)
        return stock is not None and stock.cantidad >= cantidad_requerida
        
    async def existe_producto(self, producto_id: int) -> bool:
        """Verifica si existe el producto"""
        query = select(ProductoModel.id).where(ProductoModel.id == producto_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None
        
    async def existe_branch(self, branch_id: int) -> bool:
        """Verifica si existe la sucursal"""
        query = select(BranchModel.id).where(BranchModel.id == branch_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    # ========================
    # Consultas de disponibilidad
    # ========================

    async def get_productos_sin_stock(
        self,
        branch_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene productos sin stock (cantidad = 0)"""
        offset = (page - 1) * limit
        
        query = select(ProductoStockModel).options(
            joinedload(ProductoStockModel.producto),
            joinedload(ProductoStockModel.branch)
        ).where(ProductoStockModel.cantidad == 0)
        
        if branch_id:
            query = query.where(ProductoStockModel.branch_id == branch_id)
        
        # Query para contar total
        count_query = select(func.count(ProductoStockModel.id)).where(ProductoStockModel.cantidad == 0)
        if branch_id:
            count_query = count_query.where(ProductoStockModel.branch_id == branch_id)
        
        # Ejecutar queries
        result = await self.session.execute(query.offset(offset).limit(limit))
        count_result = await self.session.execute(count_query)
        
        items = result.scalars().all()
        total = count_result.scalar()
        
        return {
            'items': [self._model_to_entity(model) for model in items],
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        }

    async def get_productos_stock_bajo(
        self,
        branch_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene productos con stock por debajo del mínimo"""
        offset = (page - 1) * limit
        
        query = select(ProductoStockModel).options(
            joinedload(ProductoStockModel.producto),
            joinedload(ProductoStockModel.branch)
        ).where(
            and_(
                ProductoStockModel.stock_minimo.is_not(None),
                ProductoStockModel.cantidad < ProductoStockModel.stock_minimo
            )
        )
        
        if branch_id:
            query = query.where(ProductoStockModel.branch_id == branch_id)
        
        # Query para contar total
        count_query = select(func.count(ProductoStockModel.id)).where(
            and_(
                ProductoStockModel.stock_minimo.is_not(None),
                ProductoStockModel.cantidad < ProductoStockModel.stock_minimo
            )
        )
        if branch_id:
            count_query = count_query.where(ProductoStockModel.branch_id == branch_id)
        
        # Ejecutar queries
        result = await self.session.execute(query.offset(offset).limit(limit))
        count_result = await self.session.execute(count_query)
        
        items = result.scalars().all()
        total = count_result.scalar()
        
        return {
            'items': [self._model_to_entity(model) for model in items],
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        }

    async def get_productos_disponibles(
        self,
        branch_id: int,
        cantidad_minima: int = 1,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene productos disponibles en una sucursal"""
        offset = (page - 1) * limit
        
        query = select(ProductoStockModel).options(
            joinedload(ProductoStockModel.producto),
            joinedload(ProductoStockModel.branch)
        ).where(
            and_(
                ProductoStockModel.branch_id == branch_id,
                ProductoStockModel.cantidad >= cantidad_minima
            )
        )
        
        # Query para contar total
        count_query = select(func.count(ProductoStockModel.id)).where(
            and_(
                ProductoStockModel.branch_id == branch_id,
                ProductoStockModel.cantidad >= cantidad_minima
            )
        )
        
        # Ejecutar queries
        result = await self.session.execute(query.offset(offset).limit(limit))
        count_result = await self.session.execute(count_query)
        
        items = result.scalars().all()
        total = count_result.scalar()
        
        return {
            'items': [self._model_to_entity(model) for model in items],
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        }

    # ========================
    # Historial de movimientos
    # ========================

    async def get_movimientos_producto(
        self,
        producto_id: int,
        branch_id: Optional[int] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        page: int = 1,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Obtiene el historial de movimientos de un producto"""
        offset = (page - 1) * limit
        
        query = select(MovimientoStockModel).options(
            joinedload(MovimientoStockModel.producto),
            joinedload(MovimientoStockModel.branch)
        ).where(MovimientoStockModel.producto_id == producto_id)
        
        if branch_id:
            query = query.where(MovimientoStockModel.branch_id == branch_id)
        
        if fecha_desde:
            query = query.where(MovimientoStockModel.created_at >= fecha_desde)
        
        if fecha_hasta:
            query = query.where(MovimientoStockModel.created_at <= fecha_hasta)
        
        query = query.order_by(MovimientoStockModel.created_at.desc())
        
        # Query para contar total
        count_query = select(func.count(MovimientoStockModel.id)).where(
            MovimientoStockModel.producto_id == producto_id
        )
        if branch_id:
            count_query = count_query.where(MovimientoStockModel.branch_id == branch_id)
        if fecha_desde:
            count_query = count_query.where(MovimientoStockModel.created_at >= fecha_desde)
        if fecha_hasta:
            count_query = count_query.where(MovimientoStockModel.created_at <= fecha_hasta)
        
        # Ejecutar queries
        result = await self.session.execute(query.offset(offset).limit(limit))
        count_result = await self.session.execute(count_query)
        
        items = result.scalars().all()
        total = count_result.scalar()
        
        return {
            'items': [self._movimiento_model_to_entity(model) for model in items],
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        }

    async def get_movimientos_branch(
        self,
        branch_id: int,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        tipo_movimiento: Optional[str] = None,
        page: int = 1,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Obtiene el historial de movimientos de una sucursal"""
        offset = (page - 1) * limit
        
        query = select(MovimientoStockModel).options(
            joinedload(MovimientoStockModel.producto),
            joinedload(MovimientoStockModel.branch)
        ).where(MovimientoStockModel.branch_id == branch_id)
        
        if fecha_desde:
            query = query.where(MovimientoStockModel.created_at >= fecha_desde)
        
        if fecha_hasta:
            query = query.where(MovimientoStockModel.created_at <= fecha_hasta)
        
        if tipo_movimiento:
            query = query.where(MovimientoStockModel.tipo_movimiento == tipo_movimiento)
        
        query = query.order_by(MovimientoStockModel.created_at.desc())
        
        # Query para contar total
        count_query = select(func.count(MovimientoStockModel.id)).where(
            MovimientoStockModel.branch_id == branch_id
        )
        if fecha_desde:
            count_query = count_query.where(MovimientoStockModel.created_at >= fecha_desde)
        if fecha_hasta:
            count_query = count_query.where(MovimientoStockModel.created_at <= fecha_hasta)
        if tipo_movimiento:
            count_query = count_query.where(MovimientoStockModel.tipo_movimiento == tipo_movimiento)
        
        # Ejecutar queries
        result = await self.session.execute(query.offset(offset).limit(limit))
        count_result = await self.session.execute(count_query)
        
        items = result.scalars().all()
        total = count_result.scalar()
        
        return {
            'items': [self._movimiento_model_to_entity(model) for model in items],
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        }

    # ========================
    # Reportes y estadísticas
    # ========================

    async def get_resumen_stock_producto(self, producto_id: int) -> Dict[str, Any]:
        """Obtiene resumen de stock de un producto en todas las sucursales"""
        # Stock por sucursales
        stocks = await self.get_stock_by_producto(producto_id)
        
        # Estadísticas
        total_stock = sum(stock.cantidad for stock in stocks)
        sucursales_con_stock = len([s for s in stocks if s.cantidad > 0])
        sucursales_stock_bajo = len([
            s for s in stocks 
            if s.stock_minimo and s.cantidad < s.stock_minimo
        ])
        
        return {
            'producto_id': producto_id,
            'total_stock': total_stock,
            'total_sucursales': len(stocks),
            'sucursales_con_stock': sucursales_con_stock,
            'sucursales_stock_bajo': sucursales_stock_bajo,
            'detalle_sucursales': [
                {
                    'branch_id': stock.branch_id,
                    'cantidad': stock.cantidad,
                    'stock_minimo': stock.stock_minimo,
                    'stock_maximo': stock.stock_maximo,
                    'es_stock_bajo': stock.stock_minimo and stock.cantidad < stock.stock_minimo
                }
                for stock in stocks
            ]
        }

    async def get_resumen_stock_branch(self, branch_id: int) -> Dict[str, Any]:
        """Obtiene resumen de stock de una sucursal"""
        # Stock de la sucursal
        stocks = await self.get_stock_by_branch(branch_id)
        
        # Estadísticas
        total_productos = len(stocks)
        productos_sin_stock = len([s for s in stocks if s.cantidad == 0])
        productos_stock_bajo = len([
            s for s in stocks 
            if s.stock_minimo and s.cantidad < s.stock_minimo
        ])
        productos_disponibles = len([s for s in stocks if s.cantidad > 0])
        
        return {
            'branch_id': branch_id,
            'total_productos': total_productos,
            'productos_disponibles': productos_disponibles,
            'productos_sin_stock': productos_sin_stock,
            'productos_stock_bajo': productos_stock_bajo,
            'valor_inventario': await self.get_valor_inventario_branch(branch_id)
        }

    async def get_valor_inventario_branch(self, branch_id: int) -> Decimal:
        """Calcula el valor total del inventario en una sucursal"""
        # Query para calcular valor del inventario
        query = select(
            func.coalesce(
                func.sum(ProductoStockModel.cantidad * ProductoModel.precio_unitario),
                0
            )
        ).select_from(
            ProductoStockModel.join(ProductoModel)
        ).where(ProductoStockModel.branch_id == branch_id)
        
        result = await self.session.execute(query)
        valor = result.scalar() or 0
        
        return Decimal(str(valor))

    async def get_productos_mas_movidos(
        self,
        branch_id: Optional[int] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Obtiene los productos con más movimientos de stock"""
        # Construir query base
        query = select(
            MovimientoStockModel.producto_id,
            func.count(MovimientoStockModel.id).label('total_movimientos'),
            func.sum(MovimientoStockModel.cantidad).label('cantidad_total_movida')
        ).select_from(MovimientoStockModel)
        
        if branch_id:
            query = query.where(MovimientoStockModel.branch_id == branch_id)
        
        if fecha_desde:
            query = query.where(MovimientoStockModel.created_at >= fecha_desde)
        
        if fecha_hasta:
            query = query.where(MovimientoStockModel.created_at <= fecha_hasta)
        
        query = query.group_by(
            MovimientoStockModel.producto_id
        ).order_by(
            func.count(MovimientoStockModel.id).desc()
        ).limit(limit)
        
        result = await self.session.execute(query)
        movimientos_data = result.all()
        
        # Obtener detalles de productos
        productos_movidos = []
        for row in movimientos_data:
            producto_query = select(ProductoModel).where(ProductoModel.id == row.producto_id)
            producto_result = await self.session.execute(producto_query)
            producto = producto_result.scalar_one_or_none()
            
            if producto:
                productos_movidos.append({
                    'producto_id': row.producto_id,
                    'producto_nombre': producto.nombre,
                    'producto_codigo': producto.codigo,
                    'total_movimientos': row.total_movimientos,
                    'cantidad_total_movida': row.cantidad_total_movida
                })
        
        return productos_movidos

    # ========================
    # Validaciones de integridad
    # ========================

    async def validar_transferencia(
        self,
        producto_id: int,
        branch_origen_id: int,
        branch_destino_id: int,
        cantidad: int
    ) -> Dict[str, Any]:
        """Valida si una transferencia es posible"""
        errores = []
        warnings = []
        
        # Validar IDs
        if not await self.existe_producto(producto_id):
            errores.append(f"Producto {producto_id} no existe")
        
        if not await self.existe_branch(branch_origen_id):
            errores.append(f"Sucursal origen {branch_origen_id} no existe")
        
        if not await self.existe_branch(branch_destino_id):
            errores.append(f"Sucursal destino {branch_destino_id} no existe")
        
        # Validar cantidad
        if cantidad <= 0:
            errores.append("La cantidad debe ser positiva")
        
        # Validar sucursales diferentes
        if branch_origen_id == branch_destino_id:
            errores.append("Las sucursales origen y destino deben ser diferentes")
        
        # Validar disponibilidad si no hay errores críticos
        if not errores:
            stock_origen = await self.get_by_producto_branch(producto_id, branch_origen_id)
            if not stock_origen:
                errores.append("No existe stock en la sucursal origen")
            elif stock_origen.cantidad < cantidad:
                errores.append(
                    f"Stock insuficiente. Disponible: {stock_origen.cantidad}, Requerido: {cantidad}"
                )
            
            # Warning si queda por debajo del mínimo
            if stock_origen and stock_origen.stock_minimo:
                stock_resultante = stock_origen.cantidad - cantidad
                if stock_resultante < stock_origen.stock_minimo:
                    warnings.append(
                        f"La transferencia dejará el stock por debajo del mínimo "
                        f"({stock_resultante} < {stock_origen.stock_minimo})"
                    )
        
        return {
            'es_valida': len(errores) == 0,
            'errores': errores,
            'warnings': warnings
        }

    # Implementación de métodos de BaseRepository
    
    async def create(self, entity: ProductoStock) -> ProductoStock:
        """Crea un nuevo registro de stock"""
        return await self.create_or_update_stock(
            entity.producto_id,
            entity.branch_id,
            entity.cantidad,
            entity.stock_minimo,
            entity.stock_maximo,
            entity.created_by
        )
    
    async def get_by_id(self, stock_id: int) -> Optional[ProductoStock]:
        """Obtiene un registro de stock por ID"""
        query = select(ProductoStockModel).where(ProductoStockModel.id == stock_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._model_to_entity(model) if model else None
    
    async def update(self, entity: ProductoStock) -> ProductoStock:
        """Actualiza un registro de stock"""
        if not entity.id:
            raise ValidationException("ID es requerido para actualizar")
            
        query = select(ProductoStockModel).where(ProductoStockModel.id == entity.id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            raise NotFoundException(f"Stock con ID {entity.id} no encontrado")
        
        model.cantidad = entity.cantidad
        model.stock_minimo = entity.stock_minimo
        model.stock_maximo = entity.stock_maximo
        model.updated_at = func.now()
        model.updated_by = entity.updated_by
        
        await self.session.commit()
        await self.session.refresh(model)
        return self._model_to_entity(model)
    
    async def delete(self, stock_id: int) -> bool:
        """Elimina un registro de stock"""
        query = select(ProductoStockModel).where(ProductoStockModel.id == stock_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        
        if not model:
            return False
        
        await self.session.delete(model)
        await self.session.commit()
        return True
    
    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[ProductoStock]:
        """Obtiene todos los registros de stock"""
        query = select(ProductoStockModel).offset(skip).limit(limit)
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._model_to_entity(model) for model in models]

    # ========================
    # Métodos para Reportes de Inventario
    # ========================

    async def get_inventario_para_reporte(
        self,
        sucursal_id: Optional[int] = None,
        tipo_id: Optional[int] = None,
        clase_id: Optional[int] = None,
        stock_minimo: Optional[int] = None,
        stock_maximo: Optional[int] = None,
        solo_stock_bajo: bool = False,
        solo_sin_stock: bool = False,
        estado: Optional[bool] = None,
        busqueda: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Obtiene datos de inventario para reportes con filtros avanzados.

        Returns:
            Lista de diccionarios con información completa de productos y stock
        """
        # Importar modelos necesarios
        from app.infrastructure.orm.models import TipoCategoriaModel, ClaseCategoriaModel

        # Query base con joins
        query = select(
            ProductoStockModel,
            ProductoModel,
            BranchModel,
            TipoCategoriaModel.nombre.label('tipo_nombre'),
            ClaseCategoriaModel.nombre.label('clase_nombre')
        ).select_from(ProductoStockModel).join(
            ProductoModel, ProductoStockModel.producto_id == ProductoModel.id
        ).join(
            BranchModel, ProductoStockModel.branch_id == BranchModel.id
        ).join(
            TipoCategoriaModel, ProductoModel.tipo_id == TipoCategoriaModel.id_tipo
        ).join(
            ClaseCategoriaModel, ProductoModel.clase_id == ClaseCategoriaModel.id_clase
        )

        # Aplicar filtros
        if sucursal_id:
            query = query.where(ProductoStockModel.branch_id == sucursal_id)

        if tipo_id:
            query = query.where(ProductoModel.tipo_id == tipo_id)

        if clase_id:
            query = query.where(ProductoModel.clase_id == clase_id)

        if stock_minimo is not None:
            query = query.where(ProductoStockModel.cantidad >= stock_minimo)

        if stock_maximo is not None:
            query = query.where(ProductoStockModel.cantidad <= stock_maximo)

        if solo_stock_bajo:
            query = query.where(
                and_(
                    ProductoStockModel.stock_minimo.is_not(None),
                    ProductoStockModel.cantidad < ProductoStockModel.stock_minimo
                )
            )

        if solo_sin_stock:
            query = query.where(ProductoStockModel.cantidad == 0)

        if estado is not None:
            query = query.where(ProductoModel.is_status == estado)

        if busqueda:
            busqueda_pattern = f"%{busqueda}%"
            query = query.where(
                or_(
                    ProductoModel.codigo.ilike(busqueda_pattern),
                    ProductoModel.nombre.ilike(busqueda_pattern),
                    ProductoModel.marca.ilike(busqueda_pattern),
                    ProductoModel.modelo.ilike(busqueda_pattern)
                )
            )

        # Ordenar por nombre de producto
        query = query.order_by(ProductoModel.nombre)

        # Ejecutar query
        result = await self.session.execute(query)
        rows = result.all()

        # Construir respuesta
        inventario_data = []
        for row in rows:
            stock_model, producto_model, branch_model, tipo_nombre, clase_nombre = row

            # Determinar estado del stock
            estado_stock = "NORMAL"
            if stock_model.cantidad == 0:
                estado_stock = "SIN_STOCK"
            elif stock_model.stock_minimo and stock_model.cantidad < stock_model.stock_minimo:
                estado_stock = "BAJO"
            elif stock_model.stock_maximo and stock_model.cantidad > stock_model.stock_maximo:
                estado_stock = "EXCESO"

            # Calcular valor total
            valor_total = Decimal(str(producto_model.precio_unitario)) * Decimal(str(stock_model.cantidad))

            inventario_data.append({
                'producto_id': producto_model.id,
                'codigo': producto_model.codigo,
                'nombre': producto_model.nombre,
                'marca': producto_model.marca,
                'modelo': producto_model.modelo,
                'tipo_nombre': tipo_nombre,
                'clase_nombre': clase_nombre,
                'cantidad': stock_model.cantidad,
                'stock_minimo': stock_model.stock_minimo,
                'stock_maximo': stock_model.stock_maximo,
                'estado_stock': estado_stock,
                'precio_unitario': producto_model.precio_unitario,
                'valor_total': valor_total,
                'sucursal_id': branch_model.id,
                'sucursal_nombre': branch_model.name,
                'is_status': producto_model.is_status
            })

        return inventario_data