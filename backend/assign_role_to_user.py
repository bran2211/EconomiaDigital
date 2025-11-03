#!/usr/bin/env python3
"""Asignar rol ADMIN al usuario admin"""
import asyncio
from sqlalchemy import select, update
from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import UserModel, RoleModel


async def assign_admin_role():
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 60)
            print("🔐 ASIGNANDO ROL ADMIN AL USUARIO")
            print("=" * 60)

            # Buscar rol ADMIN
            result = await session.execute(
                select(RoleModel).where(RoleModel.name == "ADMIN")
            )
            admin_role = result.scalar_one_or_none()

            if not admin_role:
                print("❌ Rol ADMIN no encontrado. Ejecuta primero create_all_roles.py")
                return

            print(f"\n✓ Rol ADMIN encontrado (ID: {admin_role.id})")

            # Buscar usuario admin
            result = await session.execute(
                select(UserModel).where(UserModel.username == "admin")
            )
            admin_user = result.scalar_one_or_none()

            if not admin_user:
                print("❌ Usuario admin no encontrado")
                return

            print(f"✓ Usuario admin encontrado (ID: {admin_user.id})")

            # Verificar si ya tiene el rol
            if admin_user.role_id == admin_role.id:
                print(f"\n✅ El usuario admin YA TIENE el rol ADMIN asignado")
            else:
                # Asignar rol
                admin_user.role_id = admin_role.id
                await session.commit()

                print(f"\n✅ ROL ADMIN ASIGNADO AL USUARIO")
                print(f"   Usuario: {admin_user.username} ({admin_user.email})")
                print(f"   Rol: {admin_role.name}")
                print(f"   Permisos disponibles: {len(admin_role.permissions)}")

            # También asignar rol a otros usuarios si es necesario
            print("\n" + "=" * 60)
            print("📋 ASIGNANDO ROLES A OTROS USUARIOS")
            print("=" * 60)

            # Buscar rol VENDEDOR
            result = await session.execute(
                select(RoleModel).where(RoleModel.name == "VENDEDOR")
            )
            vendedor_role = result.scalar_one_or_none()

            if vendedor_role:
                # Asignar rol VENDEDOR a los demás usuarios
                result = await session.execute(
                    select(UserModel).where(UserModel.role_id.is_(None))
                )
                users_without_role = result.scalars().all()

                for user in users_without_role:
                    user.role_id = vendedor_role.id
                    print(f"✓ Rol VENDEDOR asignado a: {user.username}")

                await session.commit()

            print("\n" + "=" * 60)
            print("✅ PROCESO COMPLETADO")
            print("=" * 60)

        except Exception as e:
            await session.rollback()
            print(f"❌ ERROR: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(assign_admin_role())
