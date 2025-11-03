"""
Script to check what role is actually stored for the admin user
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import text
from app.core.database import get_database


async def check_user_role():
    """Check admin user role"""
    async for session in get_database():
        try:
            # Get the raw value from database
            query = text("""
                SELECT id, username, email, role, role_id
                FROM users
                WHERE email = 'admin@comprafacil.com'
            """)

            result = await session.execute(query)
            user = result.fetchone()

            if user:
                print(f"User ID: {user[0]}")
                print(f"Username: {user[1]}")
                print(f"Email: {user[2]}")
                print(f"Role (raw value): '{user[3]}'")
                print(f"Role ID: {user[4]}")
                print(f"Role type: {type(user[3])}")
            else:
                print("User not found")

        except Exception as e:
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()
            raise
        finally:
            await session.close()
            break


if __name__ == "__main__":
    print("Checking admin user role...")
    asyncio.run(check_user_role())
    print("\n✓ Done!")
