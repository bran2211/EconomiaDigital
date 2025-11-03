#!/usr/bin/env python3
"""
Script para actualizar roles de usuarios en el sistema.
Uso: python update_user_roles.py

Este script permite:
1. Listar todos los usuarios y sus roles actuales
2. Actualizar el rol de usuarios específicos
"""

import asyncio
import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import UserModel, RoleModel
from sqlalchemy import select


async def list_users():
    """Listar todos los usuarios con sus roles"""
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(
                select(UserModel, RoleModel)
                .join(RoleModel, UserModel.role_id == RoleModel.id)
                .order_by(UserModel.id)
            )
            users_with_roles = result.all()

            print("\n" + "=" * 80)
            print("USUARIOS EN EL SISTEMA")
            print("=" * 80)
            print(f"{'ID':<5} {'USERNAME':<20} {'EMAIL':<30} {'ROL ACTUAL':<15}")
            print("-" * 80)

            for user, role in users_with_roles:
                print(f"{user.id:<5} {user.username:<20} {user.email:<30} {role.name:<15}")

            print("=" * 80)
            print(f"Total de usuarios: {len(users_with_roles)}\n")

            return users_with_roles

        except Exception as e:
            print(f"❌ Error al listar usuarios: {e}")
            raise


async def get_roles():
    """Obtener todos los roles disponibles"""
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(RoleModel).order_by(RoleModel.id))
            roles = result.scalars().all()

            print("\n" + "=" * 80)
            print("ROLES DISPONIBLES EN EL SISTEMA")
            print("=" * 80)
            print(f"{'ID':<5} {'NOMBRE':<20} {'DESCRIPCIÓN':<50}")
            print("-" * 80)

            for role in roles:
                desc = role.description[:47] + "..." if role.description and len(role.description) > 50 else role.description or ""
                print(f"{role.id:<5} {role.name:<20} {desc:<50}")

            print("=" * 80)
            print(f"Total de roles: {len(roles)}\n")

            return {role.name: role.id for role in roles}

        except Exception as e:
            print(f"❌ Error al obtener roles: {e}")
            raise


async def update_user_role(user_id: int, new_role_name: str):
    """Actualizar el rol de un usuario"""
    async with AsyncSessionLocal() as db:
        try:
            # Obtener el rol por nombre
            result = await db.execute(
                select(RoleModel).where(RoleModel.name == new_role_name)
            )
            role = result.scalar_one_or_none()

            if not role:
                print(f"❌ Rol '{new_role_name}' no encontrado")
                return False

            # Obtener el usuario
            result = await db.execute(
                select(UserModel).where(UserModel.id == user_id)
            )
            user = result.scalar_one_or_none()

            if not user:
                print(f"❌ Usuario con ID {user_id} no encontrado")
                return False

            # Actualizar el rol
            old_role_result = await db.execute(
                select(RoleModel).where(RoleModel.id == user.role_id)
            )
            old_role = old_role_result.scalar_one()

            user.role_id = role.id
            await db.commit()

            print(f"✅ Usuario '{user.username}' actualizado: {old_role.name} → {role.name}")
            return True

        except Exception as e:
            await db.rollback()
            print(f"❌ Error al actualizar usuario {user_id}: {e}")
            return False


async def update_multiple_users(usernames: list[str], new_role_name: str):
    """Actualizar el rol de múltiples usuarios por username"""
    async with AsyncSessionLocal() as db:
        try:
            # Obtener el rol por nombre
            result = await db.execute(
                select(RoleModel).where(RoleModel.name == new_role_name)
            )
            role = result.scalar_one_or_none()

            if not role:
                print(f"❌ Rol '{new_role_name}' no encontrado")
                return

            print(f"\n🔄 Actualizando {len(usernames)} usuario(s) a rol '{new_role_name}'...\n")

            updated_count = 0
            not_found = []

            for username in usernames:
                # Obtener el usuario
                result = await db.execute(
                    select(UserModel).where(UserModel.username == username)
                )
                user = result.scalar_one_or_none()

                if not user:
                    not_found.append(username)
                    continue

                # Obtener rol anterior
                old_role_result = await db.execute(
                    select(RoleModel).where(RoleModel.id == user.role_id)
                )
                old_role = old_role_result.scalar_one()

                # Actualizar
                user.role_id = role.id
                print(f"  ✓ {username:<20} {old_role.name} → {role.name}")
                updated_count += 1

            await db.commit()

            print(f"\n✅ {updated_count} usuario(s) actualizado(s) exitosamente")

            if not_found:
                print(f"\n⚠️  Usuarios no encontrados: {', '.join(not_found)}")

        except Exception as e:
            await db.rollback()
            print(f"❌ Error al actualizar usuarios: {e}")
            raise


