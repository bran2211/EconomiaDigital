#!/usr/bin/env python3
"""
Script para agregar usuarios de prueba rápida (10,000 usuarios)
"""

import asyncio
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from random import choice, randint
import logging

# Add the parent directory to sys.path to import our app modules
sys.path.append(str(Path(__file__).parent.parent))

from app.core.auth_service import auth_service
from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import UserModel, UserRole

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Pre-hash de contraseña para eficiencia
PASSWORD_HASH = auth_service.get_password_hash("password123")

# Datos más simples para velocidad
NOMBRES_SIMPLES = ["Ana", "Carlos", "María", "José", "Luis", "Carmen", "David", "Sara"]
APELLIDOS_SIMPLES = ["García", "López", "Martín", "Pérez", "González", "Ruiz"]
ROLES = [UserRole.SALES, UserRole.MANAGER, UserRole.ADMIN]

async def create_test_users(count: int = 10000, batch_size: int = 500):
    """Crea usuarios de prueba rápidamente"""
    
    logger.info(f"🚀 Creando {count:,} usuarios de prueba en lotes de {batch_size}")
    start_time = time.time()
    
    total_batches = (count + batch_size - 1) // batch_size
    
    for batch_num in range(total_batches):
        batch_start = batch_num * batch_size
        current_batch_size = min(batch_size, count - batch_start)
        
        users = []
        for i in range(current_batch_size):
            user_id = batch_start + i
            
            # Datos simples
            nombre = choice(NOMBRES_SIMPLES)
            apellido = choice(APELLIDOS_SIMPLES)
            
            user = UserModel(
                email=f"test.user.{user_id:06d}@prueba.com",
                username=f"test_{user_id:06d}",
                password_hash=PASSWORD_HASH,  # Pre-calculado
                first_name=nombre,
                last_name=apellido,
                phone=f"+502 {randint(1000, 9999)}-{randint(1000, 9999)}",
                role=choice(ROLES),
                is_active=True,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            users.append(user)
        
        # Insertar lote
        async with AsyncSessionLocal() as session:
            try:
                session.add_all(users)
                await session.commit()
                
                elapsed = time.time() - start_time
                users_created = (batch_num + 1) * batch_size
                rate = users_created / elapsed if elapsed > 0 else 0
                
                logger.info(f"Lote {batch_num + 1}/{total_batches} - {users_created:,} usuarios - {rate:.0f} usuarios/seg")
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error en lote {batch_num + 1}: {e}")
                raise
    
    elapsed = time.time() - start_time
    rate = count / elapsed
    logger.info(f"✅ Completado: {count:,} usuarios en {elapsed:.1f}s ({rate:.0f} usuarios/seg)")

async def check_user_count():
    """Verifica el número de usuarios"""
    async with AsyncSessionLocal() as session:
        try:
            from sqlalchemy import text
            result = await session.execute(text("SELECT COUNT(*) FROM users"))
            count = result.scalar()
            logger.info(f"Total usuarios en BD: {count:,}")
            return count
        except Exception as e:
            logger.error(f"Error: {e}")
            return 0

async def main():
    """Función principal"""
    logger.info("🧪 Script de prueba de usuarios")
    
    # Contar usuarios actuales
    initial_count = await check_user_count()
    
    # Crear usuarios de prueba
    await create_test_users(count=10000, batch_size=500)
    
    # Verificar resultado
    final_count = await check_user_count()
    added = final_count - initial_count
    
    logger.info(f"🎉 Usuarios agregados: {added:,}")
    logger.info(f"🎉 Total usuarios: {final_count:,}")

if __name__ == "__main__":
    asyncio.run(main())