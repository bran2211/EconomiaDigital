#!/usr/bin/env python3
"""Verificar permisos de un usuario"""
import asyncio
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import UserModel, RoleModel, PermissionModel
from sqlalchemy.orm import joinedload


async def check_permissions():
    async with AsyncSessionLocal() as session:
        try:
            # Buscar usuario admin
            result = await session.execute(
                select(UserModel).where(UserModel.username == "admin")
            )
            user = result.scalar_one_or_none()

            if not user:
                print("❌ Usuario admin no encontrado")
                return

            print("=" * 60)
            print(f"👤 Usuario: {user.username} ({user.email})")
            print(f"   ID: {user.id}")
            print(f"   Rol ID: {user.role_id}")
            print("=" * 60)

            # Verificar si tiene rol asignado
            if not user.role_id:
                print("⚠️  Usuario NO tiene rol asignado")
                print("\n📋 Necesitas:")
                print("1. Ejecutar seed_permissions.py para crear roles y permisos")
                print("2. Asignar un rol al usuario")
                return

            # Buscar el rol
            result = await session.execute(
                select(RoleModel).where(RoleModel.id == user.role_id)
            )
            role = result.scalar_one_or_none()

            if not role:
                print(f"❌ Rol con ID {user.role_id} no encontrado")
                return

            print(f"\n🎭 Rol: {role.name}")
            print(f"   Descripción: {role.description}")

            # Obtener permisos del rol
            result = await session.execute(
                select(RoleModel)
                .options(joinedload(RoleModel.permissions))
                .where(RoleModel.id == role.id)
            )
            role_with_perms = result.scalar_one_or_none()

            if role_with_perms and role_with_perms.permissions:
                print(f"\n📊 Total de permisos: {len(role_with_perms.permissions)}")
                print("\n✅ Permisos asignados al rol:")
                for perm in role_with_perms.permissions[:10]:
                    print(f"   - {perm.code}")

                if len(role_with_perms.permissions) > 10:
                    print(f"   ... y {len(role_with_perms.permissions) - 10} más")
            else:
                print(f"\n📊 Total de permisos: 0")
                print("\n⚠️  EL ROL NO TIENE PERMISOS ASIGNADOS")
                print("\n📋 Necesitas:")
                print("1. Ejecutar: PYTHONPATH=. poetry run python seed_permissions.py")
                print("2. Ejecutar: PYTHONPATH=. poetry run python assign_admin_permissions.py")

            print("\n" + "=" * 60)

        except Exception as e:
            print(f"❌ ERROR: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(check_permissions())
