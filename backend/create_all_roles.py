#!/usr/bin/env python3
"""
Script para crear todos los roles del sistema con sus permisos correspondientes
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import RoleModel, PermissionModel, role_permissions
from sqlalchemy import select, insert, delete


# Definición de roles y sus permisos
ROLES_CONFIG = {
    "ADMIN": {
        "display_name": "Administrador",
        "description": "Acceso completo al sistema. Gestión de usuarios, roles, permisos y configuración.",
        "permissions": "*.*"  # Wildcard - todos los permisos
    },
    "GERENTE": {
        "display_name": "Gerente",
        "description": "Gestión operativa completa. Puede aprobar/validar operaciones pero no gestionar usuarios ni configuración.",
        "permissions": [
            # Ventas - COMPLETO
            "sales.create", "sales.read", "sales.update", "sales.delete", "sales.approve",
            # Compras - COMPLETO
            "compras.create", "compras.read", "compras.update", "compras.delete", "compras.authorize",
            "purchases.create", "purchases.read", "purchases.update", "purchases.delete", "purchases.validate",
            # Productos - COMPLETO
            "productos.create", "productos.read", "productos.update", "productos.delete",
            "products.create", "products.read", "products.update", "products.delete",
            "inventario.manage",
            # Clientes - COMPLETO
            "clientes.create", "clientes.read", "clientes.update", "clientes.delete",
            "customers.create", "customers.read", "customers.update", "customers.delete",
            # Proveedores - COMPLETO
            "proveedores.create", "proveedores.read", "proveedores.update", "proveedores.delete",
            # Reportes - COMPLETO
            "reports.view", "reports.export",
            "reportes.ventas", "reportes.inventario", "reportes.clientes", "reportes.financieros",
            # Sucursales - Solo lectura
            "sucursales.read",
            # Configuración - Solo lectura
            "config.read", "configuracion.read",
        ]
    },
    "VENDEDOR": {
        "display_name": "Vendedor",
        "description": "Operaciones básicas de ventas. Puede crear ventas y gestionar clientes.",
        "permissions": [
            # Ventas - Solo crear y leer
            "sales.create", "sales.read",
            # Productos - Solo lectura
            "products.read", "productos.read",
            # Clientes - Crear y leer
            "customers.create", "customers.read",
            "clientes.create", "clientes.read",
            # Otros - Solo lectura
            "proveedores.read",
            "sucursales.read",
        ]
    },
    "COMPRADOR": {
        "display_name": "Comprador",
        "description": "Operaciones básicas de compras. Puede crear compras y gestionar proveedores.",
        "permissions": [
            # Compras - Solo crear y leer
            "compras.create", "compras.read",
            "purchases.create", "purchases.read",
            # Productos - Solo lectura
            "products.read", "productos.read",
            # Proveedores - Crear y leer
            "proveedores.create", "proveedores.read",
            # Otros - Solo lectura
            "customers.read", "clientes.read",
            "sucursales.read",
        ]
    },
    "ALMACENISTA": {
        "display_name": "Almacenista",
        "description": "Gestión de inventario y productos. Control de stock y movimientos.",
        "permissions": [
            # Productos - COMPLETO
            "productos.create", "productos.read", "productos.update", "productos.delete",
            "products.create", "products.read", "products.update", "products.delete",
            "inventario.manage",
            # Ver operaciones
            "compras.read", "purchases.read",
            "sales.read",
            # Otros - Solo lectura
            "proveedores.read",
            "sucursales.read",
        ]
    }
}


async def create_all_roles():
    """Crear todos los roles con sus permisos correspondientes"""
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 70)
            print("🎭 CREACIÓN DE ROLES DEL SISTEMA")
            print("=" * 70)
            print()

            # Obtener todos los permisos disponibles
            result = await session.execute(select(PermissionModel))
            all_permissions = {perm.name: perm.id for perm in result.scalars().all()}

            print(f"✓ Se encontraron {len(all_permissions)} permisos en la base de datos\n")

            for role_name, role_config in ROLES_CONFIG.items():
                print(f"📋 Procesando rol: {role_name}")
                print(f"   Nombre: {role_config['display_name']}")
                print(f"   Descripción: {role_config['description']}")

                # Verificar si el rol ya existe
                result = await session.execute(
                    select(RoleModel).where(RoleModel.name == role_name)
                )
                existing_role = result.scalar_one_or_none()

                if existing_role:
                    role = existing_role
                    print(f"   ✓ Rol ya existe (ID: {role.id})")
                else:
                    # Crear el rol
                    role = RoleModel(
                        name=role_name,
                        display_name=role_config["display_name"],
                        description=role_config["description"],
                        is_active=True,
                        is_system=True
                    )
                    session.add(role)
                    await session.flush()
                    print(f"   ✅ Rol creado (ID: {role.id})")

                # Obtener permisos ya asignados
                result = await session.execute(
                    select(role_permissions.c.permission_id).where(
                        role_permissions.c.role_id == role.id
                    )
                )
                existing_permission_ids = {row[0] for row in result.fetchall()}

                # Determinar qué permisos asignar
                permissions_to_assign = []

                if role_config["permissions"] == "*.*":
                    # ADMIN - Todos los permisos
                    permissions_to_assign = list(all_permissions.values())
                    print(f"   → Asignando TODOS los permisos (wildcard)")
                else:
                    # Otros roles - Permisos específicos
                    for perm_name in role_config["permissions"]:
                        if perm_name in all_permissions:
                            permissions_to_assign.append(all_permissions[perm_name])
                        else:
                            print(f"   ⚠️  Permiso no encontrado: {perm_name}")

                # Asignar permisos faltantes
                new_assignments = 0
                for perm_id in permissions_to_assign:
                    if perm_id not in existing_permission_ids:
                        await session.execute(
                            insert(role_permissions).values(
                                role_id=role.id,
                                permission_id=perm_id
                            )
                        )
                        new_assignments += 1

                total_permissions = len(existing_permission_ids) + new_assignments

                if new_assignments > 0:
                    print(f"   ✅ Se asignaron {new_assignments} permisos nuevos")

                print(f"   📊 Total de permisos: {total_permissions}")
                print()

            await session.commit()

            print("=" * 70)
            print("✅ TODOS LOS ROLES HAN SIDO CREADOS Y CONFIGURADOS")
            print("=" * 70)
            print()
            print("📋 Resumen de roles creados:")
            for role_name, role_config in ROLES_CONFIG.items():
                print(f"   • {role_name}: {role_config['display_name']}")

        except Exception as e:
            await session.rollback()
            print(f"❌ Error: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(create_all_roles())
