from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import select, delete, func, and_, desc
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

from app.domain.entities.carrito import Carrito, CarritoItem
from app.domain.repositories.carrito_repository import CarritoRepository
from app.infrastructure.orm.models import CarritoModel, CarritoItemModel, ProductoModel
from app.infrastructure.repositories.exceptions import (
    RepositoryException,
    EntityNotFoundException,
    ConflictException
)


class CarritoRepositoryImpl(CarritoRepository):
    """
    Implementación del repositorio de Carrito usando SQLAlchemy.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # ========================
    # Conversores Entity <-> Model
    # ========================

    def _model_to_entity(self, model: CarritoModel) -> Carrito:
        """Convierte un modelo ORM a entidad de dominio"""
        items = []
        if model.items:
            items = [self._item_model_to_entity(item_model) for item_model in model.items]

        return Carrito(
            id=model.id,
            cliente_id=model.cliente_id,
            items=items,
            subtotal=Decimal(str(model.subtotal)),
            impuestos=Decimal(str(model.impuestos)),
            descuentos=Decimal(str(model.descuentos)),
            total=Decimal(str(model.total)),
            created_at=model.created_at,
            updated_at=model.updated_at,
            expires_at=model.expires_at
        )

    def _item_model_to_entity(self, model: CarritoItemModel) -> CarritoItem:
        """Convierte un modelo ORM de item a entidad de dominio"""
        return CarritoItem(
            id=model.id,
            carrito_id=model.carrito_id,
            producto_id=model.producto_id,
            nombre_producto=model.nombre_producto,
            precio_unitario=Decimal(str(model.precio_unitario)),
            cantidad=model.cantidad,
            subtotal=Decimal(str(model.subtotal)),
            imagen_url=model.imagen_url,
            codigo_producto=model.codigo_producto,
            created_at=model.created_at,
            updated_at=model.updated_at
        )

    def _entity_to_model_data(self, entity: Carrito) -> Dict[str, Any]:
        """Convierte una entidad a diccionario para modelo ORM"""
        return {
            "cliente_id": entity.cliente_id,
            "subtotal": float(entity.subtotal),
            "impuestos": float(entity.impuestos),
            "descuentos": float(entity.descuentos),
            "total": float(entity.total),
            "expires_at": entity.expires_at
        }

    def _item_entity_to_model_data(self, entity: CarritoItem) -> Dict[str, Any]:
        """Convierte una entidad de item a diccionario para modelo ORM"""
        return {
            "carrito_id": entity.carrito_id,
            "producto_id": entity.producto_id,
            "nombre_producto": entity.nombre_producto,
            "codigo_producto": entity.codigo_producto,
            "precio_unitario": float(entity.precio_unitario),
            "imagen_url": entity.imagen_url,
            "cantidad": entity.cantidad,
            "subtotal": float(entity.subtotal)
        }

    # ========================
    # Operaciones básicas (BaseRepository)
    # ========================

    async def get_by_id(self, carrito_id: int) -> Optional[Carrito]:
        """Obtiene un carrito por ID"""
        try:
            result = await self.db.execute(
                select(CarritoModel)
                .options(selectinload(CarritoModel.items))
                .where(CarritoModel.id == carrito_id)
            )
            carrito_model = result.scalars().first()

            if not carrito_model:
                return None

            return self._model_to_entity(carrito_model)

        except Exception as e:
            raise RepositoryException(f"Error obteniendo carrito por ID: {str(e)}")

    async def create(self, entity: Carrito) -> Carrito:
        """Crea un nuevo carrito"""
        try:
            # Verificar que el cliente no tenga ya un carrito activo
            if await self.cliente_tiene_carrito_activo(entity.cliente_id):
                raise ConflictException(f"El cliente {entity.cliente_id} ya tiene un carrito activo")

            carrito_data = self._entity_to_model_data(entity)
            carrito_model = CarritoModel(**carrito_data)

            self.db.add(carrito_model)
            await self.db.flush()

            # Agregar items si los hay
            for item in entity.items:
                item.carrito_id = carrito_model.id
                item_data = self._item_entity_to_model_data(item)
                item_model = CarritoItemModel(**item_data)
                self.db.add(item_model)

            await self.db.commit()
            await self.db.refresh(carrito_model)

            # Recargar con items
            return await self.get_by_id(carrito_model.id)

        except ConflictException:
            await self.db.rollback()
            raise
        except Exception as e:
            await self.db.rollback()
            raise RepositoryException(f"Error creando carrito: {str(e)}")

    async def update(self, entity: Carrito) -> Carrito:
        """Actualiza un carrito existente"""
        try:
            if not entity.id:
                raise ValueError("El carrito debe tener un ID para actualizar")

            carrito_data = self._entity_to_model_data(entity)

            await self.db.execute(
                CarritoModel.__table__.update()
                .where(CarritoModel.id == entity.id)
                .values(**carrito_data)
            )

            await self.db.commit()
            return await self.get_by_id(entity.id)

        except Exception as e:
            await self.db.rollback()
            raise RepositoryException(f"Error actualizando carrito: {str(e)}")

    async def delete(self, carrito_id: int) -> bool:
        """Elimina un carrito y todos sus items"""
        try:
            # Eliminar items primero (por foreign key)
            await self.db.execute(
                delete(CarritoItemModel).where(CarritoItemModel.carrito_id == carrito_id)
            )

            # Eliminar carrito
            result = await self.db.execute(
                delete(CarritoModel).where(CarritoModel.id == carrito_id)
            )

            await self.db.commit()
            return result.rowcount > 0

        except Exception as e:
            await self.db.rollback()
            raise RepositoryException(f"Error eliminando carrito: {str(e)}")

    # ========================
    # Búsquedas específicas de carrito
    # ========================

    async def get_by_cliente_id(self, cliente_id: int) -> Optional[Carrito]:
        """Obtiene el carrito activo de un cliente específico"""
        try:
            result = await self.db.execute(
                select(CarritoModel)
                .options(selectinload(CarritoModel.items))
                .where(CarritoModel.cliente_id == cliente_id)
            )
            carrito_model = result.scalar_one_or_none()

            if not carrito_model:
                return None

            # Convertir a entidad (los items ya están cargados por selectinload)
            return self._model_to_entity(carrito_model)

        except Exception as e:
            raise RepositoryException(f"Error obteniendo carrito por cliente: {str(e)}")

    async def get_carrito_con_items(self, carrito_id: int) -> Optional[Carrito]:
        """Obtiene un carrito con todos sus items cargados"""
        # Es lo mismo que get_by_id en esta implementación
        return await self.get_by_id(carrito_id)

    # ========================
    # Gestión de items del carrito
    # ========================

    async def agregar_item(
        self,
        carrito_id: int,
        producto_id: int,
        cantidad: int,
        nombre_producto: str,
        precio_unitario: float,
        imagen_url: Optional[str] = None,
        codigo_producto: Optional[str] = None
    ) -> CarritoItem:
        """Agrega un item al carrito o actualiza cantidad si ya existe"""
        try:
            # Verificar si el item ya existe
            result = await self.db.execute(
                select(CarritoItemModel)
                .where(
                    and_(
                        CarritoItemModel.carrito_id == carrito_id,
                        CarritoItemModel.producto_id == producto_id
                    )
                )
            )
            item_existente = result.scalars().first()

            if item_existente:
                # Actualizar cantidad existente
                nueva_cantidad = item_existente.cantidad + cantidad
                nuevo_subtotal = Decimal(str(precio_unitario)) * nueva_cantidad

                await self.db.execute(
                    CarritoItemModel.__table__.update()
                    .where(CarritoItemModel.id == item_existente.id)
                    .values(
                        cantidad=nueva_cantidad,
                        subtotal=float(nuevo_subtotal)
                    )
                )

                item_actualizado = await self.db.get(CarritoItemModel, item_existente.id)
                await self._recalcular_totales_carrito(carrito_id)
                await self.db.commit()
                return self._item_model_to_entity(item_actualizado)

            else:
                # Crear nuevo item
                subtotal = Decimal(str(precio_unitario)) * cantidad

                item_data = {
                    "carrito_id": carrito_id,
                    "producto_id": producto_id,
                    "nombre_producto": nombre_producto,
                    "codigo_producto": codigo_producto,
                    "precio_unitario": precio_unitario,
                    "imagen_url": imagen_url,
                    "cantidad": cantidad,
                    "subtotal": float(subtotal)
                }

                item_model = CarritoItemModel(**item_data)
                self.db.add(item_model)
                await self.db.flush()

                await self._recalcular_totales_carrito(carrito_id)
                await self.db.commit()
                await self.db.refresh(item_model)
                return self._item_model_to_entity(item_model)

        except Exception as e:
            await self.db.rollback()
            raise RepositoryException(f"Error agregando item al carrito: {str(e)}")

    async def actualizar_cantidad_item(
        self,
        carrito_id: int,
        producto_id: int,
        nueva_cantidad: int
    ) -> bool:
        """Actualiza la cantidad de un item específico"""
        try:
            if nueva_cantidad <= 0:
                # Eliminar item si cantidad es 0 o menor
                return await self.remover_item(carrito_id, producto_id)

            # Buscar el item
            result = await self.db.execute(
                select(CarritoItemModel)
                .where(
                    and_(
                        CarritoItemModel.carrito_id == carrito_id,
                        CarritoItemModel.producto_id == producto_id
                    )
                )
            )
            item = result.scalars().first()

            if not item:
                return False

            # Actualizar cantidad y subtotal
            nuevo_subtotal = Decimal(str(item.precio_unitario)) * nueva_cantidad

            await self.db.execute(
                CarritoItemModel.__table__.update()
                .where(CarritoItemModel.id == item.id)
                .values(
                    cantidad=nueva_cantidad,
                    subtotal=float(nuevo_subtotal)
                )
            )

            await self._recalcular_totales_carrito(carrito_id)
            await self.db.commit()
            return True

        except Exception as e:
            await self.db.rollback()
            raise RepositoryException(f"Error actualizando cantidad de item: {str(e)}")

    async def remover_item(self, carrito_id: int, producto_id: int) -> bool:
        """Remueve un item específico del carrito"""
        try:
            result = await self.db.execute(
                delete(CarritoItemModel)
                .where(
                    and_(
                        CarritoItemModel.carrito_id == carrito_id,
                        CarritoItemModel.producto_id == producto_id
                    )
                )
            )

            if result.rowcount > 0:
                await self._recalcular_totales_carrito(carrito_id)
                await self.db.commit()
                return True

            return False

        except Exception as e:
            await self.db.rollback()
            raise RepositoryException(f"Error removiendo item del carrito: {str(e)}")

    async def limpiar_carrito(self, carrito_id: int) -> bool:
        """Elimina todos los items del carrito"""
        try:
            stmt = delete(CarritoItemModel).where(CarritoItemModel.carrito_id == carrito_id)
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.rowcount > 0
        except SQLAlchemyError as e:
            print(f"Error al limpiar items del carrito {carrito_id}: {e}")
            await self.db.rollback()
            return False

    async def _recalcular_totales_carrito(self, carrito_id: int) -> None:
        """Recalcula los totales del carrito basado en sus items"""
        # Calcular subtotal de todos los items
        result = await self.db.execute(
            select(func.sum(CarritoItemModel.subtotal))
            .where(CarritoItemModel.carrito_id == carrito_id)
        )
        subtotal = result.scalar() or 0

        # Por ahora sin impuestos ni descuentos
        impuestos = 0
        descuentos = 0
        total = subtotal + impuestos - descuentos

        # Actualizar carrito
        await self.db.execute(
            CarritoModel.__table__.update()
            .where(CarritoModel.id == carrito_id)
            .values(
                subtotal=subtotal,
                impuestos=impuestos,
                descuentos=descuentos,
                total=total
            )
        )

    # ========================
    # Validaciones y verificaciones
    # ========================

    async def cliente_tiene_carrito_activo(self, cliente_id: int) -> bool:
        """Verifica si un cliente ya tiene un carrito activo"""
        try:
            result = await self.db.execute(
                select(func.count(CarritoModel.id))
                .where(CarritoModel.cliente_id == cliente_id)
            )
            count = result.scalar()
            return count > 0

        except Exception as e:
            raise RepositoryException(f"Error verificando carrito activo: {str(e)}")

    async def item_existe_en_carrito(self, carrito_id: int, producto_id: int) -> bool:
        """Verifica si un producto ya existe en el carrito"""
        try:
            result = await self.db.execute(
                select(func.count(CarritoItemModel.id))
                .where(
                    and_(
                        CarritoItemModel.carrito_id == carrito_id,
                        CarritoItemModel.producto_id == producto_id
                    )
                )
            )
            count = result.scalar()
            return count > 0

        except Exception as e:
            raise RepositoryException(f"Error verificando item en carrito: {str(e)}")

    async def validar_producto_disponible(self, producto_id: int) -> bool:
        """Valida que el producto exista y esté activo"""
        try:
            result = await self.db.execute(
                select(func.count(ProductoModel.id))
                .where(
                    and_(
                        ProductoModel.id == producto_id,
                        ProductoModel.is_status == True
                    )
                )
            )
            count = result.scalar()
            return count > 0

        except Exception as e:
            raise RepositoryException(f"Error validando producto: {str(e)}")

    # ========================
    # Operaciones de limpieza y mantenimiento
    # ========================

    async def limpiar_carritos_expirados(self) -> int:
        """Elimina carritos que han expirado"""
        try:
            now = datetime.now()

            # Obtener IDs de carritos expirados
            result = await self.db.execute(
                select(CarritoModel.id)
                .where(
                    and_(
                        CarritoModel.expires_at.is_not(None),
                        CarritoModel.expires_at < now
                    )
                )
            )
            carrito_ids = [row[0] for row in result.fetchall()]

            if not carrito_ids:
                return 0

            # Eliminar items de carritos expirados
            await self.db.execute(
                delete(CarritoItemModel)
                .where(CarritoItemModel.carrito_id.in_(carrito_ids))
            )

            # Eliminar carritos expirados
            result = await self.db.execute(
                delete(CarritoModel)
                .where(CarritoModel.id.in_(carrito_ids))
            )

            await self.db.commit()
            return result.rowcount

        except Exception as e:
            await self.db.rollback()
            raise RepositoryException(f"Error limpiando carritos expirados: {str(e)}")

    async def get_carritos_por_expirar(self, horas: int = 24) -> List[Carrito]:
        """Obtiene carritos que van a expirar en las próximas X horas"""
        try:
            limite = datetime.now() + timedelta(hours=horas)

            result = await self.db.execute(
                select(CarritoModel)
                .options(selectinload(CarritoModel.items))
                .where(
                    and_(
                        CarritoModel.expires_at.is_not(None),
                        CarritoModel.expires_at <= limite,
                        CarritoModel.expires_at > datetime.now()
                    )
                )
            )
            carritos = result.scalars().all()

            return [self._model_to_entity(carrito) for carrito in carritos]

        except Exception as e:
            raise RepositoryException(f"Error obteniendo carritos por expirar: {str(e)}")

    # ========================
    # Conversión a venta
    # ========================

    async def convertir_a_venta(self, carrito_id: int) -> bool:
        """Marca el carrito como convertido a venta eliminándolo"""
        try:
            return await self.delete(carrito_id)

        except Exception as e:
            raise RepositoryException(f"Error convirtiendo carrito a venta: {str(e)}")

    # ========================
    # Estadísticas y reportes
    # ========================

    async def get_estadisticas_carritos(self) -> dict:
        """Obtiene estadísticas generales de carritos"""
        try:
            # Total de carritos activos
            result_carritos = await self.db.execute(
                select(func.count(CarritoModel.id))
            )
            total_carritos = result_carritos.scalar() or 0

            # Total de items en todos los carritos
            result_items = await self.db.execute(
                select(func.sum(CarritoItemModel.cantidad))
            )
            total_items = result_items.scalar() or 0

            # Valor promedio de carritos
            result_promedio = await self.db.execute(
                select(func.avg(CarritoModel.total))
            )
            valor_promedio = result_promedio.scalar() or 0

            # Valor total de todos los carritos
            result_total = await self.db.execute(
                select(func.sum(CarritoModel.total))
            )
            valor_total = result_total.scalar() or 0

            return {
                "total_carritos_activos": total_carritos,
                "total_items": total_items,
                "valor_promedio": float(valor_promedio),
                "valor_total": float(valor_total)
            }

        except Exception as e:
            raise RepositoryException(f"Error obteniendo estadísticas: {str(e)}")

    async def get_productos_mas_agregados(self, limite: int = 10) -> List[dict]:
        """Obtiene los productos que más se agregan a carritos"""
        try:
            result = await self.db.execute(
                select(
                    CarritoItemModel.producto_id,
                    CarritoItemModel.nombre_producto,
                    func.count(CarritoItemModel.id).label('veces_agregado'),
                    func.sum(CarritoItemModel.cantidad).label('cantidad_total')
                )
                .group_by(CarritoItemModel.producto_id, CarritoItemModel.nombre_producto)
                .order_by(desc('veces_agregado'))
                .limit(limite)
            )

            productos = []
            for row in result.fetchall():
                productos.append({
                    "producto_id": row.producto_id,
                    "nombre_producto": row.nombre_producto,
                    "veces_agregado": row.veces_agregado,
                    "cantidad_total": row.cantidad_total
                })

            return productos

        except Exception as e:
            raise RepositoryException(f"Error obteniendo productos más agregados: {str(e)}")

    # ========================
    # Métodos heredados de BaseRepository
    # ========================

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Carrito]:
        """
        Obtiene todos los carritos con paginación.
        Principalmente para uso administrativo.
        """
        try:
            query = (
                select(CarritoModel)
                .options(selectinload(CarritoModel.items))
                .offset(skip)
                .limit(limit)
                .order_by(desc(CarritoModel.updated_at))
            )

            result = await self.db.execute(query)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            raise RepositoryException(f"Error obteniendo todos los carritos: {str(e)}")