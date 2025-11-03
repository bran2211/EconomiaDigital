import asyncio
import random
from datetime import datetime, date
from decimal import Decimal
from typing import List

from app.core.database import AsyncSessionLocal
from app.domain.entities.cliente import Cliente, GeneroEnum
from app.infrastructure.repositories.cliente_repository_impl import ClienteRepositoryImpl
from app.infrastructure.repositories.branch_repository_impl import BranchRepositoryImpl
from app.infrastructure.repositories.user_repository_impl import UserRepositoryImpl


class ClienteSeeder:
    def __init__(self):
        self.clientes_data = [
            {
                "nombres": "María Elena",
                "apellidos": "García López",
                "email": "maria.garcia@gmail.com",
                "telefono": "45123456",
                "nit": "1234567-8",
                "dpi": "1234567890123",
                "fecha_nacimiento": date(1985, 3, 15),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": True,
                "limite_credito": Decimal('5000.00'),
                "plazo_max_meses": 12,
                "score_riesgo": 85
            },
            {
                "nombres": "Carlos Roberto",
                "apellidos": "Morales Hernández",
                "email": "carlos.morales@outlook.com",
                "telefono": "56789012",
                "nit": "2345678-9",
                "dpi": "2345678901234",
                "fecha_nacimiento": date(1978, 8, 22),
                "genero": GeneroEnum.MASCULINO,
                "tiene_credito": True,
                "limite_credito": Decimal('8000.00'),
                "plazo_max_meses": 18,
                "score_riesgo": 92
            },
            {
                "nombres": "Ana Patricia",
                "apellidos": "Rodríguez Castillo",
                "email": "ana.rodriguez@yahoo.com",
                "telefono": "34567890",
                "nit": "3456789-0",
                "dpi": "3456789012345",
                "fecha_nacimiento": date(1990, 12, 5),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": False,
                "limite_credito": Decimal('0.00'),
                "plazo_max_meses": 0,
                "score_riesgo": 60
            },
            {
                "nombres": "Luis Fernando",
                "apellidos": "Pérez González",
                "email": "luis.perez@gmail.com",
                "telefono": "67890123",
                "nit": "4567890-1",
                "dpi": "4567890123456",
                "fecha_nacimiento": date(1975, 6, 18),
                "genero": GeneroEnum.MASCULINO,
                "tiene_credito": True,
                "limite_credito": Decimal('12000.00'),
                "plazo_max_meses": 15,
                "score_riesgo": 78
            },
            {
                "nombres": "Sandra Marisol",
                "apellidos": "Vásquez Torres",
                "email": "sandra.vasquez@hotmail.com",
                "telefono": "78901234",
                "nit": "CF",
                "dpi": "5678901234567",
                "fecha_nacimiento": date(1992, 4, 10),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": False,
                "limite_credito": Decimal('0.00'),
                "plazo_max_meses": 0,
                "score_riesgo": 45
            },
            {
                "nombres": "Jorge Alberto",
                "apellidos": "Ramírez Silva",
                "email": "jorge.ramirez@gmail.com",
                "telefono": "89012345",
                "nit": "5678901-2",
                "dpi": "6789012345678",
                "fecha_nacimiento": date(1988, 9, 25),
                "genero": GeneroEnum.MASCULINO,
                "tiene_credito": True,
                "limite_credito": Decimal('3000.00'),
                "plazo_max_meses": 6,
                "score_riesgo": 65
            },
            {
                "nombres": "Carmen Rosa",
                "apellidos": "Méndez Flores",
                "email": "carmen.mendez@outlook.com",
                "telefono": "90123456",
                "nit": "6789012-3",
                "dpi": "7890123456789",
                "fecha_nacimiento": date(1983, 11, 8),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": True,
                "limite_credito": Decimal('7500.00'),
                "plazo_max_meses": 12,
                "score_riesgo": 88
            },
            {
                "nombres": "Roberto Carlos",
                "apellidos": "Jiménez Morales",
                "email": "roberto.jimenez@yahoo.com",
                "telefono": "01234567",
                "nit": "7890123-4",
                "dpi": "8901234567890",
                "fecha_nacimiento": date(1995, 1, 30),
                "genero": GeneroEnum.MASCULINO,
                "tiene_credito": False,
                "limite_credito": Decimal('0.00'),
                "plazo_max_meses": 0,
                "score_riesgo": 55
            },
            {
                "nombres": "Claudia Esperanza",
                "apellidos": "Gutiérrez Reyes",
                "email": "claudia.gutierrez@gmail.com",
                "telefono": "12345670",
                "nit": "8901234-5",
                "dpi": "9012345678901",
                "fecha_nacimiento": date(1987, 7, 12),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": True,
                "limite_credito": Decimal('4500.00'),
                "plazo_max_meses": 9,
                "score_riesgo": 72
            },
            {
                "nombres": "Miguel Ángel",
                "apellidos": "Cruz Sandoval",
                "email": "miguel.cruz@hotmail.com",
                "telefono": "23456701",
                "nit": "CF",
                "dpi": "0123456789012",
                "fecha_nacimiento": date(1991, 2, 20),
                "genero": GeneroEnum.MASCULINO,
                "tiene_credito": False,
                "limite_credito": Decimal('0.00'),
                "plazo_max_meses": 0,
                "score_riesgo": 40
            },
            {
                "nombres": "Silvia Elizabeth",
                "apellidos": "Vargas Ortega",
                "email": "silvia.vargas@gmail.com",
                "telefono": "34567012",
                "nit": "9012345-6",
                "dpi": "1234567890124",
                "fecha_nacimiento": date(1980, 5, 7),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": True,
                "limite_credito": Decimal('6000.00'),
                "plazo_max_meses": 12,
                "score_riesgo": 81
            },
            {
                "nombres": "Oscar René",
                "apellidos": "Campos Aguilar",
                "email": "oscar.campos@outlook.com",
                "telefono": "45670123",
                "nit": "0123456-7",
                "dpi": "2345678901235",
                "fecha_nacimiento": date(1976, 10, 14),
                "genero": GeneroEnum.MASCULINO,
                "tiene_credito": True,
                "limite_credito": Decimal('15000.00'),
                "plazo_max_meses": 18,
                "score_riesgo": 95
            },
            {
                "nombres": "Rosa María",
                "apellidos": "Escobar Díaz",
                "email": "rosa.escobar@yahoo.com",
                "telefono": "56701234",
                "nit": "1234568-8",
                "dpi": "3456789012346",
                "fecha_nacimiento": date(1989, 8, 3),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": False,
                "limite_credito": Decimal('0.00'),
                "plazo_max_meses": 0,
                "score_riesgo": 50
            },
            {
                "nombres": "Fernando José",
                "apellidos": "Luna Herrera",
                "email": "fernando.luna@gmail.com",
                "telefono": "67012345",
                "nit": "2345679-9",
                "dpi": "4567890123457",
                "fecha_nacimiento": date(1993, 12, 16),
                "genero": GeneroEnum.MASCULINO,
                "tiene_credito": False,
                "limite_credito": Decimal('0.00'),
                "plazo_max_meses": 0,
                "score_riesgo": 58
            },
            {
                "nombres": "Patricia Isabel",
                "apellidos": "Monterroso Paz",
                "email": "patricia.monterroso@hotmail.com",
                "telefono": "70123456",
                "nit": "3456780-0",
                "dpi": "5678901234568",
                "fecha_nacimiento": date(1984, 4, 28),
                "genero": GeneroEnum.FEMENINO,
                "tiene_credito": True,
                "limite_credito": Decimal('9000.00'),
                "plazo_max_meses": 15,
                "score_riesgo": 87
            }
        ]

    async def seed_clientes(self):
        """Create demo clients"""
        async with AsyncSessionLocal() as session:
            cliente_repository = ClienteRepositoryImpl(session)
            branch_repository = BranchRepositoryImpl(session)
            user_repository = UserRepositoryImpl(session)

            print("👥 Creando clientes de demostración...")

            # 1. Find main branch (Sucursal Matriz)
            main_branch = await branch_repository.get_by_name("Sucursal Matriz")
            if not main_branch:
                print("❌ No se encontró la sucursal matriz")
                print("   Por favor ejecuta primero el seeder de sucursales")
                return

            print(f"✓ Sucursal matriz encontrada: {main_branch.name} (ID: {main_branch.id})")

            # 2. Find admin user for created_by
            admin_user = await user_repository.get_by_email("admin@comprafacil.com")
            if not admin_user:
                print("⚠️  No se encontró el usuario admin, se creará sin created_by")
                created_by = None
            else:
                created_by = admin_user.id
                print(f"✓ Usuario admin encontrado: {admin_user.full_name} (ID: {admin_user.id})")

            created_count = 0
            skipped_count = 0

            for cliente_data in self.clientes_data:
                # Check if client already exists by email
                existing_cliente = await cliente_repository.get_by_email(cliente_data["email"])
                if existing_cliente:
                    print(f"   ⚠️  Cliente {cliente_data['nombres']} {cliente_data['apellidos']} ya existe, saltando...")
                    skipped_count += 1
                    continue

                # Create client entity using factory method
                cliente = Cliente.create_new(
                    nombres=cliente_data["nombres"],
                    apellidos=cliente_data["apellidos"],
                    telefono=cliente_data["telefono"],
                    email=cliente_data["email"],
                    nit=cliente_data["nit"],
                    dpi=cliente_data["dpi"],
                    fecha_nacimiento=cliente_data["fecha_nacimiento"],
                    genero=cliente_data["genero"],
                    sucursal_id=main_branch.id,
                    created_by=created_by
                )

                # Configure credit if applicable
                if cliente_data["tiene_credito"]:
                    cliente.actualizar_credito(
                        limite_credito=cliente_data["limite_credito"],
                        plazo_max_meses=cliente_data["plazo_max_meses"],
                        updated_by=created_by
                    )

                # Set custom score if different from default
                cliente.score_riesgo = cliente_data["score_riesgo"]
                cliente.created_at = datetime.utcnow()

                try:
                    # Save to database
                    created_cliente = await cliente_repository.create(cliente)
                    created_count += 1

                    print(f"   ✅ Creado: {created_cliente.nombre_completo} - {created_cliente.codigo}")
                    if created_cliente.tiene_credito:
                        print(f"      💳 Crédito: Q{created_cliente.limite_credito:,.2f} ({created_cliente.plazo_max_meses} meses)")

                except Exception as e:
                    print(f"   ❌ Error creando {cliente_data['nombres']} {cliente_data['apellidos']}: {e}")
                    continue

            await session.commit()

            print(f"\n🎉 Seeding de clientes completado!")
            print(f"   - Clientes creados: {created_count}")
            print(f"   - Clientes saltados: {skipped_count}")
            print(f"   - Total procesados: {len(self.clientes_data)}")

            # Show summary
            if created_count > 0:
                print(f"\n📊 Resumen:")
                clientes_con_credito = sum(1 for c in self.clientes_data
                                         if c["tiene_credito"] and c["email"] not in [
                                             existing.email for existing in await self._get_existing_emails(cliente_repository)
                                         ])
                print(f"   - Clientes con crédito: {clientes_con_credito}")
                print(f"   - Clientes sin crédito: {created_count - clientes_con_credito}")

    async def _get_existing_emails(self, cliente_repository: ClienteRepositoryImpl) -> List[str]:
        """Helper to get existing client emails"""
        try:
            result = await cliente_repository.get_paginated(
                page=1,
                limit=1000,
                include_deleted=False
            )
            return [c.email for c in result["clientes"] if c.email]
        except:
            return []


async def main():
    """Run the cliente seeder"""
    try:
        seeder = ClienteSeeder()
        await seeder.seed_clientes()
    except Exception as e:
        print(f"❌ Error al poblar clientes: {e}")


if __name__ == "__main__":
    asyncio.run(main())