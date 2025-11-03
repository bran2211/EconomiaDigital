"""create_carrito_tables

Revision ID: 906f5ba5aecc
Revises: 20d03f571d08
Create Date: 2025-09-22 00:21:17.517859

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '906f5ba5aecc'
down_revision: Union[str, None] = '20d03f571d08'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla carritos
    op.create_table(
        'carritos',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('cliente_id', sa.Integer(), nullable=False),
        sa.Column('subtotal', sa.Numeric(12, 2), nullable=False, default=0.00),
        sa.Column('impuestos', sa.Numeric(12, 2), nullable=False, default=0.00),
        sa.Column('descuentos', sa.Numeric(12, 2), nullable=False, default=0.00),
        sa.Column('total', sa.Numeric(12, 2), nullable=False, default=0.00),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.CheckConstraint('subtotal >= 0', name='check_carrito_subtotal_non_negative'),
        sa.CheckConstraint('impuestos >= 0', name='check_carrito_impuestos_non_negative'),
        sa.CheckConstraint('descuentos >= 0', name='check_carrito_descuentos_non_negative'),
        sa.CheckConstraint('total >= 0', name='check_carrito_total_non_negative'),
        sa.ForeignKeyConstraint(['cliente_id'], ['clientes.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_carrito_cliente_activo', 'carritos', ['cliente_id'], unique=True)
    op.create_index('ix_carrito_expires', 'carritos', ['expires_at'])
    op.create_index('ix_carrito_total', 'carritos', ['total'])
    op.create_index(op.f('ix_carritos_id'), 'carritos', ['id'])
    op.create_index(op.f('ix_carritos_cliente_id'), 'carritos', ['cliente_id'])
    op.create_index(op.f('ix_carritos_created_at'), 'carritos', ['created_at'])

    # Crear tabla carrito_items
    op.create_table(
        'carrito_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('carrito_id', sa.Integer(), nullable=False),
        sa.Column('producto_id', sa.Integer(), nullable=False),
        sa.Column('nombre_producto', sa.String(200), nullable=False),
        sa.Column('codigo_producto', sa.String(50), nullable=True),
        sa.Column('precio_unitario', sa.Numeric(10, 2), nullable=False),
        sa.Column('imagen_url', sa.String(500), nullable=True),
        sa.Column('cantidad', sa.Integer(), nullable=False),
        sa.Column('subtotal', sa.Numeric(12, 2), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.CheckConstraint('precio_unitario >= 0', name='check_carrito_item_precio_non_negative'),
        sa.CheckConstraint('cantidad > 0', name='check_carrito_item_cantidad_positive'),
        sa.CheckConstraint('subtotal >= 0', name='check_carrito_item_subtotal_non_negative'),
        sa.ForeignKeyConstraint(['carrito_id'], ['carritos.id'], ),
        sa.ForeignKeyConstraint(['producto_id'], ['productos.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_carrito_item_unique', 'carrito_items', ['carrito_id', 'producto_id'], unique=True)
    op.create_index('ix_carrito_item_cantidad', 'carrito_items', ['cantidad'])
    op.create_index('ix_carrito_item_subtotal', 'carrito_items', ['subtotal'])
    op.create_index(op.f('ix_carrito_items_id'), 'carrito_items', ['id'])
    op.create_index(op.f('ix_carrito_items_carrito_id'), 'carrito_items', ['carrito_id'])
    op.create_index(op.f('ix_carrito_items_producto_id'), 'carrito_items', ['producto_id'])


def downgrade() -> None:
    # Eliminar tabla carrito_items
    op.drop_index(op.f('ix_carrito_items_producto_id'), table_name='carrito_items')
    op.drop_index(op.f('ix_carrito_items_carrito_id'), table_name='carrito_items')
    op.drop_index(op.f('ix_carrito_items_id'), table_name='carrito_items')
    op.drop_index('ix_carrito_item_subtotal', table_name='carrito_items')
    op.drop_index('ix_carrito_item_cantidad', table_name='carrito_items')
    op.drop_index('ix_carrito_item_unique', table_name='carrito_items')
    op.drop_table('carrito_items')

    # Eliminar tabla carritos
    op.drop_index(op.f('ix_carritos_created_at'), table_name='carritos')
    op.drop_index(op.f('ix_carritos_cliente_id'), table_name='carritos')
    op.drop_index(op.f('ix_carritos_id'), table_name='carritos')
    op.drop_index('ix_carrito_total', table_name='carritos')
    op.drop_index('ix_carrito_expires', table_name='carritos')
    op.drop_index('ix_carrito_cliente_activo', table_name='carritos')
    op.drop_table('carritos')