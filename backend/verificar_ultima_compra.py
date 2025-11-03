#!/usr/bin/env python3
"""Script para verificar la última compra y sus movimientos en kardex"""

import asyncio
import sys
sys.path.insert(0, '.')

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from app.core.config import settings


async def verificar():
    engine = create_async_engine(settings.database_url, echo=False)

    async with engine.begin() as conn:
        print("=" * 80)
        print("VERIFICACIÓN DE ÚLTIMA COMPRA")
        print("=" * 80)

        # Última compra
        result = await conn.execute(text('''
            SELECT
                id,
                numero_compra,
                estado,
                procesado_inventario,
                procesado_caja,
                total,
                sucursal_id,
                created_at
            FROM compras
            ORDER BY created_at DESC
            LIMIT 1
        '''))
        compra = result.fetchone()

        if not compra:
            print("\n❌ No hay compras en la base de datos")
            return

        compra_id = compra[0]
        numero_compra = compra[1]

        print(f"\n📦 COMPRA:")
        print(f"   ID: {compra[0]}")
        print(f"   Número: {compra[1]}")
        print(f"   Estado: {compra[2]}")
        print(f"   Procesado Inventario: {'✅ SÍ' if compra[3] else '❌ NO'}")
        print(f"   Procesado Caja: {'✅ SÍ' if compra[4] else '❌ NO'}")
        print(f"   Total: Q{compra[5]}")
        print(f"   Sucursal ID: {compra[6]}")
        print(f"   Fecha: {compra[7]}")

        # Verificar detalles
        result = await conn.execute(text(f'''
            SELECT
                dc.id,
                dc.producto_id,
                p.nombre,
                dc.cantidad,
                dc.costo_unitario
            FROM detalle_compras dc
            JOIN productos p ON p.id = dc.producto_id
            WHERE dc.compra_id = {compra_id}
        '''))
        detalles = result.fetchall()

        print(f"\n📋 DETALLES ({len(detalles)} productos):")
        for det in detalles:
            print(f"   - Producto ID {det[1]}: {det[2]}")
            print(f"     Cantidad: {det[3]} unidades")
            print(f"     Costo: Q{det[4]}")

        # Verificar movimientos en kardex
        result = await conn.execute(text(f'''
            SELECT
                id,
                producto_id,
                fecha,
                tipo,
                cantidad_in,
                cantidad_out,
                costo_unitario,
                saldo_anterior,
                saldo_nuevo,
                bodega_destino_id
            FROM movimientos_inventario
            WHERE doc_tipo = 'COMPRA' AND doc_ref = '{numero_compra}'
        '''))
        movimientos = result.fetchall()

        print(f"\n📊 MOVIMIENTOS EN KARDEX ({len(movimientos)}):")
        if movimientos:
            for mov in movimientos:
                print(f"   ✅ Movimiento ID {mov[0]}:")
                print(f"      Producto ID: {mov[1]}")
                print(f"      Tipo: {mov[3]}")
                print(f"      Entrada: {mov[4]} unidades")
                print(f"      Costo: Q{mov[6]}")
                print(f"      Saldo: {mov[7]} → {mov[8]}")
                print(f"      Bodega destino: {mov[9]}")
        else:
            print("   ❌ NO HAY MOVIMIENTOS EN KARDEX")
            print("\n🔍 DIAGNÓSTICO:")
            if not compra[3]:
                print("   ⚠️  La compra NO está marcada como procesada (procesado_inventario = False)")
                print("   ℹ️  Esto significa que no se llamó a marcar_inventario_procesado()")
                print("\n💡 SOLUCIÓN:")
                print("   1. Verifica que al validar la compra esté marcada la opción 'Procesar Inventario'")
                print("   2. O ejecuta el script de reprocesamiento:")
                print(f"      python3 reprocesar_compras_kardex.py --compra-id {compra_id}")
            else:
                print("   ⚠️  La compra está marcada como procesada pero no hay movimientos")
                print("   ℹ️  Posible error al crear los movimientos")
                print("\n💡 SOLUCIÓN:")
                print("   Ejecuta el script de reprocesamiento para crear los movimientos:")
                print(f"      python3 reprocesar_compras_kardex.py --compra-id {compra_id}")

        # Verificar también en movimientos_stock
        result = await conn.execute(text(f'''
            SELECT COUNT(*)
            FROM movimientos_stock
            WHERE referencia = 'COMPRA-{numero_compra}'
        '''))
        mov_stock_count = result.scalar()

        print(f"\n📈 MOVIMIENTOS EN STOCK: {mov_stock_count}")

        print("\n" + "=" * 80)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(verificar())
