#!/usr/bin/env python3
"""
Script para poblar la base de datos con 1 millón de usuarios de prueba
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

# Datos de ejemplo para generar usuarios realistas
NOMBRES = [
    "Ana", "Carlos", "María", "José", "Luis", "Carmen", "Francisco", "Isabel",
    "Antonio", "Dolores", "Manuel", "Pilar", "David", "Teresa", "Jesús", "Rosa",
    "Daniel", "Cristina", "Miguel", "Patricia", "Rafael", "Laura", "Javier", "Marta",
    "Alejandro", "Elena", "Fernando", "Sara", "Sergio", "Lucía", "Pablo", "Andrea",
    "Jorge", "Silvia", "Alberto", "Mónica", "Adrián", "Natalia", "Rubén", "Eva",
    "Diego", "Beatriz", "Iván", "Alicia", "Óscar", "Noelia", "Raúl", "Susana",
    "Víctor", "Irene", "Gabriel", "Rocío", "Gonzalo", "Nuria", "Marcos", "Amparo"
]

APELLIDOS = [
    "García", "González", "Rodríguez", "Fernández", "López", "Martínez", "Sánchez", "Pérez",
    "Martín", "Gómez", "Jiménez", "Hernández", "Ruiz", "Díaz", "Moreno", "Muñoz",
    "Álvarez", "Romero", "Gutiérrez", "Navarro", "Torres", "Domínguez", "Gil", "Vázquez",
    "Serrano", "Blanco", "Suárez", "Castro", "Ortega", "Delgado", "Ramírez", "Morales",
    "Iglesias", "Vargas", "Herrera", "Méndez", "Cruz", "Medina", "Flores", "Castillo",
    "Jiménez", "Peña", "León", "Marín", "Cabrera", "Gallego", "Calvo", "Vega",
    "Campos", "Reyes", "Santos", "Cortés", "Guerrero", "Lozano", "Cano", "Prieto"
]

DOMINIOS_EMAIL = [
    "gmail.com", "hotmail.com", "yahoo.com", "outlook.com", "correo.com",
    "email.com", "mail.com", "live.com", "msn.com", "aol.com"
]

ROLES = [UserRole.SALES, UserRole.MANAGER, UserRole.ADMIN]

async def generate_user_batch(batch_start: int, batch_size: int) -> list[UserModel]:
    """Genera un lote de usuarios"""
    users = []
    
    for i in range(batch_start, batch_start + batch_size):
        # Generar datos aleatorios
        nombre = choice(NOMBRES)
        apellido = choice(APELLIDOS)
        
        # Crear email y username únicos
        username = f"user_{i:07d}"  # user_0000001, user_0000002, etc.
        email = f"{nombre.lower()}.{apellido.lower()}{i}@{choice(DOMINIOS_EMAIL)}"
        
        # Teléfono guatemalteco aleatorio
        phone = f"+502 {randint(1000, 9999)}-{randint(1000, 9999)}"
        
        # Rol aleatorio con peso (más vendedores que gerentes/admins)
        weights = [0.8, 0.15, 0.05]  # 80% sales, 15% manager, 5% admin
        role = choice(ROLES) if randint(1, 100) <= 20 else UserRole.SALES
        
        # Estado activo aleatorio (90% activos)
        is_active = randint(1, 100) <= 90
        
        # Fecha de creación aleatoria en los últimos 2 años
        days_ago = randint(1, 730)  # 2 años = ~730 días
        created_at = datetime.utcnow() - timedelta(days=days_ago)
        
        # Hash de contraseña (misma para todos para eficiencia)
        password_hash = auth_service.get_password_hash("password123")
        
        user = UserModel(
            email=email,
            username=username,
            password_hash=password_hash,
            first_name=nombre,
            last_name=apellido,
            phone=phone,
            role=role,
            is_active=is_active,
            created_at=created_at,
            updated_at=created_at
        )
        
        users.append(user)
    
    return users

async def insert_users_batch(users: list[UserModel]) -> None:
    """Inserta un lote de usuarios en la base de datos"""
    async with AsyncSessionLocal() as session:
        try:
            session.add_all(users)
            await session.commit()
            logger.info(f"Insertado lote de {len(users)} usuarios")
        except Exception as e:
            await session.rollback()
            logger.error(f"Error insertando lote: {e}")
            raise

async def populate_million_users(total_users: int = 1000000, batch_size: int = 1000):
    """Pobla la base de datos con el número especificado de usuarios"""
    
    logger.info(f"Iniciando inserción de {total_users:,} usuarios en lotes de {batch_size}")
    start_time = time.time()
    
    total_batches = (total_users + batch_size - 1) // batch_size
    
    for batch_num in range(total_batches):
        batch_start = batch_num * batch_size
        current_batch_size = min(batch_size, total_users - batch_start)
        
        if current_batch_size <= 0:
            break
            
        # Generar lote de usuarios
        logger.info(f"Generando lote {batch_num + 1}/{total_batches} (usuarios {batch_start + 1:,} - {batch_start + current_batch_size:,})")
        users = await generate_user_batch(batch_start, current_batch_size)
        
        # Insertar lote
        await insert_users_batch(users)
        
        # Mostrar progreso cada 10 lotes
        if (batch_num + 1) % 10 == 0:
            elapsed = time.time() - start_time
            progress = (batch_num + 1) / total_batches * 100
            users_inserted = (batch_num + 1) * batch_size
            rate = users_inserted / elapsed
            
            logger.info(f"Progreso: {progress:.1f}% - {users_inserted:,} usuarios - {rate:.0f} usuarios/seg")
    
    elapsed = time.time() - start_time
    rate = total_users / elapsed
    
    logger.info(f"✅ Completado: {total_users:,} usuarios insertados en {elapsed:.1f} segundos ({rate:.0f} usuarios/seg)")

async def check_current_user_count():
    """Verifica el número actual de usuarios en la base de datos"""
    async with AsyncSessionLocal() as session:
        try:
            from sqlalchemy import text
            result = await session.execute(text("SELECT COUNT(*) FROM users"))
            count = result.scalar()
            logger.info(f"Usuarios actuales en la base de datos: {count:,}")
            return count
        except Exception as e:
            logger.error(f"Error verificando usuarios: {e}")
            return 0

async def main():
    """Función principal"""
    logger.info("🚀 Iniciando script de población de usuarios")
    
    # Verificar usuarios actuales
    current_count = await check_current_user_count()
    
    if current_count > 0:
        logger.warning(f"⚠️  Ya existen {current_count:,} usuarios en la base de datos")
        response = input("¿Deseas continuar y agregar más usuarios? (y/N): ").lower()
        if response not in ['y', 'yes', 'sí', 's']:
            logger.info("Operación cancelada")
            return
    
    try:
        # Poblar con 1 millón de usuarios
        await populate_million_users(total_users=1000000, batch_size=1000)
        
        # Verificar el resultado final
        final_count = await check_current_user_count()
        logger.info(f"🎉 Proceso completado. Total de usuarios: {final_count:,}")
        
    except Exception as e:
        logger.error(f"❌ Error durante la población: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())