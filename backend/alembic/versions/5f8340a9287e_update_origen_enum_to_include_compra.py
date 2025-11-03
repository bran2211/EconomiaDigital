"""update origen enum to include COMPRA

Revision ID: 5f8340a9287e
Revises: 4e9567dfa25f
Create Date: 2025-10-07 23:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '5f8340a9287e'
down_revision: Union[str, None] = '4e9567dfa25f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Modificar la columna 'origen' en movimientos_caja para incluir 'COMPRA'
    op.execute("""
        ALTER TABLE movimientos_caja
        MODIFY COLUMN origen ENUM('VENTA', 'COMPRA', 'DEVOLUCION', 'AJUSTE', 'OTROS') NOT NULL
    """)


def downgrade() -> None:
    # Revertir al enum original sin 'COMPRA'
    op.execute("""
        ALTER TABLE movimientos_caja
        MODIFY COLUMN origen ENUM('VENTA', 'DEVOLUCION', 'AJUSTE', 'OTROS') NOT NULL
    """)
