"""add configuraciones table

Revision ID: 935b5f1071c1
Revises: 824802104416
Create Date: 2025-09-25 20:53:25.738463

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '935b5f1071c1'
down_revision: Union[str, None] = '824802104416'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Aplicar cambios de índices existentes
    op.drop_index(op.f('ix_clase_tipo_nombre_unique'), table_name='clases_categoria')
    op.create_index('ix_clase_tipo_nombre_unique', 'clases_categoria', ['tipo_id', sa.literal_column('(lower(nombre))')], unique=True)
    op.drop_index(op.f('ix_movimiento_concepto_search'), table_name='movimientos_caja')
    op.create_index('ix_movimiento_concepto_search', 'movimientos_caja', [sa.literal_column('(lower(concepto))')], unique=False)
    op.drop_index(op.f('ix_movimiento_cuenta_descripcion_search'), table_name='movimientos_cuenta')
    op.create_index('ix_movimiento_cuenta_descripcion_search', 'movimientos_cuenta', [sa.literal_column('(lower(descripcion))')], unique=False)
    op.drop_index(op.f('ix_tipo_nombre_unique'), table_name='tipos_categoria')
    op.create_index('ix_tipo_nombre_unique', 'tipos_categoria', [sa.literal_column('(lower(nombre))')], unique=True)

    # Verificar si existe la tabla configuraciones
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    tables = inspector.get_table_names()

    if 'configuraciones' not in tables:
        # Crear tabla configuraciones
        op.create_table(
            'configuraciones',
            sa.Column('id', sa.Integer(), nullable=False, primary_key=True, autoincrement=True),
            sa.Column('nombre_empresa', sa.String(255), nullable=False),
            sa.Column('logo_url', sa.String(500), nullable=True),
            sa.Column('telefono', sa.String(50), nullable=True),
            sa.Column('correo', sa.String(150), nullable=True),
            sa.Column('direccion', sa.Text(), nullable=True),
            sa.Column('moneda', sa.String(10), nullable=False, default='GTQ'),
            sa.Column('color_primario', sa.String(10), nullable=True),
            sa.Column('color_secundario', sa.String(10), nullable=True),
            sa.Column('facebook_url', sa.String(300), nullable=True),
            sa.Column('instagram_url', sa.String(300), nullable=True),
            sa.Column('tiktok_url', sa.String(300), nullable=True),
            sa.Column('terms_url', sa.String(300), nullable=True),
            sa.Column('privacy_url', sa.String(300), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
            sa.PrimaryKeyConstraint('id')
        )

        # Crear índice primario
        op.create_index(op.f('ix_configuraciones_id'), 'configuraciones', ['id'], unique=False)

        # Insertar configuración por defecto si la tabla está vacía
        from sqlalchemy.sql import text
        result = connection.execute(text("SELECT COUNT(*) FROM configuraciones")).scalar()
        if result == 0:
            op.execute(text("""
                INSERT INTO configuraciones (
                    nombre_empresa, logo_url, telefono, correo, direccion,
                    moneda, color_primario, color_secundario,
                    facebook_url, instagram_url, tiktok_url,
                    terms_url, privacy_url,
                    created_at, updated_at
                ) VALUES (
                    'CompraFácil INSSA',
                    NULL,
                    '+502 2222-3333',
                    'info@comprafacil.com.gt',
                    'Guatemala, Guatemala',
                    'GTQ',
                    '#0303b5',
                    '#f59e0b',
                    'https://facebook.com/comprafacil',
                    'https://instagram.com/comprafacil',
                    'https://tiktok.com/@comprafacil',
                    NULL,
                    NULL,
                    NOW(),
                    NOW()
                )
            """))


def downgrade() -> None:
    # Revertir cambios de tabla configuraciones si existe
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    tables = inspector.get_table_names()

    if 'configuraciones' in tables:
        op.drop_index(op.f('ix_configuraciones_id'), table_name='configuraciones')
        op.drop_table('configuraciones')

    # Revertir cambios de índices existentes
    op.drop_index('ix_tipo_nombre_unique', table_name='tipos_categoria')
    op.create_index(op.f('ix_tipo_nombre_unique'), 'tipos_categoria', [], unique=True)
    op.drop_index('ix_movimiento_cuenta_descripcion_search', table_name='movimientos_cuenta')
    op.create_index(op.f('ix_movimiento_cuenta_descripcion_search'), 'movimientos_cuenta', [], unique=False)
    op.drop_index('ix_movimiento_concepto_search', table_name='movimientos_caja')
    op.create_index(op.f('ix_movimiento_concepto_search'), 'movimientos_caja', [], unique=False)
    op.drop_index('ix_clase_tipo_nombre_unique', table_name='clases_categoria')
    op.create_index(op.f('ix_clase_tipo_nombre_unique'), 'clases_categoria', ['tipo_id'], unique=True)