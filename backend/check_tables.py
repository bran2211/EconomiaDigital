"""Verificar qué tablas existen en la base de datos"""
import asyncio
from sqlalchemy import text
from app.core.database import AsyncSessionLocal


async def check_tables():
    try:
        async with AsyncSessionLocal() as session:
            print("=" * 60)
            print("VERIFICANDO BASE DE DATOS: ecommerce_db")
            print("=" * 60)

            # Ver qué tablas existen
            result = await session.execute(text('SHOW TABLES'))
            tables = result.fetchall()

            if tables:
                print(f"\n✓ Tablas encontradas ({len(tables)}):")
                for table in tables:
                    print(f"  - {table[0]}")
            else:
                print("\n✗ NO HAY TABLAS EN LA BASE DE DATOS")
                print("\nLa base de datos está vacía. Es posible que:")
                print("1. Las tablas fueron eliminadas")
                print("2. El otro proyecto borró las tablas")
                print("3. Nunca se ejecutaron las migraciones")

            # Ver si existe la tabla alembic_version (indica si se corrieron migraciones)
            result = await session.execute(text(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema = 'ecommerce_db' AND table_name = 'alembic_version'"
            ))
            has_alembic = result.scalar() > 0

            if has_alembic:
                print("\n✓ Tabla de migraciones existe")
            else:
                print("\n✗ No existe tabla de migraciones (alembic_version)")

            print("\n" + "=" * 60)

    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(check_tables())
