#!/usr/bin/env python3
"""
Script para verificar permisos de usuarios específicos
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import UserModel, RoleModel, PermissionModel, role_permissions
from app.core.authorization_service import AuthorizationService
from sqlalchemy import select


async def test_user_permissions():
    """Verificar permisos de usuarios específicos"""
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 70)
            print("🔍 VERIFICACIÓN DE PERMISOS DE USUARIOS")
            print("=" * 70)
            print()

            # Usuarios a verificar
            test_emails = [
                "gerente@comprafacil.com",
                "ventas@compracil.com",
                "admin@comprafacil.com"
            ]

            auth_service = AuthorizationService(session)

            for email in test_emails:
                print(f"📧 Usuario: {email}")

                # Buscar usuario
                result = await session.execute(
                    select(UserModel).where(UserModel.email == email)
                )
                user = result.scalar_one_or_none()

                if not user:
                    print(f"   ❌ Usuario no encontrado\n")
                    continue

                print(f"   ID: {user.id}")
                print(f"   Nombre: {user.first_name} {user.last_name}")
                print(f"   Role ID: {user.role_id}")

                # Obtener rol
                if user.role_id:
                    result = await session.execute(
                        select(RoleModel).where(RoleModel.id == user.role_id)
                    )
                    role = result.scalar_one_or_none()
                    if role:
                        print(f"   Rol: {role.name} ({role.display_name})")

                        # Contar permisos del rol
                        result = await session.execute(
                            select(role_permissions.c.permission_id).where(
                                role_permissions.c.role_id == role.id
                            )
                        )
                        perm_ids = [row[0] for row in result.fetchall()]
                        print(f"   Permisos en rol: {len(perm_ids)}")

                # Usar AuthorizationService para obtener permisos
                from app.domain.entities.user import User
                user_entity = User(
                    id=user.id,
                    email=user.email,
                    username=user.username,
                    password_hash=user.password_hash,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    phone=user.phone,
                    role=user.role,
                    role_id=user.role_id,
                    is_active=user.is_active
                )

                permissions = await auth_service.get_user_permissions(user_entity)
                print(f"   ✅ Permisos obtenidos por AuthService: {len(permissions)}")

                if len(permissions) > 0:
                    # Mostrar algunos permisos de ejemplo
                    sample_perms = sorted(list(permissions))[:10]
                    print(f"   Ejemplos: {', '.join(sample_perms)}")

                    # Verificar permisos específicos que necesita el sidebar
                    key_permissions = [
                        "sales.read",
                        "sales.create",
                        "products.read",
                        "customers.read",
                        "reports.view",
                        "users.read",
                        "roles.read"
                    ]

                    print(f"\n   🔑 Permisos clave para sidebar:")
                    for perm in key_permissions:
                        has_it = perm in permissions
                        status = "✅" if has_it else "❌"
                        print(f"      {status} {perm}")
                else:
                    print(f"   ⚠️  NO TIENE PERMISOS!")

                print()

        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            raise


if __name__ == "__main__":
    asyncio.run(test_user_permissions())
