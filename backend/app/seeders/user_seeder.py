import asyncio
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_service import auth_service
from app.core.database import AsyncSessionLocal
from app.domain.entities.user import User, UserRole
from app.infrastructure.repositories.user_repository_impl import UserRepositoryImpl


async def seed_users():
    """Seed 5 demo users"""
    async with AsyncSessionLocal() as session:
        user_repository = UserRepositoryImpl(session)

        # Demo users data
        demo_users = [
            {
                "email": "admin@comprafacil.com",
                "username": "admin",
                "password": "admin123456",
                "first_name": "Admin",
                "last_name": "CompraFácil",
                "phone": "+1234567890",
                "role": UserRole.ADMIN,  # Asignar rol de admin
            },
            {
                "email": "carlos.rodriguez@gmail.com",
                "username": "carlos_r",
                "password": "carlos123456",
                "first_name": "Carlos",
                "last_name": "Rodríguez",
                "phone": "+1234567891",
            },
            {
                "email": "maria.gonzalez@yahoo.com",
                "username": "maria_g",
                "password": "maria123456",
                "first_name": "María",
                "last_name": "González",
                "phone": "+1234567892",
            },
            {
                "email": "juan.perez@hotmail.com",
                "username": "juan_p",
                "password": "juan123456",
                "first_name": "Juan",
                "last_name": "Pérez",
                "phone": "+1234567893",
            },
            {
                "email": "ana.martinez@outlook.com",
                "username": "ana_m",
                "password": "ana123456",
                "first_name": "Ana",
                "last_name": "Martínez",
                "phone": "+1234567894",
            },
        ]

        print("🌱 Seeding users...")

        for user_data in demo_users:
            # Check if user already exists
            existing_user = await user_repository.get_by_email(user_data["email"])
            if existing_user:
                print(f"   ⚠️  User {user_data['email']} already exists, skipping...")
                continue

            # Hash password
            password_hash = auth_service.get_password_hash(user_data["password"])

            # Create user entity
            user = User(
                email=user_data["email"],
                username=user_data["username"],
                password_hash=password_hash,
                first_name=user_data["first_name"],
                last_name=user_data["last_name"],
                phone=user_data["phone"],
                role=user_data.get("role", UserRole.SALES),  # Usar rol del data o SALES por defecto
                is_active=True,
                created_at=datetime.utcnow(),
            )

            # Save to database
            created_user = await user_repository.create(user)
            print(f"   ✅ Created user: {created_user.email} (ID: {created_user.id})")

        await session.commit()
        print("🎉 User seeding completed!")


async def main():
    """Main function to run seeders"""
    try:
        await seed_users()
    except Exception as e:
        print(f"❌ Error al poblar usuarios: {e}")


if __name__ == "__main__":
    asyncio.run(main())