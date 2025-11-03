#!/usr/bin/env python3
"""
Script para reprocesar compras y registrar movimientos en kardex.

Este script busca compras que:
- Están en estado VALIDADO o AUTORIZADO
- NO tienen procesado_inventario = True
- Tienen detalles asociados

Y registra los movimientos faltantes en movimientos_inventario (kardex).

IMPORTANTE: Este script NO duplicará movimientos porque verifica
            que procesado_inventario sea False antes de procesar.

Uso:
    python reprocesar_compras_kardex.py [--dry-run] [--compra-id ID]

Opciones:
    --dry-run       Muestra qué se haría sin ejecutar cambios
    --compra-id ID  Procesa solo una compra específica
"""

import asyncio
import sys
import argparse
from datetime import datetime
from decimal import Decimal
from typing import List, Dict, Any

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.future import select
from sqlalchemy import and_, update

# Importar modelos
sys.path.insert(0, '.')
from app.infrastructure.orm.models import (
    CompraModel,
    DetalleCompraModel,
    MovimientoInventarioModel,
    MovimientoStockModel,
    ProductoStockModel,
    EstadoCompraEnum,
    TipoMovimientoInventarioEnum
)
from app.core.config import settings


class CompraKardexProcessor:
    """Procesador de compras para registrar en kardex"""

    def __init__(self, session: AsyncSession, dry_run: bool = False):
        self.session = session
        self.dry_run = dry_run
        self.stats = {
            'compras_encontradas': 0,
            'compras_procesadas': 0,
            'movimientos_creados': 0,
            'errores': 0
        }

    async def find_compras_sin_procesar(self, compra_id: int = None) -> List[CompraModel]:
        """Encuentra compras que no han sido procesadas en inventario"""

        query = select(CompraModel).where(
            and_(
                CompraModel.procesado_inventario == False,
                CompraModel.estado.in_([
                    EstadoCompraEnum.VALIDADO,
                    EstadoCompraEnum.AUTORIZADO,
                    EstadoCompraEnum.RECIBIDO,
                    EstadoCompraEnum.CERRADO
                ])
            )
        )

        if compra_id:
            query = query.where(CompraModel.id == compra_id)

        result = await self.session.execute(query)
        compras = result.scalars().all()

        self.stats['compras_encontradas'] = len(compras)
        return compras

    async def get_detalles_compra(self, compra_id: int) -> List[DetalleCompraModel]:
        """Obtiene los detalles de una compra"""
        query = select(DetalleCompraModel).where(
            DetalleCompraModel.compra_id == compra_id
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_or_create_producto_stock(
        self,
        producto_id: int,
        branch_id: int,
        created_by: int
    ) -> tuple[int, int]:
        """
        Obtiene el stock actual de un producto en una sucursal.
        Si no existe, lo crea con cantidad 0.

        Returns:
            tuple: (stock_actual, stock_id)
        """
        query = select(ProductoStockModel).where(
            and_(
                ProductoStockModel.producto_id == producto_id,
                ProductoStockModel.branch_id == branch_id
            )
        )
        result = await self.session.execute(query)
        producto_stock = result.scalar_one_or_none()

        if producto_stock is None:
            # Crear registro de stock
            if not self.dry_run:
                producto_stock = ProductoStockModel(
                    producto_id=producto_id,
                    branch_id=branch_id,
                    cantidad=0,
                    created_at=datetime.now(),
                    created_by=created_by
                )
                self.session.add(producto_stock)
                await self.session.flush()
            return 0, None

        return producto_stock.cantidad, producto_stock.id

    async def sincronizar_stock_total(self, producto_id: int, updated_by: int):
        """Sincroniza el stock total del producto sumando todas las sucursales"""
        from app.infrastructure.orm.models import ProductoModel

        query = select(ProductoStockModel).where(
            ProductoStockModel.producto_id == producto_id
        )
        result = await self.session.execute(query)
        stocks = result.scalars().all()

        total_stock = sum(s.cantidad for s in stocks)

        if not self.dry_run:
            stmt = update(ProductoModel).where(
                ProductoModel.id == producto_id
            ).values(
                saldo=total_stock,
                updated_at=datetime.now(),
                updated_by=updated_by
            )
            await self.session.execute(stmt)

    async def process_compra(self, compra: CompraModel) -> Dict[str, Any]:
        """Procesa una compra individual"""
        resultado = {
            'compra_id': compra.id,
            'numero_compra': compra.numero_compra,
            'success': False,
            'movimientos_creados': 0,
            'error': None
        }

        try:
            # Obtener detalles
            detalles = await self.get_detalles_compra(compra.id)

            if not detalles:
                resultado['error'] = "Compra sin detalles"
                self.stats['errores'] += 1
                return resultado

            print(f"\n{'[DRY-RUN] ' if self.dry_run else ''}Procesando compra #{compra.numero_compra} (ID: {compra.id})")
            print(f"  Estado: {compra.estado.value}")
            print(f"  Sucursal ID: {compra.sucursal_id}")
            print(f"  Detalles: {len(detalles)} productos")

            # Procesar cada detalle
            for detalle in detalles:
                # Obtener stock actual
                stock_actual, _ = await self.get_or_create_producto_stock(
                    producto_id=detalle.producto_id,
                    branch_id=compra.sucursal_id,
                    created_by=compra.comprador_id
                )

                cantidad_entrada = int(detalle.cantidad)
                nuevo_stock = stock_actual + cantidad_entrada

                print(f"    Producto ID {detalle.producto_id}: {cantidad_entrada} unidades")
                print(f"      Stock anterior: {stock_actual} → Nuevo stock: {nuevo_stock}")
                print(f"      Costo unitario: Q{detalle.costo_unitario}")

                if not self.dry_run:
                    # Actualizar stock en producto_stock
                    stmt_update_stock = update(ProductoStockModel).where(
                        and_(
                            ProductoStockModel.producto_id == detalle.producto_id,
                            ProductoStockModel.branch_id == compra.sucursal_id
                        )
                    ).values(
                        cantidad=nuevo_stock,
                        updated_at=datetime.now(),
                        updated_by=compra.comprador_id
                    )
                    await self.session.execute(stmt_update_stock)

                    # Sincronizar stock total
                    await self.sincronizar_stock_total(
                        detalle.producto_id,
                        compra.comprador_id
                    )

                    # Crear movimiento en movimientos_stock
                    movimiento_stock = MovimientoStockModel(
                        producto_id=detalle.producto_id,
                        branch_id=compra.sucursal_id,
                        tipo_movimiento='ENTRADA',
                        cantidad=cantidad_entrada,
                        cantidad_anterior=stock_actual,
                        cantidad_nueva=nuevo_stock,
                        motivo='Compra validada (reprocesada)',
                        referencia=f"COMPRA-{compra.numero_compra}",
                        observaciones=f"Entrada por compra #{compra.numero_compra} (reprocesada)",
                        created_at=datetime.now(),
                        created_by=compra.comprador_id
                    )
                    self.session.add(movimiento_stock)

                    # Crear movimiento en KARDEX (movimientos_inventario)
                    movimiento_kardex = MovimientoInventarioModel(
                        producto_id=detalle.producto_id,
                        fecha=compra.fecha_compra or datetime.now(),
                        tipo=TipoMovimientoInventarioEnum.COMPRA,
                        doc_tipo='COMPRA',
                        doc_ref=compra.numero_compra,
                        bodega_destino_id=compra.sucursal_id,
                        cantidad_in=cantidad_entrada,
                        cantidad_out=0,
                        costo_unitario=detalle.costo_unitario,
                        saldo_anterior=stock_actual,
                        saldo_nuevo=nuevo_stock,
                        usuario_id=compra.comprador_id,
                        observaciones=f"Entrada por compra #{compra.numero_compra} (reprocesada)",
                        created_at=datetime.now(),
                        created_by=compra.comprador_id
                    )
                    self.session.add(movimiento_kardex)

                resultado['movimientos_creados'] += 1
                self.stats['movimientos_creados'] += 1

            if not self.dry_run:
                # Marcar compra como procesada
                stmt_update_compra = update(CompraModel).where(
                    CompraModel.id == compra.id
                ).values(
                    procesado_inventario=True,
                    updated_at=datetime.now()
                )
                await self.session.execute(stmt_update_compra)

            resultado['success'] = True
            self.stats['compras_procesadas'] += 1

            print(f"  ✓ {'[DRY-RUN] ' if self.dry_run else ''}Compra procesada exitosamente")

        except Exception as e:
            resultado['error'] = str(e)
            self.stats['errores'] += 1
            print(f"  ✗ Error: {e}")

        return resultado

    async def process_all(self, compra_id: int = None):
        """Procesa todas las compras pendientes"""
        print("=" * 80)
        print("REPROCESAMIENTO DE COMPRAS PARA KARDEX")
        print("=" * 80)

        if self.dry_run:
            print("\n⚠️  MODO DRY-RUN: No se realizarán cambios en la base de datos\n")

        # Buscar compras
        print("\nBuscando compras sin procesar...")
        compras = await self.find_compras_sin_procesar(compra_id)

        if not compras:
            print("\n✓ No hay compras pendientes de procesar")
            return

        print(f"\n✓ Encontradas {len(compras)} compra(s) para procesar\n")

        # Procesar cada compra
        for compra in compras:
            resultado = await self.process_compra(compra)

        # Commit si no es dry-run
        if not self.dry_run:
            await self.session.commit()
            print("\n✓ Cambios guardados en la base de datos")
        else:
            print("\n⚠️  DRY-RUN: Ningún cambio fue guardado")

        # Mostrar resumen
        print("\n" + "=" * 80)
        print("RESUMEN")
        print("=" * 80)
        print(f"Compras encontradas:   {self.stats['compras_encontradas']}")
        print(f"Compras procesadas:    {self.stats['compras_procesadas']}")
        print(f"Movimientos creados:   {self.stats['movimientos_creados']}")
        print(f"Errores:               {self.stats['errores']}")
        print("=" * 80)


async def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Reprocesa compras para registrar movimientos en kardex'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Muestra qué se haría sin ejecutar cambios'
    )
    parser.add_argument(
        '--compra-id',
        type=int,
        help='Procesa solo una compra específica por ID'
    )

    args = parser.parse_args()

    # Crear engine y session
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with async_session() as session:
        try:
            processor = CompraKardexProcessor(session, dry_run=args.dry_run)
            await processor.process_all(compra_id=args.compra_id)
        except KeyboardInterrupt:
            print("\n\n⚠️  Proceso interrumpido por el usuario")
            await session.rollback()
        except Exception as e:
            print(f"\n\n✗ Error fatal: {e}")
            await session.rollback()
            import traceback
            traceback.print_exc()
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
