#!/usr/bin/env python3
"""Actualizar el campo role legacy para que coincida con role_id"""
import asyncio
from sqlalchemy import select, update
from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import UserModel
from app.domain.entities.user import UserRole


async def fix_user_roles():
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 60)
            print("🔧 ACTUALIZANDO CAMPO ROLE LEGACY")
            print("=" * 60)

            # Actualizar usuario admin
            result = await session.execute(
                update(UserModel)
                .where(UserModel.username == "admin")
                .values(role=UserRole.ADMIN)
            )

            print(f"✅ Usuario admin actualizado a role=ADMIN")

            await session.commit()

            # Verificar
            result = await session.execute(
                select(UserModel).where(UserModel.username == "admin")
            )
            user = result.scalar_one()

            print(f"\n📊 Estado del usuario admin:")
            print(f"   Username: {user.username}")
            print(f"   Role (legacy): {user.role}")
            print(f"   Role ID (nuevo): {user.role_id}")

            print("\n" + "=" * 60)
            print("✅ PROCESO COMPLETADO")
            print("=" * 60)

        except Exception as e:
            await session.rollback()
            print(f"❌ ERROR: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(fix_user_roles())
