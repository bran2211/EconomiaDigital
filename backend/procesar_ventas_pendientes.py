#!/usr/bin/env python3
"""
Script para procesar ventas que nunca fueron procesadas en inventario.

Este script busca ventas que:
- Están en estado VALIDADO, ENTREGADO o CERRADO
- NO tienen procesado_inventario = True
- Tienen detalles asociados

Y las procesa:
- Descuenta el stock de los productos
- Crea movimientos en movimientos_stock
- Crea movimientos en movimientos_inventario (kardex)
- Marca procesado_inventario = True

IMPORTANTE: Este script DESCONTARÁ STOCK. Verificar antes de ejecutar.

Uso:
    python procesar_ventas_pendientes.py [--dry-run] [--venta-id ID]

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
from sqlalchemy import and_, or_, update

# Importar modelos
sys.path.insert(0, '.')
from app.infrastructure.orm.models import (
    VentaModel,
    DetalleVentaModel,
    MovimientoInventarioModel,
    MovimientoStockModel,
    ProductoStockModel,
    ProductoModel,
    EstadoVentaEnum,
    TipoMovimientoInventarioEnum
)
from app.core.config import settings


class VentaPendienteProcessor:
    """Procesador de ventas pendientes de procesar inventario"""

    def __init__(self, session: AsyncSession, dry_run: bool = False):
        self.session = session
        self.dry_run = dry_run
        self.stats = {
            'ventas_encontradas': 0,
            'ventas_procesadas': 0,
            'ventas_saltadas': 0,
            'movimientos_creados': 0,
            'productos_actualizados': 0,
            'errores': 0
        }

    async def find_ventas_sin_procesar(self, venta_id: int = None) -> List[VentaModel]:
        """Encuentra ventas que no han sido procesadas en inventario"""

        query = select(VentaModel).where(
            and_(
                or_(
                    VentaModel.procesado_inventario == False,
                    VentaModel.procesado_inventario.is_(None)
                ),
                VentaModel.estado.in_([
                    EstadoVentaEnum.VALIDADO,
                    EstadoVentaEnum.ENTREGADO,
                    EstadoVentaEnum.CERRADO
                ])
            )
        )

        if venta_id:
            query = query.where(VentaModel.id == venta_id)

        result = await self.session.execute(query)
        ventas = result.scalars().all()

        self.stats['ventas_encontradas'] = len(ventas)
        return ventas

    async def get_detalles_venta(self, venta_id: int) -> List[DetalleVentaModel]:
        """Obtiene los detalles de una venta"""
        query = select(DetalleVentaModel).where(
            DetalleVentaModel.venta_id == venta_id
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_or_create_producto_stock(
        self,
        producto_id: int,
        branch_id: int,
        created_by: int
    ) -> int:
        """
        Obtiene el stock actual de un producto en una sucursal.
        Si no existe, lo crea con cantidad 0.

        Returns:
            int: stock_actual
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
            return 0

        return producto_stock.cantidad

    async def sincronizar_stock_total(self, producto_id: int, updated_by: int):
        """Sincroniza el stock total del producto sumando todas las sucursales"""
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
            print(f"  Fecha: {venta.fecha_venta.strftime('%Y-%m-%d') if venta.fecha_venta else 'N/A'}")
            print(f"  Detalles: {len(detalles)} productos")

            # Procesar cada detalle
            for detalle in detalles:
                # Obtener stock actual
                stock_actual = await self.get_or_create_producto_stock(
                    producto_id=detalle.producto_id,
                    branch_id=venta.sucursal_id,
                    created_by=venta.vendedor_id
                )

                cantidad_salida = int(detalle.cantidad)
                nuevo_stock = stock_actual - cantidad_salida

                print(f"    Producto ID {detalle.producto_id}: {cantidad_salida} unidades")
                print(f"      Stock actual: {stock_actual} → Nuevo stock: {nuevo_stock}")
                print(f"      Precio unitario: Q{detalle.precio_unitario}")

                if nuevo_stock < 0:
                    print(f"      ⚠️  WARNING: Stock quedará negativo!")

                if not self.dry_run:
                    # Actualizar stock en producto_stock
                    stmt_update_stock = update(ProductoStockModel).where(
                        and_(
                            ProductoStockModel.producto_id == detalle.producto_id,
                            ProductoStockModel.branch_id == venta.sucursal_id
                        )
                    ).values(
                        cantidad=nuevo_stock,
                        updated_at=datetime.now(),
                        updated_by=venta.vendedor_id
                    )
                    await self.session.execute(stmt_update_stock)

                    # Sincronizar stock total
                    await self.sincronizar_stock_total(
                        detalle.producto_id,
                        venta.vendedor_id
                    )

                    # Crear movimiento en movimientos_stock
                    movimiento_stock = MovimientoStockModel(
                        producto_id=detalle.producto_id,
                        branch_id=venta.sucursal_id,
                        tipo_movimiento='SALIDA',
                        cantidad=cantidad_salida,
                        cantidad_anterior=stock_actual,
                        cantidad_nueva=nuevo_stock,
                        motivo='Venta procesada (script)',
                        referencia=f"VENTA-{venta.numero_venta}",
                        observaciones=f"Salida por venta #{venta.numero_venta} (procesada con script)",
                        created_at=datetime.now(),
                        created_by=venta.vendedor_id
                    )
                    self.session.add(movimiento_stock)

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
                        saldo_anterior=stock_actual,
                        saldo_nuevo=nuevo_stock,
                        usuario_id=venta.vendedor_id,
                        observaciones=f"Salida por venta #{venta.numero_venta} (procesada con script)",
                        created_at=datetime.now(),
                        created_by=venta.vendedor_id
                    )
                    self.session.add(movimiento_kardex)

                resultado['movimientos_creados'] += 1
                self.stats['movimientos_creados'] += 1
                self.stats['productos_actualizados'] += 1

            if not self.dry_run:
                # Marcar venta como procesada
                stmt_update_venta = update(VentaModel).where(
                    VentaModel.id == venta.id
                ).values(
                    procesado_inventario=True,
                    updated_at=datetime.now()
                )
                await self.session.execute(stmt_update_venta)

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
        print("PROCESAMIENTO DE VENTAS PENDIENTES")
        print("=" * 80)

        if self.dry_run:
            print("\n⚠️  MODO DRY-RUN: No se realizarán cambios en la base de datos\n")

        # Buscar ventas
        print("\nBuscando ventas sin procesar inventario...")
        ventas = await self.find_ventas_sin_procesar(venta_id)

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
        print(f"Ventas encontradas:        {self.stats['ventas_encontradas']}")
        print(f"Ventas procesadas:         {self.stats['ventas_procesadas']}")
        print(f"Productos actualizados:    {self.stats['productos_actualizados']}")
        print(f"Movimientos creados:       {self.stats['movimientos_creados']}")
        print(f"Errores:                   {self.stats['errores']}")
        print("=" * 80)

        if not self.dry_run and self.stats['ventas_procesadas'] > 0:
            print("\n✅ COMPLETADO")
            print("   - Stock descontado de los productos")
            print("   - Movimientos creados en kardex")
            print("   - Ventas marcadas como procesadas")


async def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Procesa ventas pendientes de procesar inventario'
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
            processor = VentaPendienteProcessor(session, dry_run=args.dry_run)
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
