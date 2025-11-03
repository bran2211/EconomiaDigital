#!/usr/bin/env python3
"""
Script para asignar TODOS los permisos al rol ADMIN
Uso: python assign_admin_permissions.py
"""

import asyncio
import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import RoleModel, PermissionModel, role_permissions
from sqlalchemy import select, insert


async def assign_all_permissions_to_admin():
    """Asignar todos los permisos al rol ADMIN"""
    async with AsyncSessionLocal() as session:
        try:
            # 1. Buscar el rol ADMIN
            result = await session.execute(
                select(RoleModel).where(RoleModel.name == "ADMIN")
            )
            admin_role = result.scalar_one_or_none()

            if not admin_role:
                print("❌ Error: No se encontró el rol ADMIN")
                print("   Primero ejecuta seed_permissions.py para crear el rol")
                return

            print(f"✓ Rol ADMIN encontrado (ID: {admin_role.id})")

            # 2. Obtener todos los permisos
            result = await session.execute(select(PermissionModel))
            all_permissions = result.scalars().all()

            if not all_permissions:
                print("❌ Error: No hay permisos en la base de datos")
                print("   Primero ejecuta seed_permissions.py para crear los permisos")
                return

            print(f"✓ Se encontraron {len(all_permissions)} permisos en total")

            # 3. Obtener permisos ya asignados
            result = await session.execute(
                select(role_permissions.c.permission_id).where(
                    role_permissions.c.role_id == admin_role.id
                )
            )
            existing_permission_ids = {row[0] for row in result.fetchall()}

            print(f"✓ El rol ADMIN ya tiene {len(existing_permission_ids)} permisos asignados")

            # 4. Asignar permisos faltantes
            new_assignments = 0
            for permission in all_permissions:
                if permission.id not in existing_permission_ids:
                    await session.execute(
                        insert(role_permissions).values(
                            role_id=admin_role.id,
                            permission_id=permission.id
                        )
                    )
                    new_assignments += 1
                    print(f"  + Asignando: {permission.name}")

            if new_assignments > 0:
                await session.commit()
                print(f"\n✅ Se asignaron {new_assignments} permisos nuevos al rol ADMIN")
            else:
                print(f"\n✅ El rol ADMIN ya tiene todos los permisos asignados")

            print(f"\n📊 Resumen:")
            print(f"   - Total de permisos: {len(all_permissions)}")
            print(f"   - Permisos del ADMIN: {len(existing_permission_ids) + new_assignments}")

        except Exception as e:
            await session.rollback()
            print(f"❌ Error: {e}")
            raise


if __name__ == "__main__":
    print("=" * 60)
    print("🔐 ASIGNACIÓN DE PERMISOS AL ROL ADMIN")
    print("=" * 60)
    print()

    asyncio.run(assign_all_permissions_to_admin())

    print()
    print("=" * 60)
    print("✅ Proceso completado")
    print("=" * 60)
