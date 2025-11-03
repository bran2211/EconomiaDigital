"""Ver estructura de la tabla productos"""
import asyncio
from sqlalchemy import text
from app.core.database import AsyncSessionLocal


async def describe_table():
    try:
        async with AsyncSessionLocal() as session:
            # Ver estructura de la tabla productos
            result = await session.execute(text('DESCRIBE productos'))
            columns = result.fetchall()

            print("Estructura de la tabla 'productos':")
            print("=" * 60)
            for col in columns:
                print(f"  {col[0]:30} {col[1]:20} {col[2]}")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(describe_table())
