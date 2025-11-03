#!/usr/bin/env python3
"""
Script para verificar el stock de productos en la base de datos
"""
import asyncio
import os
import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import select, func
from app.core.database import AsyncSessionLocal
from app.infrastructure.database.models import Producto, ProductoStock

async def check_stock():
    """Verificar stock de productos"""
    async with AsyncSessionLocal() as session:
        # Contar productos totales
        total_productos = await session.scalar(
            select(func.count()).select_from(Producto)
        )
        print(f"\n📦 Total de productos en BD: {total_productos}")

        # Contar productos activos
        productos_activos = await session.scalar(
            select(func.count()).select_from(Producto).where(Producto.is_status == True)
        )
        print(f"✅ Productos activos: {productos_activos}")

        # Verificar stock
        result = await session.execute(
            select(
                Producto.id,
                Producto.nombre,
                Producto.is_status,
                func.sum(ProductoStock.cantidad).label('stock_total')
            )
            .outerjoin(ProductoStock, Producto.id == ProductoStock.producto_id)
            .where(Producto.is_status == True)
            .group_by(Producto.id, Producto.nombre, Producto.is_status)
            .limit(10)
        )

        print("\n🔍 Primeros 10 productos activos con su stock:")
        print("-" * 80)
        print(f"{'ID':<5} {'Nombre':<40} {'Stock':>10} {'Estado':>10}")
        print("-" * 80)

        for row in result:
            stock = row.stock_total if row.stock_total else 0
            estado = "✅ Activo" if row.is_status else "❌ Inactivo"
            print(f"{row.id:<5} {row.nombre[:38]:<40} {stock:>10} {estado:>10}")

        print("-" * 80)

        # Contar productos con stock
        result_stock = await session.execute(
            select(func.count(func.distinct(ProductoStock.producto_id)))
            .select_from(ProductoStock)
            .where(ProductoStock.cantidad > 0)
        )
        productos_con_stock = result_stock.scalar()
        print(f"\n📊 Productos con stock > 0: {productos_con_stock}")

        # Total de stock
        total_stock = await session.scalar(
            select(func.sum(ProductoStock.cantidad)).select_from(ProductoStock)
        )
        print(f"📈 Stock total en sistema: {total_stock or 0}")

if __name__ == "__main__":
    print("=" * 80)
    print("DIAGNÓSTICO DE STOCK - CompraFácil")
    print("=" * 80)
    asyncio.run(check_stock())
