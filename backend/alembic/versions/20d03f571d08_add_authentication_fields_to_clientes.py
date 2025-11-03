"""add_authentication_fields_to_clientes

Revision ID: 20d03f571d08
Revises: ec7cd0c73b47
Create Date: 2025-09-21 23:44:08.434960

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20d03f571d08'
down_revision: Union[str, None] = 'ec7cd0c73b47'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Agregar campos de autenticación a la tabla clientes
    op.add_column('clientes', sa.Column('password_hash', sa.String(255), nullable=True))
    op.add_column('clientes', sa.Column('email_verified', sa.Boolean(), nullable=False, server_default='0'))
    op.add_column('clientes', sa.Column('email_verification_token', sa.String(255), nullable=True))
    op.add_column('clientes', sa.Column('password_reset_token', sa.String(255), nullable=True))
    op.add_column('clientes', sa.Column('password_reset_expires', sa.DateTime(), nullable=True))
    op.add_column('clientes', sa.Column('last_login', sa.DateTime(), nullable=True))
    op.add_column('clientes', sa.Column('login_attempts', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('clientes', sa.Column('locked_until', sa.DateTime(), nullable=True))

    # Hacer el email obligatorio para autenticación (para nuevos registros)
    # Los clientes existentes mantendrán email nullable hasta que se migre manualmente


def downgrade() -> None:
    # Eliminar campos de autenticación
    op.drop_column('clientes', 'locked_until')
    op.drop_column('clientes', 'login_attempts')
    op.drop_column('clientes', 'last_login')
    op.drop_column('clientes', 'password_reset_expires')
    op.drop_column('clientes', 'password_reset_token')
    op.drop_column('clientes', 'email_verification_token')
    op.drop_column('clientes', 'email_verified')
    op.drop_column('clientes', 'password_hash')