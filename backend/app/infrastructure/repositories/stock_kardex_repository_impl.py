from typing import Optional, Dict, Any, List
from datetime import datetime, date
import math

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.movimiento_inventario import TipoMovimientoInventario
from app.infrastructure.orm.models import (
    MovimientoInventarioModel,
    ProductoModel,
    BranchModel
)


class StockKardexRepositoryImpl:
    """
    Implementación del repositorio de kardex usando MovimientoInventarioModel.

    Esta implementación usa la tabla movimientos_inventario donde
    se registran todos los movimientos de inventario del sistema.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_kardex_producto(
        self,
        producto_id: int,
        bodega_id: Optional[int] = None,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        tipos: Optional[List[TipoMovimientoInventario]] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """Obtiene el kardex completo de un producto desde movimientos_inventario"""

        # Construir query base
        query = select(MovimientoInventarioModel).where(
            MovimientoInventarioModel.producto_id == producto_id
        )

        # Aplicar filtros
        if bodega_id:
            # Filtrar por bodega origen o destino
            query = query.where(
                (MovimientoInventarioModel.bodega_origen_id == bodega_id) |
                (MovimientoInventarioModel.bodega_destino_id == bodega_id)
            )

        if fecha_desde:
            query = query.where(MovimientoInventarioModel.fecha >= fecha_desde)

        if fecha_hasta:
            query = query.where(MovimientoInventarioModel.fecha <= fecha_hasta)

        if tipos:
            # Filtrar por tipos de movimiento
            query = query.where(MovimientoInventarioModel.tipo.in_(tipos))

        # Contar total de registros
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        # Aplicar paginación y ordenamiento
        query = query.order_by(MovimientoInventarioModel.fecha.asc(), MovimientoInventarioModel.created_at.asc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        # Ejecutar query
        result = await self.session.execute(query)
        movimientos = result.scalars().all()

        # Obtener información del producto
        producto_query = select(ProductoModel).where(ProductoModel.id == producto_id)
        producto_result = await self.session.execute(producto_query)
        producto = producto_result.scalar_one_or_none()

        # Calcular totales y saldo corrido
        entradas = 0
        salidas = 0
        ajustes = 0
        saldo_corrido = 0

        # Formatear items
        items = []
        for mov in movimientos:
            # MovimientoInventarioModel tiene cantidad_in y cantidad_out separados
            cantidad_in = mov.cantidad_in
            cantidad_out = mov.cantidad_out

            tipo_str = mov.tipo.value if hasattr(mov.tipo, 'value') else str(mov.tipo)

            # Sumar a los totales según el tipo
            if tipo_str in ['ENTRADA', 'COMPRA']:
                entradas += cantidad_in
            elif tipo_str in ['SALIDA', 'VENTA']:
                salidas += cantidad_out
            elif tipo_str == 'AJUSTE':
                # Para ajustes, sumar in y out
                ajustes += cantidad_in - cantidad_out
            elif tipo_str == 'TRANSFERENCIA':
                # Las transferencias tienen tanto in como out dependiendo de la bodega
                entradas += cantidad_in
                salidas += cantidad_out

            # Calcular saldo corrido
            saldo_corrido += cantidad_in - cantidad_out

            # Obtener nombre de bodega
            bodega_nombre = "-"
            if mov.bodega_origen_id:
                bodega_nombre = f"Bodega {mov.bodega_origen_id}"
            elif mov.bodega_destino_id:
                bodega_nombre = f"Bodega {mov.bodega_destino_id}"

            # Calcular valor total (no existe como campo, hay que calcularlo)
            cantidad_efectiva = cantidad_in if cantidad_in > 0 else cantidad_out
            valor_total = float(mov.costo_unitario * cantidad_efectiva) if mov.costo_unitario else 0.0

            item = {
                "fecha": mov.fecha.strftime("%Y-%m-%d") if mov.fecha else mov.created_at.strftime("%Y-%m-%d"),
                "tipo": tipo_str,
                "doc_tipo": mov.doc_tipo or "MOVIMIENTO",
                "doc_ref": mov.doc_ref or "",
                "bodega": bodega_nombre,
                "in": cantidad_in,
                "out": cantidad_out,
                "saldo": saldo_corrido,
                "costo_unitario": float(mov.costo_unitario) if mov.costo_unitario else 0.0,
                "valor_total": valor_total,
                "observaciones": mov.observaciones or ""
            }
            items.append(item)

        # Calcular paginación
        pages = math.ceil(total / page_size) if total > 0 else 1
        has_next = page < pages
        has_prev = page > 1

        # Calcular saldo inicial y final
        saldo_inicial = items[0]["saldo"] - items[0]["in"] + items[0]["out"] if items else 0
        saldo_final = items[-1]["saldo"] if items else 0

        return {
            "items": items,
            "totales": {
                "entradas": entradas,
                "salidas": salidas,
                "ajustes": ajustes,
                "saldo_inicial": saldo_inicial,
                "saldo_final": saldo_final
            },
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "pages": pages,
                "has_next": has_next,
                "has_prev": has_prev
            },
            "filtros": {
                "bodega_id": bodega_id,
                "fecha_desde": fecha_desde.strftime("%Y-%m-%d") if fecha_desde else None,
                "fecha_hasta": fecha_hasta.strftime("%Y-%m-%d") if fecha_hasta else None,
                "tipos": [tipo.value for tipo in tipos] if tipos else None
            },
            "producto": {
                "id": producto.id,
                "codigo": producto.codigo,
                "nombre": producto.nombre,
                "marca": producto.marca or "",
                "modelo": producto.modelo or "",
                "stock_actual": producto.saldo or 0
            } if producto else None
        }