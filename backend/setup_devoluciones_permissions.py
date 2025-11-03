"""
Script para configurar permisos de devoluciones.

Este script:
1. Verifica si existen los permisos de devoluciones
2. Los crea si no existen
3. Los asigna al rol ADMIN
"""
import asyncio
from sqlalchemy import text
from app.core.database import AsyncSessionLocal


async def setup_devoluciones_permissions():
    """Configura los permisos de devoluciones"""
    async with AsyncSessionLocal() as session:
        try:
            # Verificar si existen los permisos de devoluciones
            result = await session.execute(
                text("SELECT COUNT(*) as count FROM permissions WHERE name LIKE 'devoluciones.%'")
            )
            count = result.scalar()

            print(f"📊 Permisos de devoluciones existentes: {count}")

            if count == 0:
                print("➕ Creando permisos de devoluciones...")

                # Insertar permisos de devoluciones
                await session.execute(text("""
                    INSERT INTO permissions (name, description, module) VALUES
                    ('devoluciones.read', 'Ver devoluciones', 'devoluciones'),
                    ('devoluciones.create', 'Crear devoluciones', 'devoluciones'),
                    ('devoluciones.update', 'Actualizar devoluciones', 'devoluciones'),
                    ('devoluciones.delete', 'Eliminar devoluciones', 'devoluciones'),
                    ('devoluciones.validate', 'Validar devoluciones', 'devoluciones'),
                    ('devoluciones.authorize', 'Autorizar devoluciones', 'devoluciones'),
                    ('devoluciones.approve', 'Aprobar devoluciones', 'devoluciones')
                """))
                await session.commit()
                print("✅ Permisos de devoluciones creados")
            else:
                print("✅ Permisos de devoluciones ya existen")

            # Obtener ID del rol ADMIN
            result = await session.execute(
                text("SELECT id FROM roles WHERE name = 'ADMIN' LIMIT 1")
            )
            admin_role = result.first()

            if not admin_role:
                print("❌ No se encontró el rol ADMIN")
                return

            admin_role_id = admin_role[0]
            print(f"📋 Rol ADMIN ID: {admin_role_id}")

            # Obtener todos los IDs de permisos de devoluciones
            result = await session.execute(
                text("SELECT id, name FROM permissions WHERE name LIKE 'devoluciones.%'")
            )
            devoluciones_permissions = result.fetchall()

            print(f"📝 Permisos de devoluciones encontrados: {len(devoluciones_permissions)}")

            # Asignar cada permiso al rol ADMIN si no existe
            for perm in devoluciones_permissions:
                perm_id = perm[0]
                perm_name = perm[1]

                # Verificar si ya existe la relación
                result = await session.execute(
                    text("""
                        SELECT COUNT(*)
                        FROM role_permissions
                        WHERE role_id = :role_id AND permission_id = :perm_id
                    """),
                    {"role_id": admin_role_id, "perm_id": perm_id}
                )
                exists = result.scalar()

                if exists == 0:
                    # Insertar relación
                    await session.execute(
                        text("""
                            INSERT INTO role_permissions (role_id, permission_id)
                            VALUES (:role_id, :perm_id)
                        """),
                        {"role_id": admin_role_id, "perm_id": perm_id}
                    )
                    print(f"  ✅ Asignado: {perm_name}")
                else:
                    print(f"  ⏭️  Ya existe: {perm_name}")

            await session.commit()
            print("\n✅ Configuración de permisos de devoluciones completada")

            # Mostrar resumen
            result = await session.execute(
                text("""
                    SELECT p.name
                    FROM permissions p
                    INNER JOIN role_permissions rp ON p.id = rp.permission_id
                    INNER JOIN roles r ON rp.role_id = r.id
                    WHERE r.name = 'ADMIN' AND p.name LIKE 'devoluciones.%'
                    ORDER BY p.name
                """)
            )
            admin_devoluciones_perms = result.fetchall()

            print(f"\n📊 Permisos de devoluciones en rol ADMIN: {len(admin_devoluciones_perms)}")
            for perm in admin_devoluciones_perms:
                print(f"  - {perm[0]}")

        except Exception as e:
            await session.rollback()
            print(f"❌ Error: {str(e)}")
            raise


if __name__ == "__main__":
    print("🔧 Configurando permisos de devoluciones...")
    print("=" * 50)
    asyncio.run(setup_devoluciones_permissions())
    print("=" * 50)
    print("✅ Proceso completado")
