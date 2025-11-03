import asyncio
from datetime import datetime
from decimal import Decimal

from app.core.database import AsyncSessionLocal
from app.domain.entities.caja import Caja, EstadoCajaEnum, MonedaEnum
from app.domain.entities.user import UserRole
from app.infrastructure.repositories.caja_repository_impl import CajaRepositoryImpl
from app.infrastructure.repositories.branch_repository_impl import BranchRepositoryImpl
from app.infrastructure.repositories.user_repository_impl import UserRepositoryImpl


class CajaSeeder:
    def __init__(self):
        self.caja_data = {
            "codigo": "CAJA-ADMIN-01",
            "nombre": "Caja Principal Admin",
            "moneda": MonedaEnum.GTQ,
            "saldo_inicial": Decimal('1000.00'),
            "saldo_actual": Decimal('1000.00'),
            "limite_efectivo": Decimal('50000.00'),
            "estado": EstadoCajaEnum.CERRADA,
            "activa": True,
            "observaciones": "Caja principal asignada al usuario administrador"
        }

    async def seed_caja_admin(self):
        """Create default caja for admin user"""
        async with AsyncSessionLocal() as session:
            caja_repository = CajaRepositoryImpl(session)
            user_repository = UserRepositoryImpl(session)
            branch_repository = BranchRepositoryImpl(session)

            print("🏦 Creando caja para usuario admin...")

            # 1. Find admin user by email (more reliable than role)
            admin_user = await user_repository.get_by_email("admin@comprafacil.com")

            if not admin_user:
                print("❌ No se encontró el usuario admin con email 'admin@comprafacil.com'")
                print("   Por favor ejecuta primero el seeder de usuarios")
                return

            print(f"✓ Usuario admin encontrado: {admin_user.full_name} (ID: {admin_user.id})")

            # 2. Find main branch (Sucursal Matriz)
            main_branch = await branch_repository.get_by_name("Sucursal Matriz")

            if not main_branch:
                print("❌ No se encontró la sucursal matriz")
                print("   Por favor ejecuta primero el seeder de sucursales")
                return

            print(f"✓ Sucursal matriz encontrada: {main_branch.name} (ID: {main_branch.id})")

            # 3. Check if admin already has a caja assigned
            existing_caja_user = await caja_repository.get_by_usuario_id(admin_user.id)

            if existing_caja_user:
                print(f"⚠️  El usuario admin ya tiene una caja asignada:")
                print(f"   - {existing_caja_user.codigo}: {existing_caja_user.nombre}")
                return

            # 4. Check if caja code already exists
            existing_caja = await caja_repository.get_by_codigo(
                self.caja_data["codigo"],
                main_branch.id
            )

            if existing_caja:
                print(f"⚠️  Ya existe una caja con código '{self.caja_data['codigo']}' en {main_branch.name}")
                return

            # 5. Create new caja
            caja = Caja(
                codigo=self.caja_data["codigo"],
                nombre=self.caja_data["nombre"],
                sucursal_id=main_branch.id,
                usuario_id=admin_user.id,
                moneda=self.caja_data["moneda"],
                saldo_inicial=self.caja_data["saldo_inicial"],
                saldo_actual=self.caja_data["saldo_actual"],
                limite_efectivo=self.caja_data["limite_efectivo"],
                estado=self.caja_data["estado"],
                activa=self.caja_data["activa"],
                observaciones=self.caja_data["observaciones"],
                created_at=datetime.utcnow(),
                created_by=admin_user.id
            )

            # Save to database
            created_caja = await caja_repository.create(caja)
            await session.commit()

            print(f"✅ Caja creada exitosamente:")
            print(f"   - Código: {created_caja.codigo}")
            print(f"   - Nombre: {created_caja.nombre}")
            print(f"   - Usuario: {admin_user.full_name}")
            print(f"   - Sucursal: {main_branch.name}")
            print(f"   - Moneda: {created_caja.moneda}")
            print(f"   - Saldo inicial: {created_caja.moneda} {created_caja.saldo_inicial}")
            print(f"   - Estado: {created_caja.estado}")
            print("🎉 Seeding de caja admin completado!")


async def main():
    """Run the caja seeder"""
    try:
        seeder = CajaSeeder()
        await seeder.seed_caja_admin()
    except Exception as e:
        print(f"❌ Error al poblar caja admin: {e}")


if __name__ == "__main__":
    asyncio.run(main())