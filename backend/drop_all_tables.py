"""
Script para eliminar todas las tablas de la base de datos.
Usa SQLAlchemy para ser independiente del cliente MySQL.
"""
import asyncio
import sys
from sqlalchemy import text
from app.core.database import engine


async def drop_all_tables():
    """Elimina todas las tablas de la base de datos"""
    async with engine.begin() as conn:
        print("🔍 Obteniendo lista de tablas...")

        # Desactivar foreign key checks temporalmente
        await conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))

        # Obtener todas las tablas
        result = await conn.execute(text("""
            SELECT TABLE_NAME
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = DATABASE()
        """))

        tables = [row[0] for row in result.fetchall()]

        if not tables:
            print("✅ No hay tablas para eliminar")
            return

        print(f"📋 Encontradas {len(tables)} tablas")

        # Dropear cada tabla
        for table in tables:
            print(f"  🗑️  Eliminando tabla: {table}")
            await conn.execute(text(f"DROP TABLE IF EXISTS `{table}`"))

        # Reactivar foreign key checks
        await conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

        print(f"✅ {len(tables)} tablas eliminadas exitosamente")


if __name__ == "__main__":
    try:
        print("=" * 60)
        print("⚠️  ADVERTENCIA: Esto eliminará TODAS las tablas")
        print("=" * 60)

        asyncio.run(drop_all_tables())

        print("=" * 60)
        print("✅ Proceso completado")
        print("=" * 60)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
