#!/usr/bin/env python3
"""
Script para probar ofertas - pone un producto en oferta directamente
"""

import asyncio
import sys
import os
from decimal import Decimal
from datetime import datetime, timedelta

# Agregar path para imports
sys.path.append('/mnt/c/Users/balva/OneDrive/Escritorio/CompraFacil/backend')

from app.core.database import get_async_session
from app.infrastructure.orm.models import ProductoModel
from sqlalchemy import select, update

async def poner_producto_en_oferta():
    """Pone el primer producto encontrado en oferta para probar"""

    async for session in get_async_session():
        try:
            # Buscar un producto activo
            query = select(ProductoModel).where(
                ProductoModel.is_status == True,
                ProductoModel.deleted_at.is_(None)
            ).limit(1)

            result = await session.execute(query)
            producto = result.scalar_one_or_none()

            if not producto:
                print("❌ No se encontraron productos para poner en oferta")
                return

            print(f"📦 Producto encontrado: {producto.codigo} - {producto.nombre}")
            print(f"   Precio original: ${producto.precio_unitario}")

            # Calcular precio de oferta (20% descuento)
            precio_original = Decimal(str(producto.precio_unitario))
            precio_oferta = precio_original * Decimal('0.8')  # 20% descuento
            descuento = 20

            # Actualizar con oferta
            update_query = update(ProductoModel).where(
                ProductoModel.id == producto.id
            ).values(
                en_oferta=True,
                precio_oferta=precio_oferta,
                descuento_porcentaje=descuento,
                fecha_inicio_oferta=datetime.now(),
                fecha_fin_oferta=datetime.now() + timedelta(days=30)
            )

            await session.execute(update_query)
            await session.commit()

            print(f"✅ Producto puesto en oferta exitosamente:")
            print(f"   - ID: {producto.id}")
            print(f"   - Código: {producto.codigo}")
            print(f"   - Precio original: ${precio_original}")
            print(f"   - Precio oferta: ${precio_oferta}")
            print(f"   - Descuento: {descuento}%")
            print(f"   - En oferta: True")

        except Exception as e:
            await session.rollback()
            print(f"❌ Error: {e}")
        finally:
            await session.close()

if __name__ == "__main__":
    asyncio.run(poner_producto_en_oferta())