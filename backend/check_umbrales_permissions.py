#!/usr/bin/env python3
"""Verificar y asignar permisos de umbrales de stock al rol ADMIN"""
import asyncio
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import RoleModel, PermissionModel


async def check_and_assign():
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 60)
            print("🔍 VERIFICANDO PERMISOS DE UMBRALES DE STOCK")
            print("=" * 60)

            # Buscar permisos relacionados con umbrales
            result = await session.execute(
                select(PermissionModel).where(
                    PermissionModel.name.like('%umbral%')
                )
            )
            umbrales_perms = result.scalars().all()

            print(f"\n✓ Encontrados {len(umbrales_perms)} permisos de umbrales:")
            for perm in umbrales_perms:
                print(f"   - {perm.id}: {perm.name}")

            # Buscar rol ADMIN
            result = await session.execute(
                select(RoleModel).where(RoleModel.name == "ADMIN")
            )
            admin_role = result.scalar_one_or_none()

            if not admin_role:
                print("\n❌ Rol ADMIN no encontrado")
                return

            print(f"\n✓ Rol ADMIN encontrado (ID: {admin_role.id})")

            # Verificar y asignar permisos
            from app.infrastructure.orm.models import RoleModel
            result = await session.execute(
                select(RoleModel).where(RoleModel.id == admin_role.id)
            )
            admin = result.scalar_one()

            # Verificar si los permisos ya están asignados
            admin_perm_ids = {p.id for p in admin.permissions} if admin.permissions else set()

            permisos_nuevos = 0
            for perm in umbrales_perms:
                if perm.id not in admin_perm_ids:
                    # Asignar permiso
                    from app.infrastructure.orm.models import Base
                    from sqlalchemy import Table, MetaData

                    # Insertar en la tabla intermedia role_permissions
                    await session.execute(
                        f"INSERT INTO role_permissions (role_id, permission_id) VALUES ({admin.id}, {perm.id})"
                    )
                    permisos_nuevos += 1
                    print(f"   ✅ Asignado: {perm.name}")
                else:
                    print(f"   ⏭ Ya existe: {perm.name}")

            await session.commit()

            if permisos_nuevos > 0:
                print(f"\n✅ Se asignaron {permisos_nuevos} permisos nuevos al rol ADMIN")
            else:
                print(f"\n✅ El rol ADMIN ya tenía todos los permisos de umbrales")

            print("\n" + "=" * 60)

        except Exception as e:
            await session.rollback()
            print(f"❌ ERROR: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(check_and_assign())
