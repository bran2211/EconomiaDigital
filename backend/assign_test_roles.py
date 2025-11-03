#!/usr/bin/env python3
"""
Script para asignar roles diferentes a usuarios de prueba
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import UserModel, RoleModel
from sqlalchemy import select, update


async def assign_test_roles():
    """Asignar diferentes roles a usuarios para pruebas"""
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 70)
            print("👥 ASIGNACIÓN DE ROLES A USUARIOS DE PRUEBA")
            print("=" * 70)
            print()

            # Obtener todos los roles
            result = await session.execute(select(RoleModel))
            roles = {role.name.upper(): role.id for role in result.scalars().all()}

            print(f"✓ Roles disponibles: {', '.join(roles.keys())}\n")

            # Obtener todos los usuarios
            result = await session.execute(select(UserModel))
            users = list(result.scalars().all())

            print(f"✓ Total de usuarios encontrados: {len(users)}\n")

            if len(users) == 0:
                print("⚠️  No hay usuarios en la base de datos")
                return

            # Asignación de roles según estrategia:
            # - Primer usuario: admin (mantener)
            # - Segundo usuario: GERENTE
            # - Tercer usuario: sales (vendedor)
            # - Cuarto usuario: COMPRADOR
            # - Quinto usuario: ALMACENISTA
            # - Resto: sales por defecto

            role_assignment = [
                ("ADMIN", "Administrador del sistema"),
                ("GERENTE", "Gerente de operaciones"),
                ("VENDEDOR", "Vendedor"),
                ("COMPRADOR", "Comprador"),
                ("ALMACENISTA", "Almacenista"),
            ]

            for idx, user in enumerate(users):
                # Determinar qué rol asignar
                if idx < len(role_assignment):
                    role_name, role_desc = role_assignment[idx]
                else:
                    role_name, role_desc = "VENDEDOR", "Vendedor (por defecto)"

                role_id = roles.get(role_name)

                if not role_id:
                    print(f"⚠️  Rol '{role_name}' no encontrado, omitiendo usuario {user.email}")
                    continue

                # Actualizar usuario con el rol
                await session.execute(
                    update(UserModel)
                    .where(UserModel.id == user.id)
                    .values(role_id=role_id)
                )

                print(f"✅ Usuario {idx + 1}: {user.email}")
                print(f"   Nombre: {user.first_name} {user.last_name}")
                print(f"   Rol asignado: {role_name} ({role_desc})")
                print(f"   Role ID: {role_id}")
                print()

            await session.commit()

            print("=" * 70)
            print("✅ ROLES ASIGNADOS CORRECTAMENTE")
            print("=" * 70)
            print()
            print("📋 Resumen de asignaciones:")
            print(f"   • Total de usuarios actualizados: {len(users)}")
            print()
            print("🔐 Puedes iniciar sesión con diferentes usuarios para probar:")
            print("   1. Usuario ADMIN - Verá todas las opciones del sidebar")
            print("   2. Usuario GERENTE - Verá opciones operativas (sin usuarios/roles)")
            print("   3. Usuario VENDEDOR - Solo opciones de ventas")
            print("   4. Usuario COMPRADOR - Solo opciones de compras")
            print("   5. Usuario ALMACENISTA - Solo opciones de inventario")

        except Exception as e:
            await session.rollback()
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            raise


if __name__ == "__main__":
    asyncio.run(assign_test_roles())
