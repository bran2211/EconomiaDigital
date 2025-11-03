"""
Script para actualizar el rol del usuario admin a ADMIN
"""
import asyncio
from sqlalchemy import text
from app.core.database import AsyncSessionLocal


async def fix_admin_role():
    """Actualiza el rol del usuario admin a 'admin'"""
    async with AsyncSessionLocal() as session:
        try:
            # Actualizar el campo role del usuario admin
            query = text("""
                UPDATE users
                SET role = 'admin'
                WHERE username = 'admin' OR email = 'admin@comprafacil.com'
            """)

            result = await session.execute(query)
            await session.commit()

            print(f"✅ Usuario admin actualizado correctamente. Filas afectadas: {result.rowcount}")

            # Verificar el cambio
            verify_query = text("""
                SELECT id, username, email, role, role_id
                FROM users
                WHERE username = 'admin' OR email = 'admin@comprafacil.com'
            """)

            result = await session.execute(verify_query)
            user = result.fetchone()

            if user:
                print(f"\n📋 Detalles del usuario admin:")
                print(f"   ID: {user[0]}")
                print(f"   Username: {user[1]}")
                print(f"   Email: {user[2]}")
                print(f"   Role: {user[3]}")
                print(f"   Role ID: {user[4]}")

        except Exception as e:
            print(f"❌ Error al actualizar usuario admin: {e}")
            await session.rollback()


if __name__ == "__main__":
    print("🔧 Actualizando rol del usuario admin...")
    asyncio.run(fix_admin_role())
    print("\n✨ Proceso completado. El usuario admin ahora tiene rol 'admin'")
    print("   Esto le da permisos completos (*.*) en el sistema.")
