#!/usr/bin/env python3
"""
Script para verificar y actualizar stock de productos.
"""

import asyncio
import sys
import os

# Agregar el directorio backend al path
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
sys.path.insert(0, backend_path)

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

async def check_and_update_stock():
    """Verificar stock actual y actualizar productos sin stock."""

    engine = create_async_engine('mysql+aiomysql://ecommerce:45218450@localhost:3306/ecommerce_db')
    async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session_maker() as session:
        print("🔍 Verificando stock de productos...")

        # Obtener productos con stock bajo o cero
        result = await session.execute(text("""
            SELECT id, nombre, codigo, saldo
            FROM productos
            WHERE deleted_at IS NULL
            AND is_status = 1
            ORDER BY saldo ASC
            LIMIT 20
        """))

        productos = result.fetchall()

        print(f"\n📊 Productos encontrados: {len(productos)}")
        print("-" * 60)

        productos_sin_stock = []

        for producto in productos:
            stock_actual = producto.saldo or 0
            print(f"ID: {producto.id:3} | Stock: {stock_actual:3} | {producto.nombre[:40]}")

            if stock_actual < 10:  # Consideramos bajo stock si es menor a 10
                productos_sin_stock.append(producto)

        if productos_sin_stock:
            print(f"\n⚠️  Encontrados {len(productos_sin_stock)} productos con stock bajo")
            print("\n🔄 Actualizando stock...")

            for producto in productos_sin_stock:
                nuevo_stock = 50  # Asignar stock de 50 unidades

                await session.execute(text("""
                    UPDATE productos
                    SET saldo = :nuevo_stock
                    WHERE id = :producto_id
                """), {
                    'nuevo_stock': nuevo_stock,
                    'producto_id': producto.id
                })

                print(f"✅ Producto ID {producto.id} actualizado: {producto.saldo} → {nuevo_stock}")

            await session.commit()
            print(f"\n🎉 Stock actualizado para {len(productos_sin_stock)} productos")
        else:
            print("\n✅ Todos los productos tienen stock suficiente")

        # Verificar stock final
        print("\n📋 Stock final (primeros 10 productos):")
        result = await session.execute(text("""
            SELECT id, nombre, saldo
            FROM productos
            WHERE deleted_at IS NULL
            AND is_status = 1
            ORDER BY id ASC
            LIMIT 10
        """))

        productos_final = result.fetchall()
        for producto in productos_final:
            print(f"ID: {producto.id:3} | Stock: {(producto.saldo or 0):3} | {producto.nombre[:40]}")

if __name__ == "__main__":
    print("🛒 CompraFácil - Actualización de Stock")
    print("=" * 50)

    try:
        asyncio.run(check_and_update_stock())
        print("\n✨ Proceso completado exitosamente")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)