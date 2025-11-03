#!/usr/bin/env python3
"""
Script para reprocesar ventas y registrar movimientos en kardex.

Este script busca ventas que:
- Están en estado VALIDADO
- Tienen procesado_inventario = True (ya fueron procesadas en stock)
- NO tienen movimientos en movimientos_inventario (kardex)

Y registra los movimientos faltantes en movimientos_inventario (kardex).

IMPORTANTE: Este script NO duplicará movimientos porque verifica
            que no existan movimientos con doc_tipo='VENTA' y el mismo doc_ref.

Uso:
    python reprocesar_ventas_kardex.py [--dry-run] [--venta-id ID]

Opciones:
    --dry-run      Muestra qué se haría sin ejecutar cambios
    --venta-id ID  Procesa solo una venta específica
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
from sqlalchemy import and_, func

# Importar modelos
sys.path.insert(0, '.')
from app.infrastructure.orm.models import (
    VentaModel,
    DetalleVentaModel,
    MovimientoInventarioModel,
    ProductoStockModel,
    EstadoVentaEnum,
    TipoMovimientoInventarioEnum
)
from app.core.config import settings


class VentaKardexProcessor:
    """Procesador de ventas para registrar en kardex"""

    def __init__(self, session: AsyncSession, dry_run: bool = False):
        self.session = session
        self.dry_run = dry_run
        self.stats = {
            'ventas_encontradas': 0,
            'ventas_procesadas': 0,
            'movimientos_creados': 0,
            'ventas_saltadas': 0,
            'errores': 0
        }

    async def find_ventas_sin_kardex(self, venta_id: int = None) -> List[VentaModel]:
        """Encuentra ventas procesadas que no tienen movimientos en kardex"""

        # Buscar ventas procesadas en inventario
        query = select(VentaModel).where(
            and_(
                VentaModel.procesado_inventario == True,
                VentaModel.estado == EstadoVentaEnum.VALIDADO
            )
        )

        if venta_id:
            query = query.where(VentaModel.id == venta_id)

        result = await self.session.execute(query)
        ventas = result.scalars().all()

        # Filtrar las que NO tienen movimientos en kardex
        ventas_sin_kardex = []
        for venta in ventas:
            # Verificar si existe movimiento en kardex para esta venta
            check_query = select(func.count(MovimientoInventarioModel.id)).where(
                and_(
                    MovimientoInventarioModel.doc_tipo == 'VENTA',
                    MovimientoInventarioModel.doc_ref == venta.numero_venta
                )
            )
            count_result = await self.session.execute(check_query)
            count = count_result.scalar()

            if count == 0:
                ventas_sin_kardex.append(venta)

        self.stats['ventas_encontradas'] = len(ventas_sin_kardex)
        return ventas_sin_kardex

    async def get_detalles_venta(self, venta_id: int) -> List[DetalleVentaModel]:
        """Obtiene los detalles de una venta"""
        query = select(DetalleVentaModel).where(
            DetalleVentaModel.venta_id == venta_id
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_stock_actual(self, producto_id: int, branch_id: int) -> int:
        """Obtiene el stock actual de un producto en una sucursal"""
        query = select(ProductoStockModel.cantidad).where(
            and_(
                ProductoStockModel.producto_id == producto_id,
                ProductoStockModel.branch_id == branch_id
            )
        )
        result = await self.session.execute(query)
        stock = result.scalar()
        return stock if stock is not None else 0

    async def process_venta(self, venta: VentaModel) -> Dict[str, Any]:
        """Procesa una venta individual"""
        resultado = {
            'venta_id': venta.id,
            'numero_venta': venta.numero_venta,
            'success': False,
            'movimientos_creados': 0,
            'error': None
        }

        try:
            # Obtener detalles
            detalles = await self.get_detalles_venta(venta.id)

            if not detalles:
                resultado['error'] = "Venta sin detalles"
                self.stats['errores'] += 1
                return resultado

            print(f"\n{'[DRY-RUN] ' if self.dry_run else ''}Procesando venta #{venta.numero_venta} (ID: {venta.id})")
            print(f"  Estado: {venta.estado.value}")
            print(f"  Sucursal ID: {venta.sucursal_id}")
            print(f"  Detalles: {len(detalles)} productos")

            # Procesar cada detalle
            for detalle in detalles:
                # Obtener stock actual (después de la venta)
                stock_actual = await self.get_stock_actual(
                    producto_id=detalle.producto_id,
                    branch_id=venta.sucursal_id
                )

                cantidad_salida = int(detalle.cantidad)
                # El stock anterior sería el actual + la cantidad vendida
                stock_anterior = stock_actual + cantidad_salida

                print(f"    Producto ID {detalle.producto_id}: {cantidad_salida} unidades")
                print(f"      Stock anterior: {stock_anterior} → Stock después: {stock_actual}")
                print(f"      Precio unitario: Q{detalle.precio_unitario}")

                if not self.dry_run:
                    # Crear movimiento en KARDEX (movimientos_inventario)
                    movimiento_kardex = MovimientoInventarioModel(
                        producto_id=detalle.producto_id,
                        fecha=venta.fecha_venta or datetime.now(),
                        tipo=TipoMovimientoInventarioEnum.SALIDA,
                        doc_tipo='VENTA',
                        doc_ref=venta.numero_venta,
                        bodega_origen_id=venta.sucursal_id,
                        bodega_destino_id=None,
                        cantidad_in=0,
                        cantidad_out=cantidad_salida,
                        costo_unitario=detalle.precio_unitario,
                        saldo_anterior=stock_anterior,
                        saldo_nuevo=stock_actual,
                        usuario_id=venta.vendedor_id,
                        observaciones=f"Salida por venta #{venta.numero_venta} (reprocesada)",
                        created_at=datetime.now(),
                        created_by=venta.vendedor_id
                    )
                    self.session.add(movimiento_kardex)

                resultado['movimientos_creados'] += 1
                self.stats['movimientos_creados'] += 1

            resultado['success'] = True
            self.stats['ventas_procesadas'] += 1

            print(f"  ✓ {'[DRY-RUN] ' if self.dry_run else ''}Venta procesada exitosamente")

        except Exception as e:
            resultado['error'] = str(e)
            self.stats['errores'] += 1
            print(f"  ✗ Error: {e}")
            import traceback
            traceback.print_exc()

        return resultado

    async def process_all(self, venta_id: int = None):
        """Procesa todas las ventas pendientes"""
        print("=" * 80)
        print("REPROCESAMIENTO DE VENTAS PARA KARDEX")
        print("=" * 80)

        if self.dry_run:
            print("\n⚠️  MODO DRY-RUN: No se realizarán cambios en la base de datos\n")

        # Buscar ventas
        print("\nBuscando ventas sin movimientos en kardex...")
        ventas = await self.find_ventas_sin_kardex(venta_id)

        if not ventas:
            print("\n✓ No hay ventas pendientes de procesar")
            return

        print(f"\n✓ Encontradas {len(ventas)} venta(s) para procesar\n")

        # Procesar cada venta
        for venta in ventas:
            resultado = await self.process_venta(venta)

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
        print(f"Ventas encontradas:    {self.stats['ventas_encontradas']}")
        print(f"Ventas procesadas:     {self.stats['ventas_procesadas']}")
        print(f"Movimientos creados:   {self.stats['movimientos_creados']}")
        print(f"Errores:               {self.stats['errores']}")
        print("=" * 80)


async def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Reprocesa ventas para registrar movimientos en kardex'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Muestra qué se haría sin ejecutar cambios'
    )
    parser.add_argument(
        '--venta-id',
        type=int,
        help='Procesa solo una venta específica por ID'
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
            processor = VentaKardexProcessor(session, dry_run=args.dry_run)
            await processor.process_all(venta_id=args.venta_id)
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
