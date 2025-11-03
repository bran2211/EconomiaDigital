#!/usr/bin/env python3
"""
Script para verificar y crear usuario por defecto para ventas online.
"""

import asyncio
import sys
import os

# Agregar el directorio app al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

async def check_and_fix_users():
    """Verificar y crear/activar usuario por defecto."""

    engine = create_async_engine('mysql+aiomysql://ecommerce:45218450@localhost:3306/ecommerce_db')
    async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session_maker() as session:
        print("🔍 Verificando usuarios existentes...")

        # Verificar usuarios activos
        result = await session.execute(text("""
            SELECT id, username, first_name, last_name, is_active, deleted_at
            FROM users
            ORDER BY id ASC
            LIMIT 10
        """))

        users = result.fetchall()
        print(f"📊 Usuarios encontrados: {len(users)}")
        print("-" * 70)

        for user in users:
            status = "✅ Activo" if user.is_active and user.deleted_at is None else "❌ Inactivo/Eliminado"
            print(f"ID: {user.id:2} | {user.username:15} | {user.first_name} {user.last_name} | {status}")

        # Verificar específicamente ID 1
        result1 = await session.execute(text("""
            SELECT id, username, first_name, last_name, is_active, deleted_at
            FROM users
            WHERE id = 1
        """))

        user1 = result1.fetchone()
        if user1:
            print(f"\n🎯 Usuario ID 1: {user1.username} | Activo: {user1.is_active} | Eliminado: {user1.deleted_at}")

            # Si existe pero no está activo, activarlo
            if not user1.is_active or user1.deleted_at is not None:
                print("\n🔧 Activando usuario ID 1...")
                await session.execute(text("""
                    UPDATE users
                    SET is_active = 1, deleted_at = NULL, updated_at = NOW()
                    WHERE id = 1
                """))
                await session.commit()
                print("✅ Usuario ID 1 activado")
            else:
                print("✅ Usuario ID 1 ya está activo")
        else:
            print("\n❌ Usuario ID 1 no existe")

            # Crear usuario por defecto
            print("\n🔧 Creando usuario por defecto para ventas online...")
            await session.execute(text("""
                INSERT INTO users (username, first_name, last_name, email, password_hash, is_active, created_at)
                VALUES ('sistema_online', 'Sistema', 'Online', 'sistema@comprafacil.gt', 'hashed_password', 1, NOW())
            """))
            await session.commit()
            print("✅ Usuario sistema_online creado")

        # Verificar también sucursal y caja
        print("\n🔍 Verificando sucursal ID 1...")
        result_branch = await session.execute(text("""
            SELECT id, name, is_active FROM branches WHERE id = 1
        """))
        branch1 = result_branch.fetchone()

        if branch1:
            print(f"✅ Sucursal ID 1: {branch1.name} | Activo: {branch1.is_active}")
            if not branch1.is_active:
                await session.execute(text("UPDATE branches SET is_active = 1 WHERE id = 1"))
                await session.commit()
                print("✅ Sucursal ID 1 activada")
        else:
            print("❌ Sucursal ID 1 no existe, creando...")
            await session.execute(text("""
                INSERT INTO branches (name, address, phone, is_active, created_at)
                VALUES ('Sucursal Principal', 'Guatemala', '555-0000', 1, NOW())
            """))
            await session.commit()
            print("✅ Sucursal principal creada")

        print("\n🔍 Verificando caja ID 1...")
        result_caja = await session.execute(text("""
            SELECT id, nombre, activa, estado FROM cajas WHERE id = 1
        """))
        caja1 = result_caja.fetchone()

        if caja1:
            print(f"✅ Caja ID 1: {caja1.nombre} | Activa: {caja1.activa} | Estado: {caja1.estado}")
            if not caja1.activa or caja1.estado != 'ABIERTA':
                await session.execute(text("""
                    UPDATE cajas
                    SET activa = 1, estado = 'ABIERTA'
                    WHERE id = 1
                """))
                await session.commit()
                print("✅ Caja ID 1 activada y abierta")
        else:
            print("❌ Caja ID 1 no existe, creando...")
            await session.execute(text("""
                INSERT INTO cajas (nombre, sucursal_id, activa, estado, saldo_inicial, saldo_actual, created_at)
                VALUES ('Caja Online', 1, 1, 'ABIERTA', 0, 0, NOW())
            """))
            await session.commit()
            print("✅ Caja online creada")

if __name__ == "__main__":
    print("🛒 CompraFácil - Verificación de Usuario por Defecto")
    print("=" * 60)

    try:
        asyncio.run(check_and_fix_users())
        print("\n✨ Proceso completado exitosamente")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)