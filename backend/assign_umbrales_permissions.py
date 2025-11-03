#!/usr/bin/env python3
"""
Script para asignar permisos de umbrales de stock a los roles existentes
Uso: python assign_umbrales_permissions.py
"""

import asyncio
import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import RoleModel, PermissionModel, RolePermissionModel
from sqlalchemy import select


# Permisos de umbrales de stock que se asignarán
UMBRALES_PERMISSIONS = [
    "umbrales_stock.read",
    "umbrales_stock.create",
    "umbrales_stock.update",
    "umbrales_stock.delete",
]


async def assign_permissions():
    """Asignar permisos de umbrales de stock a roles Admin y Manager"""

    async with AsyncSessionLocal() as db:
        try:
            print("=" * 70)
            print("🔐 ASIGNACIÓN DE PERMISOS DE UMBRALES DE STOCK")
            print("=" * 70)
            print()

            # Obtener roles Admin y Manager
            result = await db.execute(
                select(RoleModel).where(RoleModel.name.in_(["Admin", "Manager"]))
            )
            roles = result.scalars().all()

            if not roles:
                print("❌ No se encontraron los roles Admin o Manager")
                return

            print(f"✓ Roles encontrados: {[r.name for r in roles]}")
            print()

            # Obtener permisos de umbrales de stock
            result = await db.execute(
                select(PermissionModel).where(
                    PermissionModel.name.in_(UMBRALES_PERMISSIONS)
                )
            )
            permissions = result.scalars().all()

            if not permissions:
                print("❌ No se encontraron los permisos de umbrales de stock")
                print("   Ejecuta primero: python seed_permissions.py")
                return

            print(f"✓ Permisos encontrados: {len(permissions)}")
            for perm in permissions:
                print(f"  - {perm.name} ({perm.display_name})")
            print()

            # Asignar permisos a cada rol
            assigned_count = 0
            skipped_count = 0

            for role in roles:
                print(f"📝 Asignando permisos a rol: {role.name}")

                for permission in permissions:
                    # Verificar si ya existe la asignación
                    result = await db.execute(
                        select(RolePermissionModel).where(
                            RolePermissionModel.role_id == role.id,
                            RolePermissionModel.permission_id == permission.id
                        )
                    )
                    existing = result.scalar_one_or_none()

                    if existing:
                        print(f"  ⏭️  Ya existe: {permission.name}")
                        skipped_count += 1
                    else:
                        # Crear nueva asignación
                        role_permission = RolePermissionModel(
                            role_id=role.id,
                            permission_id=permission.id
                        )
                        db.add(role_permission)
                        print(f"  ✓ Asignado: {permission.name}")
                        assigned_count += 1

                print()

            # Confirmar transacción
            await db.commit()

            print("=" * 70)
            print("🎉 Proceso completado exitosamente!")
            print(f"📊 Resumen:")
            print(f"   - Permisos asignados: {assigned_count}")
            print(f"   - Ya existentes: {skipped_count}")
            print(f"   - Total: {assigned_count + skipped_count}")
            print("=" * 70)
            print()
            print("✅ Los usuarios con rol Admin o Manager ahora pueden acceder a umbrales de stock")

        except Exception as e:
            await db.rollback()
            print(f"❌ Error durante la asignación: {e}")
            raise


async def main():
    """Función principal"""
    try:
        await assign_permissions()
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
