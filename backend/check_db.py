"""Script temporal para verificar datos en la base de datos"""
import asyncio
from sqlalchemy import text
from app.core.database import AsyncSessionLocal


async def check_data():
    try:
        async with AsyncSessionLocal() as session:
            print("=" * 60)
            print("VERIFICACIÓN DE DATOS EN LA BASE DE DATOS")
            print("=" * 60)

            # Verificar conexión
            result = await session.execute(text('SELECT 1'))
            print("\n✓ Conexión a BD exitosa\n")

            # Contar productos
            result = await session.execute(text('SELECT COUNT(*) as count FROM productos'))
            count = result.scalar()
            print(f"Total productos en BD: {count}")

            # Contar productos activos
            result = await session.execute(text('SELECT COUNT(*) as count FROM productos WHERE is_status = 1'))
            count_activos = result.scalar()
            print(f"Productos activos (is_status=1): {count_activos}")

            # Contar clientes
            result = await session.execute(text('SELECT COUNT(*) as count FROM clientes'))
            count = result.scalar()
            print(f"Total clientes en BD: {count}")

            # Contar usuarios
            result = await session.execute(text('SELECT COUNT(*) as count FROM users'))
            count = result.scalar()
            print(f"Total usuarios en BD: {count}")

            # Ver algunos productos (activos y no activos)
            print("\n" + "=" * 60)
            print("PRODUCTOS EN LA BASE DE DATOS:")
            print("=" * 60)
            result = await session.execute(text('''
                SELECT id, nombre, precio, is_status, descripcion
                FROM productos
                LIMIT 10
            '''))
            productos = result.fetchall()

            if productos:
                for p in productos:
                    status = "✓ ACTIVO" if p.is_status else "✗ INACTIVO"
                    print(f"\n  ID {p.id}: {p.nombre}")
                    print(f"    Precio: Q{p.precio}")
                    print(f"    Estado: {status}")
                    if p.descripcion:
                        print(f"    Descripción: {p.descripcion[:50]}...")
            else:
                print("\n  ⚠ NO HAY PRODUCTOS EN LA BASE DE DATOS")

            # Verificar stock
            print("\n" + "=" * 60)
            print("STOCK DE PRODUCTOS:")
            print("=" * 60)
            result = await session.execute(text('''
                SELECT p.id, p.nombre, COALESCE(SUM(s.cantidad), 0) as stock_total
                FROM productos p
                LEFT JOIN producto_stock s ON p.id = s.producto_id
                GROUP BY p.id, p.nombre
                LIMIT 10
            '''))
            stock_info = result.fetchall()

            if stock_info:
                for info in stock_info:
                    print(f"  {info.nombre}: {info.stock_total} unidades")

            print("\n" + "=" * 60)

    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(check_data())
