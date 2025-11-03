import logging
from datetime import datetime
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, and_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload

from app.domain.entities.producto_umbral_stock import ProductoUmbralStock
from app.domain.repositories.producto_umbral_stock_repository import ProductoUmbralStockRepository
from app.infrastructure.orm.models import ProductoUmbralStockModel, ProductoModel

logger = logging.getLogger(__name__)


class ProductoUmbralStockRepositoryImpl(ProductoUmbralStockRepository):
    """Implementación del repositorio de umbrales de stock usando SQLAlchemy async"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, umbral: ProductoUmbralStock) -> ProductoUmbralStock:
        """Crear un nuevo umbral de stock para un producto"""
        try:
            umbral_model = ProductoUmbralStockModel(
                producto_id=umbral.producto_id,
                umbral_minimo=umbral.umbral_minimo,
                umbral_critico=umbral.umbral_critico,
                notificar_al_llegar=umbral.notificar_al_llegar,
                activo=umbral.activo
            )

            self.session.add(umbral_model)
            await self.session.flush()
            await self.session.refresh(umbral_model)

            logger.info(
                f"Umbral de stock creado: producto_id={umbral.producto_id}, "
                f"umbral_minimo={umbral.umbral_minimo}, umbral_critico={umbral.umbral_critico}"
            )

            return self._model_to_entity(umbral_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al crear umbral de stock: {e}")
            raise

    async def get_by_id(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """Obtener un umbral por su ID"""
        try:
            stmt = select(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.id == umbral_id
            )
            result = await self.session.execute(stmt)
            umbral_model = result.scalar_one_or_none()

            if umbral_model is None:
                return None

            return self._model_to_entity(umbral_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener umbral {umbral_id}: {e}")
            raise

    async def get_by_producto(self, producto_id: int) -> Optional[ProductoUmbralStock]:
        """Obtener el umbral configurado para un producto específico"""
        try:
            stmt = select(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.producto_id == producto_id
            )
            result = await self.session.execute(stmt)
            umbral_model = result.scalar_one_or_none()

            if umbral_model is None:
                return None

            return self._model_to_entity(umbral_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener umbral del producto {producto_id}: {e}")
            raise

    async def get_all(self) -> List[ProductoUmbralStock]:
        """Obtener todos los umbrales de stock (activos e inactivos)"""
        try:
            stmt = select(ProductoUmbralStockModel).order_by(
                ProductoUmbralStockModel.created_at.desc()
            )

            result = await self.session.execute(stmt)
            umbral_models = result.scalars().all()

            return [self._model_to_entity(model) for model in umbral_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener todos los umbrales: {e}")
            raise

    async def get_all_activos(self) -> List[ProductoUmbralStock]:
        """Obtener todos los umbrales de stock activos"""
        try:
            stmt = select(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.activo == True
            ).order_by(ProductoUmbralStockModel.created_at.desc())

            result = await self.session.execute(stmt)
            umbral_models = result.scalars().all()

            return [self._model_to_entity(model) for model in umbral_models]

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener umbrales activos: {e}")
            raise

    async def update(self, umbral: ProductoUmbralStock) -> ProductoUmbralStock:
        """Actualizar un umbral de stock existente"""
        try:
            stmt = select(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.id == umbral.id
            )
            result = await self.session.execute(stmt)
            umbral_model = result.scalar_one_or_none()

            if umbral_model is None:
                raise ValueError(f"Umbral {umbral.id} no encontrado")

            # Actualizar campos
            umbral_model.umbral_minimo = umbral.umbral_minimo
            umbral_model.umbral_critico = umbral.umbral_critico
            umbral_model.notificar_al_llegar = umbral.notificar_al_llegar
            umbral_model.activo = umbral.activo

            if umbral.ultima_notificacion is not None:
                umbral_model.ultima_notificacion = umbral.ultima_notificacion

            await self.session.flush()
            await self.session.refresh(umbral_model)

            logger.info(f"Umbral {umbral.id} actualizado")
            return self._model_to_entity(umbral_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al actualizar umbral {umbral.id}: {e}")
            raise

    async def delete(self, umbral_id: int) -> bool:
        """Eliminar un umbral de stock"""
        try:
            stmt = delete(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.id == umbral_id
            )

            result = await self.session.execute(stmt)
            deleted = result.rowcount > 0

            if deleted:
                logger.info(f"Umbral {umbral_id} eliminado")
            else:
                logger.warning(f"Umbral {umbral_id} no encontrado para eliminar")

            return deleted

        except SQLAlchemyError as e:
            logger.error(f"Error al eliminar umbral {umbral_id}: {e}")
            raise

    async def activar(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """Activar el monitoreo de un umbral"""
        try:
            stmt = select(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.id == umbral_id
            )
            result = await self.session.execute(stmt)
            umbral_model = result.scalar_one_or_none()

            if umbral_model is None:
                return None

            umbral_model.activo = True

            await self.session.flush()
            await self.session.refresh(umbral_model)

            logger.info(f"Umbral {umbral_id} activado")
            return self._model_to_entity(umbral_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al activar umbral {umbral_id}: {e}")
            raise

    async def desactivar(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """Desactivar el monitoreo de un umbral"""
        try:
            stmt = select(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.id == umbral_id
            )
            result = await self.session.execute(stmt)
            umbral_model = result.scalar_one_or_none()

            if umbral_model is None:
                return None

            umbral_model.activo = False

            await self.session.flush()
            await self.session.refresh(umbral_model)

            logger.info(f"Umbral {umbral_id} desactivado")
            return self._model_to_entity(umbral_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al desactivar umbral {umbral_id}: {e}")
            raise

    async def actualizar_fecha_notificacion(self, umbral_id: int) -> Optional[ProductoUmbralStock]:
        """Actualizar la fecha de última notificación de un umbral"""
        try:
            stmt = select(ProductoUmbralStockModel).where(
                ProductoUmbralStockModel.id == umbral_id
            )
            result = await self.session.execute(stmt)
            umbral_model = result.scalar_one_or_none()

            if umbral_model is None:
                return None

            umbral_model.ultima_notificacion = datetime.now()

            await self.session.flush()
            await self.session.refresh(umbral_model)

            logger.info(f"Fecha de última notificación actualizada para umbral {umbral_id}")
            return self._model_to_entity(umbral_model)

        except SQLAlchemyError as e:
            logger.error(f"Error al actualizar fecha de notificación del umbral {umbral_id}: {e}")
            raise

    async def get_productos_con_stock_bajo(self) -> List[tuple]:
        """
        Obtener productos que tienen stock por debajo del umbral mínimo
        pero por encima del umbral crítico.
        """
        try:
            stmt = (
                select(
                    ProductoModel.id,
                    ProductoModel.nombre,
                    ProductoModel.saldo,
                    ProductoUmbralStockModel.umbral_minimo,
                    ProductoUmbralStockModel.umbral_critico
                )
                .join(
                    ProductoUmbralStockModel,
                    ProductoModel.id == ProductoUmbralStockModel.producto_id
                )
                .where(
                    and_(
                        ProductoUmbralStockModel.activo == True,
                        ProductoModel.saldo <= ProductoUmbralStockModel.umbral_minimo,
                        ProductoModel.saldo > ProductoUmbralStockModel.umbral_critico
                    )
                )
            )

            result = await self.session.execute(stmt)
            productos = result.all()

            logger.info(f"Se encontraron {len(productos)} productos con stock bajo")
            return productos

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener productos con stock bajo: {e}")
            raise

    async def get_productos_con_stock_critico(self) -> List[tuple]:
        """
        Obtener productos que tienen stock por debajo o igual al umbral crítico.
        """
        try:
            stmt = (
                select(
                    ProductoModel.id,
                    ProductoModel.nombre,
                    ProductoModel.saldo,
                    ProductoUmbralStockModel.umbral_minimo,
                    ProductoUmbralStockModel.umbral_critico
                )
                .join(
                    ProductoUmbralStockModel,
                    ProductoModel.id == ProductoUmbralStockModel.producto_id
                )
                .where(
                    and_(
                        ProductoUmbralStockModel.activo == True,
                        ProductoModel.saldo <= ProductoUmbralStockModel.umbral_critico
                    )
                )
            )

            result = await self.session.execute(stmt)
            productos = result.all()

            logger.info(f"Se encontraron {len(productos)} productos con stock crítico")
            return productos

        except SQLAlchemyError as e:
            logger.error(f"Error al obtener productos con stock crítico: {e}")
            raise

    def _model_to_entity(self, model: ProductoUmbralStockModel) -> ProductoUmbralStock:
        """Convertir modelo SQLAlchemy a entidad de dominio"""
        return ProductoUmbralStock(
            id=model.id,
            producto_id=model.producto_id,
            umbral_minimo=model.umbral_minimo,
            umbral_critico=model.umbral_critico,
            notificar_al_llegar=model.notificar_al_llegar,
            ultima_notificacion=model.ultima_notificacion,
            activo=model.activo,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
