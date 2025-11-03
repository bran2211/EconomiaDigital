#!/usr/bin/env python3
"""
Script para limpiar el carrito de un usuario y asignarle una sucursal
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import ClienteModel, CarritoModel, CarritoItemModel
from sqlalchemy import select, delete, update


async def fix_user_cart(email: str, sucursal_id: int = 1):
    """Limpiar carrito y asignar sucursal a un usuario"""
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 70)
            print(f"🔧 LIMPIEZA DE CARRITO PARA: {email}")
            print("=" * 70)
            print()

            # Buscar cliente
            result = await session.execute(
                select(ClienteModel).where(ClienteModel.email == email)
            )
            cliente = result.scalar_one_or_none()

            if not cliente:
                print(f"❌ Cliente '{email}' no encontrado")
                return

            print(f"📧 Cliente: {cliente.nombres} {cliente.apellidos}")
            print(f"   ID: {cliente.id}")
            print(f"   Sucursal actual: {cliente.sucursal_id}")
            print()

            # Buscar carrito
            result = await session.execute(
                select(CarritoModel).where(CarritoModel.cliente_id == cliente.id)
            )
            carritos = result.scalars().all()

            if not carritos:
                print("ℹ️  No hay carritos para este cliente")
            else:
                for carrito in carritos:
                    # Contar items antes de eliminar
                    result = await session.execute(
                        select(CarritoItemModel).where(CarritoItemModel.carrito_id == carrito.id)
                    )
                    items = result.scalars().all()
                    items_count = len(items)

                    print(f"🛒 Carrito ID: {carrito.id}")
                    print(f"   Items a eliminar: {items_count}")

                    if items_count > 0:
                        # Eliminar todos los items del carrito
                        await session.execute(
                            delete(CarritoItemModel).where(CarritoItemModel.carrito_id == carrito.id)
                        )
                        print(f"   ✅ {items_count} items eliminados")
                    else:
                        print(f"   ℹ️  Carrito ya estaba vacío")
                    print()

            # Asignar sucursal si no tiene
            if cliente.sucursal_id is None:
                await session.execute(
                    update(ClienteModel)
                    .where(ClienteModel.id == cliente.id)
                    .values(sucursal_id=sucursal_id)
                )
                print(f"✅ Sucursal asignada: ID {sucursal_id}")
            else:
                print(f"ℹ️  Cliente ya tiene sucursal asignada: ID {cliente.sucursal_id}")

            await session.commit()

            print()
            print("=" * 70)
            print("✅ LIMPIEZA COMPLETADA")
            print("=" * 70)
            print()
            print("📋 Recomendaciones:")
            print("   1. El carrito ha sido limpiado en el backend")
            print("   2. En el frontend, cierra sesión y vuelve a iniciar")
            print("   3. Limpia el localStorage del navegador si es necesario")
            print("   4. El cliente ahora tiene una sucursal asignada")

        except Exception as e:
            await session.rollback()
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            raise


if __name__ == "__main__":
    email = "opixabaja@miumg.edu.gt"
    asyncio.run(fix_user_cart(email))
