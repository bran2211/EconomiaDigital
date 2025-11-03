"""fix_user_role_enum_case

Revision ID: 6dd02e53a25e
Revises: 5202aa48e609
Create Date: 2025-10-24 23:21:56.110080

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '6dd02e53a25e'
down_revision: Union[str, None] = '5202aa48e609'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # MySQL doesn't support direct ALTER of ENUM values, so we need to:
    # 1. Add a temporary column
    # 2. Copy and transform the data
    # 3. Drop the old column
    # 4. Rename the new column

    # Add temporary column with lowercase enum
    op.execute("""
        ALTER TABLE users
        ADD COLUMN role_new enum('admin','manager','sales') NOT NULL DEFAULT 'sales'
    """)

    # Copy data with case conversion
    op.execute("""
        UPDATE users
        SET role_new = CASE
            WHEN role = 'ADMIN' THEN 'admin'
            WHEN role = 'MANAGER' THEN 'manager'
            WHEN role = 'SALES' THEN 'sales'
            ELSE 'sales'
        END
    """)

    # Drop old column
    op.execute("ALTER TABLE users DROP COLUMN role")

    # Rename new column to role
    op.execute("ALTER TABLE users CHANGE COLUMN role_new role enum('admin','manager','sales') NOT NULL DEFAULT 'sales'")


def downgrade() -> None:
    # Reverse the process
    op.execute("""
        ALTER TABLE users
        ADD COLUMN role_old enum('ADMIN','MANAGER','SALES') NOT NULL DEFAULT 'SALES'
    """)

    op.execute("""
        UPDATE users
        SET role_old = CASE
            WHEN role = 'admin' THEN 'ADMIN'
            WHEN role = 'manager' THEN 'MANAGER'
            WHEN role = 'sales' THEN 'SALES'
            ELSE 'SALES'
        END
    """)

    op.execute("ALTER TABLE users DROP COLUMN role")
    op.execute("ALTER TABLE users CHANGE COLUMN role_old role enum('ADMIN','MANAGER','SALES') NOT NULL DEFAULT 'SALES'")