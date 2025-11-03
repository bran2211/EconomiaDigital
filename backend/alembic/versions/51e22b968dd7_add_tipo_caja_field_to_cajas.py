"""add tipo_caja field to cajas

Revision ID: 51e22b968dd7
Revises: d9f4e3ce1048
Create Date: 2025-10-04 16:02:09.692934

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '51e22b968dd7'
down_revision: Union[str, None] = 'd9f4e3ce1048'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add column with ENUM type directly (MySQL syntax)
    op.execute("""
        ALTER TABLE cajas
        ADD COLUMN tipo_caja ENUM('operativa', 'cuenta_receptora')
        NOT NULL DEFAULT 'operativa'
        AFTER moneda
    """)

    # Create index
    op.create_index('ix_cajas_tipo_caja', 'cajas', ['tipo_caja'])


def downgrade() -> None:
    # Drop index
    op.drop_index('ix_cajas_tipo_caja', 'cajas')

    # Drop column
    op.drop_column('cajas', 'tipo_caja')