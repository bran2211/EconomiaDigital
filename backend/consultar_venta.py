#!/usr/bin/env python3
"""
Script para consultar el estado de una venta y sus movimientos de inventario.

Uso:
    python consultar_venta.py --venta-id ID
    python consultar_venta.py --numero-venta NUMERO
"""

import asyncio
import sys
import argparse
from datetime import datetime

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.future import select
from sqlalchemy import and_

# Importar modelos
sys.path.insert(0, '.')
from app.infrastructure.orm.models import (
    VentaModel,
    DetalleVentaModel,
    MovimientoInventarioModel,
    ProductoStockModel,
    ProductoModel
)
from app.core.config import settings


async def consultar_venta(session: AsyncSession, venta_id: int = None, numero_venta: str = None):
    """Consulta el estado de una venta"""

    print("=" * 80)
    print("CONSULTA DE VENTA")
    print("=" * 80)

    # Buscar venta
    if venta_id:
        query = select(VentaModel).where(VentaModel.id == venta_id)
    elif numero_venta:
        query = select(VentaModel).where(VentaModel.numero_venta == numero_venta)
    else:
        print("Error: Debes especificar --venta-id o --numero-venta")
        return

    result = await session.execute(query)
    venta = result.scalar_one_or_none()

    if not venta:
        print(f"\n✗ Venta no encontrada")
        return

    # Información básica de la venta
    print(f"\n📋 INFORMACIÓN DE LA VENTA")
    print("-" * 80)
    print(f"ID:                    {venta.id}")
    print(f"Número:                {venta.numero_venta}")
    print(f"Estado:                {venta.estado.value}")
    print(f"Fecha:                 {venta.fecha_venta}")
    print(f"Cliente ID:            {venta.cliente_id}")
    print(f"Vendedor ID:           {venta.vendedor_id}")
    print(f"Sucursal ID:           {venta.sucursal_id}")
    print(f"Total:                 Q{venta.total:.2f}")
    print(f"\n🔄 ESTADO DE PROCESAMIENTO")
    print("-" * 80)
    print(f"Procesado inventario:  {'✓ SÍ' if venta.procesado_inventario else '✗ NO'}")
    print(f"Procesado caja:        {'✓ SÍ' if venta.procesado_caja else '✗ NO'}")

    # Obtener detalles
    query_detalles = select(DetalleVentaModel).where(
        DetalleVentaModel.venta_id == venta.id
    )
    result_detalles = await session.execute(query_detalles)
    detalles = result_detalles.scalars().all()

    print(f"\n📦 DETALLES DE LA VENTA ({len(detalles)} productos)")
    print("-" * 80)

    for detalle in detalles:
        # Obtener nombre del producto
        query_producto = select(ProductoModel.nombre).where(ProductoModel.id == detalle.producto_id)
        result_producto = await session.execute(query_producto)
        nombre_producto = result_producto.scalar()

        # Obtener stock actual
        query_stock = select(ProductoStockModel.cantidad).where(
            and_(
                ProductoStockModel.producto_id == detalle.producto_id,
                ProductoStockModel.branch_id == venta.sucursal_id
            )
        )
        result_stock = await session.execute(query_stock)
        stock_actual = result_stock.scalar()

        print(f"\n  Producto ID {detalle.producto_id}: {nombre_producto or 'N/A'}")
        print(f"    Cantidad vendida:  {detalle.cantidad}")
        print(f"    Precio unitario:   Q{detalle.precio_unitario:.2f}")
        print(f"    Subtotal:          Q{detalle.subtotal_item:.2f}")
        print(f"    Stock actual:      {stock_actual if stock_actual is not None else 'No registrado'}")

    # Buscar movimientos en kardex
    query_kardex = select(MovimientoInventarioModel).where(
        and_(
            MovimientoInventarioModel.doc_tipo == 'VENTA',
            MovimientoInventarioModel.doc_ref == venta.numero_venta
        )
    ).order_by(MovimientoInventarioModel.created_at)

    result_kardex = await session.execute(query_kardex)
    movimientos = result_kardex.scalars().all()

    print(f"\n📊 MOVIMIENTOS EN KARDEX ({len(movimientos)} registros)")
    print("-" * 80)

    if not movimientos:
        print("  ⚠️  No hay movimientos registrados en kardex para esta venta")
        if venta.procesado_inventario:
            print("  ❗ INCONSISTENCIA: La venta está marcada como procesada pero no tiene movimientos en kardex")
    else:
        for mov in movimientos:
            # Obtener nombre del producto
            query_producto = select(ProductoModel.nombre).where(ProductoModel.id == mov.producto_id)
            result_producto = await session.execute(query_producto)
            nombre_producto = result_producto.scalar()

            print(f"\n  Movimiento ID {mov.id}")
            print(f"    Producto:          {nombre_producto or f'ID {mov.producto_id}'}")
            print(f"    Tipo:              {mov.tipo.value}")
            print(f"    Cantidad salida:   {mov.cantidad_out}")
            print(f"    Saldo anterior:    {mov.saldo_anterior}")
            print(f"    Saldo nuevo:       {mov.saldo_nuevo}")
            print(f"    Fecha:             {mov.fecha}")
            print(f"    Observaciones:     {mov.observaciones or 'N/A'}")

    # Resumen final
    print("\n" + "=" * 80)
    print("RESUMEN")
    print("=" * 80)

    if not venta.procesado_inventario and not movimientos:
        print("❗ ACCIÓN REQUERIDA: Esta venta NO ha sido procesada en inventario")
        print(f"   Ejecuta: python procesar_venta_inventario.py --venta-id {venta.id}")
    elif venta.procesado_inventario and movimientos:
        print("✓ Venta correctamente procesada en inventario y kardex")
    elif venta.procesado_inventario and not movimientos:
        print("⚠️  INCONSISTENCIA: Procesada en inventario pero sin movimientos en kardex")
        print(f"   Ejecuta: python reprocesar_ventas_kardex.py --venta-id {venta.id}")
    elif not venta.procesado_inventario and movimientos:
        print("⚠️  INCONSISTENCIA: Tiene movimientos en kardex pero no está marcada como procesada")

    print("=" * 80)


async def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Consulta el estado de una venta'
    )
    parser.add_argument(
        '--venta-id',
        type=int,
        help='ID de la venta'
    )
    parser.add_argument(
        '--numero-venta',
        type=str,
        help='Número de la venta'
    )

    args = parser.parse_args()

    if not args.venta_id and not args.numero_venta:
        print("Error: Debes especificar --venta-id ID o --numero-venta NUMERO")
        parser.print_help()
        sys.exit(1)

    # Crear engine y session
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with async_session() as session:
        try:
            await consultar_venta(session, venta_id=args.venta_id, numero_venta=args.numero_venta)
        except Exception as e:
            print(f"\n✗ Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
