"""
Script to fix admin user role - change from 'ADMIN' to 'admin'
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import text
from app.core.database import get_database


async def fix_admin_role():
    """Fix admin user role to lowercase"""
    async for session in get_database():
        try:
            # Update ADMIN to admin (lowercase)
            query = text("""
                UPDATE users
                SET role = 'admin'
                WHERE role = 'ADMIN'
            """)

            result = await session.execute(query)
            await session.commit()

            print(f"✓ Updated {result.rowcount} user(s) from 'ADMIN' to 'admin'")

            # Verify the change
            verify_query = text("""
                SELECT id, username, email, role
                FROM users
                WHERE role = 'admin'
            """)

            result = await session.execute(verify_query)
            users = result.fetchall()

            print("\nUsuarios con rol 'admin':")
            for user in users:
                print(f"  - ID: {user[0]}, Username: {user[1]}, Email: {user[2]}, Role: {user[3]}")

        except Exception as e:
            await session.rollback()
            print(f"✗ Error: {e}")
            raise
        finally:
            await session.close()
            break


if __name__ == "__main__":
    print("Fixing admin user role to lowercase...")
    asyncio.run(fix_admin_role())
    print("\n✓ Done!")
