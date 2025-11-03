"""
Script para verificar los permisos de un usuario basado en su role_id
"""
import asyncio
import sys
from sqlalchemy import text
from app.core.database import AsyncSessionLocal


async def check_user_permissions(user_id: int):
    """Verificar permisos de un usuario específico"""
    async with AsyncSessionLocal() as session:
        # 1. Obtener información del usuario
        query_user = text("""
            SELECT id, username, email, role_id, is_active
            FROM users
            WHERE id = :user_id
        """)
        result = await session.execute(query_user, {"user_id": user_id})
        user = result.first()

        if not user:
            print(f"❌ Usuario con ID {user_id} no encontrado")
            return

        print(f"\n✅ Usuario encontrado:")
        print(f"   ID: {user.id}")
        print(f"   Username: {user.username}")
        print(f"   Email: {user.email}")
        print(f"   Role ID: {user.role_id}")
        print(f"   Activo: {user.is_active}")

        if not user.role_id:
            print(f"\n❌ El usuario NO tiene un role_id asignado")
            print(f"   Esto significa que no tiene permisos configurados en el nuevo sistema")
            return

        # 2. Obtener información del rol
        query_role = text("""
            SELECT id, name, display_name, description, is_active
            FROM roles
            WHERE id = :role_id
        """)
        result = await session.execute(query_role, {"role_id": user.role_id})
        role = result.first()

        if not role:
            print(f"\n❌ Rol con ID {user.role_id} no encontrado")
            return

        print(f"\n✅ Rol asignado:")
        print(f"   ID: {role.id}")
        print(f"   Name: {role.name}")
        print(f"   Display Name: {role.display_name}")
        print(f"   Description: {role.description}")
        print(f"   Activo: {role.is_active}")

        # 3. Obtener todos los permisos del rol
        query_permissions = text("""
            SELECT p.id, p.resource, p.action, p.description
            FROM permissions p
            JOIN role_permissions rp ON p.id = rp.permission_id
            WHERE rp.role_id = :role_id
            ORDER BY p.resource, p.action
        """)
        result = await session.execute(query_permissions, {"role_id": user.role_id})
        permissions = result.fetchall()

        print(f"\n✅ Permisos del rol ({len(permissions)} permisos):")

        # Agrupar por resource
        perms_by_resource = {}
        for perm in permissions:
            resource = perm.resource
            if resource not in perms_by_resource:
                perms_by_resource[resource] = []
            perms_by_resource[resource].append(perm.action)

        for resource, actions in sorted(perms_by_resource.items()):
            print(f"   {resource}:")
            for action in sorted(actions):
                print(f"      - {resource}.{action}")

        # 4. Verificar específicamente si tiene sales.read
        has_sales_read = any(
            perm.resource == 'sales' and perm.action == 'read'
            for perm in permissions
        )

        print(f"\n{'✅' if has_sales_read else '❌'} Permiso 'sales.read': {'SÍ' if has_sales_read else 'NO'}")

        # 5. Listar todos los permisos en formato resource.action
        all_perms = [f"{perm.resource}.{perm.action}" for perm in permissions]
        print(f"\n📋 Lista completa de permisos:")
        for perm in sorted(all_perms):
            print(f"   {perm}")


async def main():
    if len(sys.argv) < 2:
        print("Uso: python check_user_role_permissions.py <user_id>")
        print("Ejemplo: python check_user_role_permissions.py 1")
        sys.exit(1)

    try:
        user_id = int(sys.argv[1])
        await check_user_permissions(user_id)
    except ValueError:
        print("❌ Error: user_id debe ser un número entero")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
