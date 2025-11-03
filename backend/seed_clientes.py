#!/usr/bin/env python3
"""
Seeder para crear clientes de prueba en la base de datos
Uso: python seed_clientes.py
"""

import asyncio
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import ClienteModel, BranchModel
from sqlalchemy import select


async def seed_clientes():
    """Crear clientes de prueba"""
    
    async with AsyncSessionLocal() as db:
        try:
            # Verificar si ya existen clientes
            result = await db.execute(select(ClienteModel))
            existing_clientes = result.scalars().all()
            
            if existing_clientes:
                print(f"Ya existen {len(existing_clientes)} clientes en la base de datos.")
                response = input("¿Desea agregar más clientes de prueba? (y/N): ")
                if response.lower() != 'y':
                    print("Operación cancelada.")
                    return
            
            # Obtener sucursales disponibles
            result = await db.execute(
                select(BranchModel).where(BranchModel.is_active == True)
            )
            branches = result.scalars().all()
            
            if not branches:
                print("No hay sucursales activas disponibles. Creando clientes sin sucursal asignada.")
                branch_ids = [None]
            else:
                branch_ids = [branch.id for branch in branches]
                print(f"Sucursales disponibles: {[f'{b.name} (ID: {b.id})' for b in branches]}")
            
            # Datos de clientes de prueba
            clientes_data = [
                {
                    "nombres": "Juan Carlos",
                    "apellidos": "García López",
                    "email": "juan.garcia@email.com",
                    "telefono": "12345678",
                    "nit": "1234567-8",
                    "dpi": "1234567890123",
                    "fecha_nacimiento": date(1985, 5, 15),
                    "genero": "MASCULINO",
                    "tiene_credito": True,
                    "limite_credito": Decimal("50000.00"),
                    "plazo_max_meses": 12,
                    "score_riesgo": 75,
                    "lista_negra": False,
                    "is_status": True,
                    "sucursal_id": branch_ids[0] if branch_ids[0] else None
                },
                {
                    "nombres": "María Elena",
                    "apellidos": "Rodríguez Morales",
                    "email": "maria.rodriguez@email.com",
                    "telefono": "87654321",
                    "nit": "8765432-1",
                    "dpi": "9876543210987",
                    "fecha_nacimiento": date(1990, 8, 22),
                    "genero": "FEMENINO",
                    "tiene_credito": True,
                    "limite_credito": Decimal("75000.00"),
                    "plazo_max_meses": 18,
                    "score_riesgo": 85,
                    "lista_negra": False,
                    "is_status": True,
                    "sucursal_id": branch_ids[1] if len(branch_ids) > 1 else branch_ids[0]
                },
                {
                    "nombres": "Carlos Roberto",
                    "apellidos": "Mendoza Silva",
                    "email": "carlos.mendoza@email.com",
                    "telefono": "55667788",
                    "nit": "5566778-9",
                    "dpi": "5566778899001",
                    "fecha_nacimiento": date(1982, 12, 10),
                    "genero": "MASCULINO",
                    "tiene_credito": False,
                    "limite_credito": Decimal("0.00"),
                    "plazo_max_meses": 0,
                    "score_riesgo": 60,
                    "lista_negra": False,
                    "is_status": True,
                    "sucursal_id": branch_ids[2] if len(branch_ids) > 2 else branch_ids[0]
                },
                {
                    "nombres": "Ana Sofía",
                    "apellidos": "Pérez González",
                    "email": "ana.perez@email.com",
                    "telefono": "99887766",
                    "nit": "9988776-5",
                    "dpi": "9988776655443",
                    "fecha_nacimiento": date(1995, 3, 8),
                    "genero": "FEMENINO",
                    "tiene_credito": True,
                    "limite_credito": Decimal("30000.00"),
                    "plazo_max_meses": 6,
                    "score_riesgo": 70,
                    "lista_negra": False,
                    "is_status": True,
                    "sucursal_id": branch_ids[3] if len(branch_ids) > 3 else branch_ids[0]
                },
                {
                    "nombres": "Pedro Luis",
                    "apellidos": "Hernández Castro",
                    "email": "pedro.hernandez@email.com",
                    "telefono": "44332211",
                    "nit": "4433221-1",
                    "dpi": "4433221100998",
                    "fecha_nacimiento": date(1978, 7, 25),
                    "genero": "MASCULINO",
                    "tiene_credito": False,
                    "limite_credito": Decimal("0.00"),
                    "plazo_max_meses": 0,
                    "score_riesgo": 45,
                    "lista_negra": True,
                    "is_status": True,
                    "sucursal_id": branch_ids[4] if len(branch_ids) > 4 else branch_ids[0]
                },
                {
                    "nombres": "Lucía Patricia",
                    "apellidos": "Vásquez Ruiz",
                    "email": "lucia.vasquez@email.com",
                    "telefono": "66778899",
                    "nit": "6677889-9",
                    "dpi": "6677889900112",
                    "fecha_nacimiento": date(1987, 11, 14),
                    "genero": "FEMENINO",
                    "tiene_credito": True,
                    "limite_credito": Decimal("100000.00"),
                    "plazo_max_meses": 15,
                    "score_riesgo": 90,
                    "lista_negra": False,
                    "is_status": True,
                    "sucursal_id": branch_ids[0] if branch_ids[0] else None
                },
                {
                    "nombres": "Roberto",
                    "apellidos": "Jiménez Flores",
                    "email": None,  # Cliente sin email
                    "telefono": "33445566",
                    "nit": "CF",  # Consumidor final
                    "dpi": None,
                    "fecha_nacimiento": None,
                    "genero": "NO_ESPECIFICA",
                    "tiene_credito": False,
                    "limite_credito": Decimal("0.00"),
                    "plazo_max_meses": 0,
                    "score_riesgo": 50,
                    "lista_negra": False,
                    "is_status": True,
                    "sucursal_id": branch_ids[1] if len(branch_ids) > 1 else branch_ids[0]
                },
                {
                    "nombres": "Carmen Rosa",
                    "apellidos": "Montoya Aguilar",
                    "email": "carmen.montoya@email.com",
                    "telefono": "77889900",
                    "nit": "7788990-0",
                    "dpi": "7788990011223",
                    "fecha_nacimiento": date(1992, 6, 3),
                    "genero": "FEMENINO",
                    "tiene_credito": False,
                    "limite_credito": Decimal("0.00"),
                    "plazo_max_meses": 0,
                    "score_riesgo": 55,
                    "lista_negra": False,
                    "is_status": False,  # Cliente inactivo
                    "sucursal_id": branch_ids[2] if len(branch_ids) > 2 else branch_ids[0]
                }
            ]
            
            # Crear clientes
            created_count = 0
            for cliente_data in clientes_data:
                try:
                    # Generar código único
                    cliente_data["codigo"] = f"CLI{datetime.now().strftime('%Y%m%d')}{created_count + 1:03d}"
                    
                    # Generar nombre completo
                    cliente_data["nombre_completo"] = f"{cliente_data['nombres']} {cliente_data['apellidos']}"
                    
                    # Agregar timestamps
                    cliente_data["created_at"] = datetime.now()
                    
                    # Crear cliente
                    cliente = ClienteModel(**cliente_data)
                    db.add(cliente)
                    await db.flush()  # Para obtener el ID
                    
                    created_count += 1
                    print(f"✓ Cliente creado: {cliente.nombre_completo} (ID: {cliente.id}, Código: {cliente.codigo})")
                    
                except Exception as e:
                    print(f"✗ Error creando cliente {cliente_data['nombres']} {cliente_data['apellidos']}: {e}")
                    continue
            
            # Confirmar transacción
            await db.commit()
            
            print(f"\n🎉 Seeder completado exitosamente!")
            print(f"📊 Clientes creados: {created_count}")
            print(f"📋 Total de clientes en DB: {len(existing_clientes) + created_count}")
            
        except Exception as e:
            await db.rollback()
            print(f"❌ Error durante el seeding: {e}")
            raise


async def main():
    """Función principal"""
    print("🌱 Iniciando seeder de clientes...")
    print("=" * 50)
    
    try:
        await seed_clientes()
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())