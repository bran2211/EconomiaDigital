"""add_notificaciones_and_umbrales_stock

Revision ID: 20e87f02639e
Revises: 5f8340a9287e
Create Date: 2025-10-19 21:37:48.506095

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20e87f02639e'
down_revision: Union[str, None] = '5f8340a9287e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla de notificaciones
    op.create_table(
        'notificaciones',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('tipo', sa.String(50), nullable=False, index=True,
                  comment='Tipo de notificación: stock_bajo, stock_critico, info, warning, etc.'),
        sa.Column('titulo', sa.String(200), nullable=False),
        sa.Column('mensaje', sa.Text(), nullable=False),
        sa.Column('usuario_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'),
                  nullable=True, index=True,
                  comment='Si es NULL y rol no es NULL, se notifica a todos los usuarios con ese rol'),
        sa.Column('rol', sa.Enum('admin', 'manager', 'sales', name='notificacion_rol_enum'),
                  nullable=True, index=True,
                  comment='Si es NULL y usuario_id no es NULL, se notifica solo a ese usuario'),
        sa.Column('leida', sa.Boolean(), default=False, nullable=False, index=True),
        sa.Column('fecha_creacion', sa.DateTime(), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column('fecha_lectura', sa.DateTime(), nullable=True),
        sa.Column('producto_id', sa.Integer(), sa.ForeignKey('productos.id', ondelete='SET NULL'),
                  nullable=True, index=True,
                  comment='Producto relacionado (para notificaciones de stock)'),
        sa.Column('metadata', sa.JSON(), nullable=True,
                  comment='Información adicional en formato JSON'),
        sa.CheckConstraint(
            '(usuario_id IS NOT NULL AND rol IS NULL) OR (usuario_id IS NULL AND rol IS NOT NULL)',
            name='check_usuario_o_rol'
        )
    )

    # Crear índice compuesto para consultas frecuentes
    op.create_index(
        'idx_notificaciones_usuario_leida',
        'notificaciones',
        ['usuario_id', 'leida', 'fecha_creacion']
    )
    op.create_index(
        'idx_notificaciones_rol_leida',
        'notificaciones',
        ['rol', 'leida', 'fecha_creacion']
    )

    # Crear tabla de umbrales de stock por producto
    op.create_table(
        'producto_umbrales_stock',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('producto_id', sa.Integer(), sa.ForeignKey('productos.id', ondelete='CASCADE'),
                  unique=True, nullable=False, index=True,
                  comment='Un producto solo puede tener un umbral configurado'),
        sa.Column('umbral_minimo', sa.Integer(), nullable=False,
                  comment='Stock mínimo antes de notificar (warning)'),
        sa.Column('umbral_critico', sa.Integer(), nullable=False,
                  comment='Stock crítico que requiere acción inmediata'),
        sa.Column('notificar_al_llegar', sa.Boolean(), default=True, nullable=False,
                  comment='Si se debe generar notificación al alcanzar el umbral'),
        sa.Column('ultima_notificacion', sa.DateTime(), nullable=True,
                  comment='Última vez que se generó una notificación para este producto'),
        sa.Column('activo', sa.Boolean(), default=True, nullable=False, index=True,
                  comment='Si el monitoreo está activo para este producto'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(),
                  onupdate=sa.func.now(), nullable=True),
        sa.CheckConstraint('umbral_critico < umbral_minimo', name='check_umbral_critico_menor')
    )


def downgrade() -> None:
    # Eliminar tabla de umbrales de stock
    op.drop_table('producto_umbrales_stock')

    # Eliminar índices de notificaciones
    op.drop_index('idx_notificaciones_rol_leida', table_name='notificaciones')
    op.drop_index('idx_notificaciones_usuario_leida', table_name='notificaciones')

    # Eliminar tabla de notificaciones
    op.drop_table('notificaciones')

    # Eliminar el enum de rol de notificaciones
    op.execute("DROP TYPE IF EXISTS notificacion_rol_enum")