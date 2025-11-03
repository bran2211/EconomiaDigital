#!/usr/bin/env python3
"""
Seeder para crear una caja de usuario para Branly Pixabaj (ID: 23022)
Uso: python seed_caja_usuario.py
"""

import asyncio
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import CajaModel, BranchModel, UserModel
from sqlalchemy import select


async def seed_caja_usuario():
    """Crear caja para el usuario Branly Pixabaj"""

    async with AsyncSessionLocal() as db:
        try:
            # Verificar que el usuario existe
            result = await db.execute(
                select(UserModel).where(UserModel.id == 23022)
            )
            user = result.scalar_one_or_none()

            if not user:
                print("❌ Error: No se encontró el usuario con ID 23022 (Branly Pixabaj)")
                return

            print(f"✓ Usuario encontrado: {user.first_name} {user.last_name} ({user.email})")

            # Verificar si ya tiene una caja
            result = await db.execute(
                select(CajaModel).where(
                    CajaModel.usuario_id == 23022,
                    CajaModel.deleted_at.is_(None)
                )
            )
            existing_caja = result.scalar_one_or_none()

            if existing_caja:
                print(f"⚠️  El usuario ya tiene una caja asignada:")
                print(f"   - ID: {existing_caja.id}")
                print(f"   - Código: {existing_caja.codigo}")
                print(f"   - Nombre: {existing_caja.nombre}")
                print(f"   - Activa: {'Sí' if existing_caja.activa else 'No'}")

                response = input("¿Desea crear otra caja para este usuario? (y/N): ")
                if response.lower() != 'y':
                    print("Operación cancelada.")
                    return

            # Obtener una sucursal activa (preferiblemente la principal)
            result = await db.execute(
                select(BranchModel).where(
                    BranchModel.is_active == True
                ).order_by(BranchModel.is_main.desc(), BranchModel.id.asc())
            )
            branch = result.scalars().first()

            if not branch:
                print("❌ Error: No hay sucursales activas disponibles")
                return

            print(f"✓ Sucursal seleccionada: {branch.name} (ID: {branch.id})")

            # Generar código único
            timestamp = datetime.now().strftime('%Y%m%d%H%M')
            codigo = f"BRAN-{timestamp}"

            # Verificar que el código no exista
            result = await db.execute(
                select(CajaModel).where(
                    CajaModel.codigo == codigo,
                    CajaModel.sucursal_id == branch.id,
                    CajaModel.deleted_at.is_(None)
                )
            )
            if result.scalar_one_or_none():
                codigo = f"BRAN-{timestamp}-2"

            # Datos de la caja
            caja_data = {
                "codigo": codigo,
                "nombre": "Caja Digital - Branly Pixabaj",
                "sucursal_id": branch.id,
                "usuario_id": 23022,
                "moneda": "GTQ",
                "saldo_inicial": Decimal("1000.00"),
                "saldo_actual": Decimal("1000.00"),
                "limite_efectivo": Decimal("50000.00"),
                "estado": "CERRADA",
                "correlativo_recibo": 1,
                "activa": True,
                "observaciones": "Caja digital creada para cuenta de usuario - Generada por seeder",
                "created_at": datetime.now(),
                "created_by": 23022  # Auto-creada por el mismo usuario
            }

            # Crear la caja
            caja = CajaModel(**caja_data)
            db.add(caja)
            await db.flush()  # Para obtener el ID

            # Confirmar transacción
            await db.commit()

            print(f"\n🎉 Caja creada exitosamente!")
            print(f"📊 Detalles de la caja:")
            print(f"   - ID: {caja.id}")
            print(f"   - Código: {caja.codigo}")
            print(f"   - Nombre: {caja.nombre}")
            print(f"   - Usuario: {user.first_name} {user.last_name} (ID: {user.id})")
            print(f"   - Sucursal: {branch.name} (ID: {branch.id})")
            print(f"   - Moneda: {caja.moneda}")
            print(f"   - Saldo inicial: Q{caja.saldo_inicial}")
            print(f"   - Estado: {caja.estado}")
            print(f"   - Activa: {'Sí' if caja.activa else 'No'}")

            print(f"\n🔗 Para probar el endpoint:")
            print(f"   GET /cajas/usuario/23022")
            print(f"   Debería retornar los datos de esta caja")

        except Exception as e:
            await db.rollback()
            print(f"❌ Error durante el seeding: {e}")
            raise


async def main():
    """Función principal"""
    print("🌱 Iniciando seeder de caja para usuario...")
    print("=" * 60)
    print("👤 Usuario objetivo: Branly Pixabaj (ID: 23022)")
    print("📧 Email: obran@pixal.com")
    print("👔 Rol: ADMIN")
    print("=" * 60)

    try:
        await seed_caja_usuario()
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())