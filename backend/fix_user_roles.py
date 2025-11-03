"""
Script para corregir los valores de roles en la tabla users.
Los roles deben estar en MAYÚSCULAS según el ENUM definido.
"""
import asyncio
from sqlalchemy import text
from app.core.database import get_database


async def fix_user_roles():
    """Actualizar roles de minúsculas a MAYÚSCULAS"""

    print("🔧 Iniciando corrección de roles de usuarios...")

    async for db in get_database():
        try:
            # Ver los roles actuales
            result = await db.execute(
                text("SELECT id, username, email, role FROM users WHERE deleted_at IS NULL")
            )
            users = result.fetchall()

            print(f"\n📋 Encontrados {len(users)} usuarios:")
            for user in users:
                print(f"  - ID: {user.id}, User: {user.username}, Role: '{user.role}'")

            # Actualizar roles a mayúsculas
            updates = {
                'admin': 'ADMIN',
                'manager': 'MANAGER',
                'sales': 'SALES',
                'vendedor': 'SALES',  # Por si acaso
            }

            total_updated = 0
            for old_role, new_role in updates.items():
                result = await db.execute(
                    text(f"UPDATE users SET role = :new_role WHERE role = :old_role AND deleted_at IS NULL"),
                    {"new_role": new_role, "old_role": old_role}
                )
                updated = result.rowcount
                if updated > 0:
                    print(f"\n✅ Actualizados {updated} usuarios de '{old_role}' a '{new_role}'")
                    total_updated += updated

            await db.commit()

            # Verificar después de la actualización
            print("\n📋 Roles después de la corrección:")
            result = await db.execute(
                text("SELECT id, username, email, role FROM users WHERE deleted_at IS NULL")
            )
            users = result.fetchall()
            for user in users:
                print(f"  - ID: {user.id}, User: {user.username}, Role: '{user.role}'")

            print(f"\n✅ Corrección completada. Total de usuarios actualizados: {total_updated}")

        except Exception as e:
            print(f"\n❌ Error: {e}")
            await db.rollback()
            raise
        finally:
            break  # Solo queremos una sesión


if __name__ == "__main__":
    asyncio.run(fix_user_roles())