async def interactive_mode():
    """Modo interactivo para actualizar roles"""
    print("\n" + "=" * 80)
    print("🔐 ACTUALIZACIÓN DE ROLES DE USUARIOS")
    print("=" * 80)

    # Listar usuarios actuales
    await list_users()

    # Listar roles disponibles
    roles_map = await get_roles()

    print("\n📝 OPCIONES DE ACTUALIZACIÓN:")
    print("=" * 80)
    print("1. Actualizar un usuario específico por ID")
    print("2. Actualizar múltiples usuarios por username")
    print("3. Actualizar usuario por username")
    print("4. Salir")
    print("=" * 80)

    while True:
        choice = input("\nSelecciona una opción (1-4): ").strip()

        if choice == "1":
            try:
                user_id = int(input("Ingresa el ID del usuario: ").strip())
                print("\nRoles disponibles:", ", ".join(roles_map.keys()))
                role_name = input("Ingresa el nuevo rol: ").strip()

                if role_name in roles_map:
                    await update_user_role(user_id, role_name)
                else:
                    print(f"❌ Rol '{role_name}' no válido")
            except ValueError:
                print("❌ ID inválido")

        elif choice == "2":
            print("\nRoles disponibles:", ", ".join(roles_map.keys()))
            role_name = input("Ingresa el rol para asignar: ").strip()

            if role_name not in roles_map:
                print(f"❌ Rol '{role_name}' no válido")
                continue

            usernames_input = input("Ingresa los usernames separados por coma: ").strip()
            usernames = [u.strip() for u in usernames_input.split(",") if u.strip()]

            if usernames:
                await update_multiple_users(usernames, role_name)
            else:
                print("❌ No se ingresaron usernames válidos")

        elif choice == "3":
            username = input("Ingresa el username del usuario: ").strip()
            print("\nRoles disponibles:", ", ".join(roles_map.keys()))
            role_name = input("Ingresa el nuevo rol: ").strip()

            if role_name in roles_map:
                await update_multiple_users([username], role_name)
            else:
                print(f"❌ Rol '{role_name}' no válido")

        elif choice == "4":
            print("\n👋 Saliendo...\n")
            break

        else:
            print("❌ Opción inválida")

        # Preguntar si quiere continuar
        continue_choice = input("\n¿Deseas realizar otra actualización? (s/n): ").strip().lower()
        if continue_choice != "s":
            print("\n👋 Saliendo...\n")
            break


async def quick_update():
    """Modo rápido: actualizar usuarios específicos sin interacción"""
    print("\n" + "=" * 80)
    print("🔐 ACTUALIZACIÓN RÁPIDA DE ROLES")
    print("=" * 80)

    # PERSONALIZA AQUÍ LOS USUARIOS QUE QUIERES ACTUALIZAR
    # Formato: {"username": "NuevoRol"}
    USERS_TO_UPDATE = {
        # Ejemplo:
        # "admin": "Admin",
        # "manager1": "Manager",
        # "vendedor1": "Sales",
    }

    if not USERS_TO_UPDATE:
        print("\n⚠️  No hay usuarios configurados para actualizar en modo rápido.")
        print("Edita el script y agrega usuarios en la variable USERS_TO_UPDATE")
        return

    print(f"\nActualizando {len(USERS_TO_UPDATE)} usuario(s)...\n")

    for username, role_name in USERS_TO_UPDATE.items():
        await update_multiple_users([username], role_name)


async def main():
    """Función principal"""
    print("\n" + "=" * 80)
    print("🚀 SCRIPT DE ACTUALIZACIÓN DE ROLES")
    print("=" * 80)

    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "quick":
            await quick_update()
        elif mode == "list":
            await list_users()
            await get_roles()
        else:
            print(f"❌ Modo '{mode}' no reconocido")
            print("Modos disponibles: quick, list")
    else:
        # Modo interactivo por defecto
        await interactive_mode()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Operación cancelada por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"\n💥 Error fatal: {e}")
        sys.exit(1)
