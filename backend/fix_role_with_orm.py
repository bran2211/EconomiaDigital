"""
Script to fix admin user role using ORM
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent))

from app.core.database import get_database
from app.infrastructure.orm.models import UserModel, UserRole
from sqlalchemy import select


async def fix_admin_role_orm():
    """Fix admin user role using ORM"""
    async for session in get_database():
        try:
            # Find users with uppercase role string
            stmt = select(UserModel).where(UserModel.email == 'admin@comprafacil.com')
            result = await session.execute(stmt)
            user = result.scalar_one_or_none()

            if not user:
                print("✗ Admin user not found")
                return

            print(f"Found user: {user.username} ({user.email})")
            print(f"Current role: {user.role} (type: {type(user.role)})")

            # Update using ORM - this will properly set the enum value
            user.role = UserRole.ADMIN
            await session.commit()

            print(f"✓ Updated role to: {user.role}")

            # Verify
            await session.refresh(user)
            print(f"Verified role: {user.role} (type: {type(user.role)})")

        except Exception as e:
            await session.rollback()
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()
            raise
        finally:
            await session.close()
            break


if __name__ == "__main__":
    print("Fixing admin user role using ORM...")
    asyncio.run(fix_admin_role_orm())
    print("\n✓ Done!")
