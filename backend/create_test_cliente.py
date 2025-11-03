#!/usr/bin/env python3
"""Script para crear un cliente de prueba con autenticación"""
import asyncio
import bcrypt
from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import ClienteModel


def hash_password(password: str) -> str:
    """Hashea una contraseña usando bcrypt"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


async def create_test_cliente():
    """Crear cliente de prueba con contraseña"""
    async with AsyncSessionLocal() as session:
        try:
            # Buscar si ya existe
            from sqlalchemy import select
            result = await session.execute(
                select(ClienteModel).where(ClienteModel.email == "cliente@test.com")
            )
            exists = result.scalar_one_or_none()

            if exists:
                print("✓ Cliente de prueba ya existe: cliente@test.com")
                print("  Password: password123")
                return

            # Crear cliente de prueba
            cliente = ClienteModel(
                codigo="CLI-TEST-001",
                nombres="Cliente",
                apellidos="De Prueba",
                nombre_completo="Cliente De Prueba",
                email="cliente@test.com",
                telefono="12345678",
                email_verified=True,
                password_hash=hash_password("password123"),
                login_attempts=0,
                is_status=True
            )

            session.add(cliente)
            await session.commit()

            print("=" * 60)
            print("✅ CLIENTE DE PRUEBA CREADO")
            print("=" * 60)
            print(f"Email: cliente@test.com")
            print(f"Password: password123")
            print("=" * 60)

        except Exception as e:
            await session.rollback()
            print(f"❌ ERROR: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(create_test_cliente())
