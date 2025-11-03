"""add compras and detalle_compras tables

Revision ID: 4ba7575dc5f0
Revises: 51e22b968dd7
Create Date: 2025-10-06 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '4ba7575dc5f0'
down_revision: Union[str, None] = '51e22b968dd7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla compras
    op.create_table('compras',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('numero_compra', sa.String(length=20), nullable=False, comment='Formato YYYYMM0000000001'),
    sa.Column('proveedor_id', sa.Integer(), nullable=False),
    sa.Column('comprador_id', sa.Integer(), nullable=False, comment='Usuario que realiza la compra'),
    sa.Column('sucursal_id', sa.Integer(), nullable=False),
    sa.Column('caja_id', sa.Integer(), nullable=False),
    sa.Column('fecha_compra', sa.DateTime(), nullable=False),
    sa.Column('estado', sa.Enum('CREADO', 'VALIDADO', 'AUTORIZADO', 'RECIBIDO', 'CERRADO', 'ANULADO', name='estadocompraenum'), nullable=False),
    sa.Column('tipo_compra', sa.Enum('CONTADO', 'CREDITO', 'TRANSFERENCIA', name='tipocompraenum'), nullable=False),
    sa.Column('porcentaje_impuesto', sa.Numeric(precision=5, scale=2), nullable=False, comment='Porcentaje de impuesto parametrizable'),
    sa.Column('subtotal', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('total_descuento', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('total_impuesto', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('total', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('observaciones', sa.Text(), nullable=True),
    sa.Column('numero_factura_proveedor', sa.String(length=100), nullable=True, comment='Número de factura del proveedor'),
    sa.Column('fecha_vencimiento', sa.DateTime(), nullable=True, comment='Fecha de vencimiento para compras a crédito'),
    sa.Column('procesado_inventario', sa.Boolean(), nullable=False, comment='Si ya se procesó la entrada de inventario'),
    sa.Column('procesado_caja', sa.Boolean(), nullable=False, comment='Si ya se procesó la salida de caja'),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('created_by', sa.Integer(), nullable=True),
    sa.Column('updated_by', sa.Integer(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(), nullable=True),
    sa.Column('deleted_by', sa.Integer(), nullable=True),
    sa.CheckConstraint("numero_compra REGEXP '^[0-9]{4}(0[1-9]|1[0-2])[0-9]{10}$'", name='check_numero_compra_format'),
    sa.CheckConstraint('porcentaje_impuesto >= 0 AND porcentaje_impuesto <= 100', name='check_compra_porcentaje_impuesto_range'),
    sa.CheckConstraint('subtotal >= 0', name='check_compra_subtotal_non_negative'),
    sa.CheckConstraint('total >= 0', name='check_compra_total_non_negative'),
    sa.CheckConstraint('total_descuento >= 0', name='check_compra_total_descuento_non_negative'),
    sa.CheckConstraint('total_impuesto >= 0', name='check_compra_total_impuesto_non_negative'),
    sa.ForeignKeyConstraint(['caja_id'], ['cajas.id'], ),
    sa.ForeignKeyConstraint(['proveedor_id'], ['proveedores.id'], ),
    sa.ForeignKeyConstraint(['comprador_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], ),
    sa.ForeignKeyConstraint(['sucursal_id'], ['branches.id'], ),
    sa.ForeignKeyConstraint(['updated_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    # Crear índices para tabla compras
    op.create_index('ix_compra_caja', 'compras', ['caja_id'], unique=False)
    op.create_index('ix_compra_proveedor', 'compras', ['proveedor_id'], unique=False)
    op.create_index('ix_compra_proveedor_fecha', 'compras', ['proveedor_id', 'fecha_compra'], unique=False)
    op.create_index('ix_compra_estado', 'compras', ['estado'], unique=False)
    op.create_index('ix_compra_fecha', 'compras', ['fecha_compra'], unique=False)
    op.create_index('ix_compra_fecha_estado', 'compras', ['fecha_compra', 'estado'], unique=False)
    op.create_index('ix_compra_fecha_sucursal', 'compras', ['fecha_compra', 'sucursal_id'], unique=False)
    op.create_index('ix_compra_numero', 'compras', ['numero_compra'], unique=True)
    op.create_index('ix_compra_procesado_caja', 'compras', ['procesado_caja'], unique=False)
    op.create_index('ix_compra_procesado_inv', 'compras', ['procesado_inventario'], unique=False)
    op.create_index('ix_compra_sucursal', 'compras', ['sucursal_id'], unique=False)
    op.create_index('ix_compra_tipo', 'compras', ['tipo_compra'], unique=False)
    op.create_index('ix_compra_total', 'compras', ['total'], unique=False)
    op.create_index('ix_compra_comprador', 'compras', ['comprador_id'], unique=False)
    op.create_index('ix_compra_comprador_fecha', 'compras', ['comprador_id', 'fecha_compra'], unique=False)
    op.create_index(op.f('ix_compras_id'), 'compras', ['id'], unique=False)
    op.create_index(op.f('ix_compras_numero_compra'), 'compras', ['numero_compra'], unique=True)
    op.create_index(op.f('ix_compras_proveedor_id'), 'compras', ['proveedor_id'], unique=False)
    op.create_index(op.f('ix_compras_comprador_id'), 'compras', ['comprador_id'], unique=False)
    op.create_index(op.f('ix_compras_sucursal_id'), 'compras', ['sucursal_id'], unique=False)
    op.create_index(op.f('ix_compras_caja_id'), 'compras', ['caja_id'], unique=False)
    op.create_index(op.f('ix_compras_fecha_compra'), 'compras', ['fecha_compra'], unique=False)
    op.create_index(op.f('ix_compras_estado'), 'compras', ['estado'], unique=False)
    op.create_index(op.f('ix_compras_tipo_compra'), 'compras', ['tipo_compra'], unique=False)
    op.create_index(op.f('ix_compras_subtotal'), 'compras', ['subtotal'], unique=False)
    op.create_index(op.f('ix_compras_total'), 'compras', ['total'], unique=False)
    op.create_index(op.f('ix_compras_procesado_inventario'), 'compras', ['procesado_inventario'], unique=False)
    op.create_index(op.f('ix_compras_procesado_caja'), 'compras', ['procesado_caja'], unique=False)
    op.create_index(op.f('ix_compras_created_at'), 'compras', ['created_at'], unique=False)

    # Crear tabla detalle_compras
    op.create_table('detalle_compras',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('compra_id', sa.Integer(), nullable=False),
    sa.Column('producto_id', sa.Integer(), nullable=False),
    sa.Column('descripcion_producto', sa.String(length=500), nullable=False, comment='Descripción al momento de compra'),
    sa.Column('cantidad', sa.Numeric(precision=10, scale=3), nullable=False, comment='Cantidad comprada'),
    sa.Column('costo_unitario', sa.Numeric(precision=12, scale=2), nullable=False, comment='Costo al momento de compra'),
    sa.Column('porcentaje_descuento', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('valor_descuento', sa.Numeric(precision=12, scale=2), nullable=False, comment='Calculado automáticamente'),
    sa.Column('porcentaje_impuesto', sa.Numeric(precision=5, scale=2), nullable=False, comment='Heredado de encabezado o específico'),
    sa.Column('valor_impuesto', sa.Numeric(precision=12, scale=2), nullable=False, comment='Calculado automáticamente'),
    sa.Column('subtotal_antes_impuesto', sa.Numeric(precision=12, scale=2), nullable=False, comment='(costo_unitario * cantidad) - valor_descuento'),
    sa.Column('subtotal_item', sa.Numeric(precision=12, scale=2), nullable=False, comment='subtotal_antes_impuesto + valor_impuesto'),
    sa.CheckConstraint('cantidad > 0', name='check_detalle_compra_cantidad_positive'),
    sa.CheckConstraint('porcentaje_descuento >= 0 AND porcentaje_descuento <= 100', name='check_detalle_compra_porcentaje_descuento_range'),
    sa.CheckConstraint('porcentaje_impuesto >= 0 AND porcentaje_impuesto <= 100', name='check_detalle_compra_porcentaje_impuesto_range'),
    sa.CheckConstraint('costo_unitario > 0', name='check_detalle_compra_costo_positive'),
    sa.CheckConstraint('subtotal_antes_impuesto >= 0', name='check_detalle_compra_subtotal_antes_impuesto_non_negative'),
    sa.CheckConstraint('subtotal_item >= 0', name='check_detalle_compra_subtotal_item_non_negative'),
    sa.CheckConstraint('valor_descuento >= 0', name='check_detalle_compra_valor_descuento_non_negative'),
    sa.CheckConstraint('valor_impuesto >= 0', name='check_detalle_compra_valor_impuesto_non_negative'),
    sa.ForeignKeyConstraint(['producto_id'], ['productos.id'], ),
    sa.ForeignKeyConstraint(['compra_id'], ['compras.id'], ),
    sa.PrimaryKeyConstraint('id')
    )

    # Crear índices para tabla detalle_compras
    op.create_index('ix_detalle_compra_producto', 'detalle_compras', ['producto_id'], unique=False)
    op.create_index('ix_detalle_compra_producto_cantidad', 'detalle_compras', ['producto_id', 'cantidad'], unique=False)
    op.create_index('ix_detalle_compra_subtotal', 'detalle_compras', ['subtotal_item'], unique=False)
    op.create_index('ix_detalle_compra_compra', 'detalle_compras', ['compra_id'], unique=False)
    op.create_index('ix_detalle_compra_compra_producto', 'detalle_compras', ['compra_id', 'producto_id'], unique=False)
    op.create_index(op.f('ix_detalle_compras_id'), 'detalle_compras', ['id'], unique=False)
    op.create_index(op.f('ix_detalle_compras_producto_id'), 'detalle_compras', ['producto_id'], unique=False)
    op.create_index(op.f('ix_detalle_compras_subtotal_item'), 'detalle_compras', ['subtotal_item'], unique=False)
    op.create_index(op.f('ix_detalle_compras_compra_id'), 'detalle_compras', ['compra_id'], unique=False)


def downgrade() -> None:
    # Drop detalle_compras table and its indexes
    op.drop_index(op.f('ix_detalle_compras_compra_id'), table_name='detalle_compras')
    op.drop_index(op.f('ix_detalle_compras_subtotal_item'), table_name='detalle_compras')
    op.drop_index(op.f('ix_detalle_compras_producto_id'), table_name='detalle_compras')
    op.drop_index(op.f('ix_detalle_compras_id'), table_name='detalle_compras')
    op.drop_index('ix_detalle_compra_compra_producto', table_name='detalle_compras')
    op.drop_index('ix_detalle_compra_compra', table_name='detalle_compras')
    op.drop_index('ix_detalle_compra_subtotal', table_name='detalle_compras')
    op.drop_index('ix_detalle_compra_producto_cantidad', table_name='detalle_compras')
    op.drop_index('ix_detalle_compra_producto', table_name='detalle_compras')
    op.drop_table('detalle_compras')

    # Drop compras table and its indexes
    op.drop_index(op.f('ix_compras_created_at'), table_name='compras')
    op.drop_index(op.f('ix_compras_procesado_caja'), table_name='compras')
    op.drop_index(op.f('ix_compras_procesado_inventario'), table_name='compras')
    op.drop_index(op.f('ix_compras_total'), table_name='compras')
    op.drop_index(op.f('ix_compras_subtotal'), table_name='compras')
    op.drop_index(op.f('ix_compras_tipo_compra'), table_name='compras')
    op.drop_index(op.f('ix_compras_estado'), table_name='compras')
    op.drop_index(op.f('ix_compras_fecha_compra'), table_name='compras')
    op.drop_index(op.f('ix_compras_caja_id'), table_name='compras')
    op.drop_index(op.f('ix_compras_sucursal_id'), table_name='compras')
    op.drop_index(op.f('ix_compras_comprador_id'), table_name='compras')
    op.drop_index(op.f('ix_compras_proveedor_id'), table_name='compras')
    op.drop_index(op.f('ix_compras_numero_compra'), table_name='compras')
    op.drop_index(op.f('ix_compras_id'), table_name='compras')
    op.drop_index('ix_compra_comprador_fecha', table_name='compras')
    op.drop_index('ix_compra_comprador', table_name='compras')
    op.drop_index('ix_compra_total', table_name='compras')
    op.drop_index('ix_compra_tipo', table_name='compras')
    op.drop_index('ix_compra_sucursal', table_name='compras')
    op.drop_index('ix_compra_procesado_inv', table_name='compras')
    op.drop_index('ix_compra_procesado_caja', table_name='compras')
    op.drop_index('ix_compra_numero', table_name='compras')
    op.drop_index('ix_compra_fecha_sucursal', table_name='compras')
    op.drop_index('ix_compra_fecha_estado', table_name='compras')
    op.drop_index('ix_compra_fecha', table_name='compras')
    op.drop_index('ix_compra_estado', table_name='compras')
    op.drop_index('ix_compra_proveedor_fecha', table_name='compras')
    op.drop_index('ix_compra_proveedor', table_name='compras')
    op.drop_index('ix_compra_caja', table_name='compras')
    op.drop_table('compras')
