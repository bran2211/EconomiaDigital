#!/usr/bin/env python3
"""
Script de diagnóstico para verificar el estado de las ventas y kardex.

Este script muestra información sobre:
- Cuántas ventas hay en total
- Cuántas están en estado VALIDADO
- Cuántas tienen procesado_inventario = True/False
- Cuántos movimientos hay en kardex con doc_tipo='VENTA'
- Ejemplo de ventas que podrían necesitar reprocesamiento
"""

import asyncio
import sys
from datetime import datetime

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.future import select
from sqlalchemy import and_, func, or_

# Importar modelos
sys.path.insert(0, '.')
from app.infrastructure.orm.models import (
    VentaModel,
    DetalleVentaModel,
    MovimientoInventarioModel,
    EstadoVentaEnum
)
from app.core.config import settings


async def diagnostico():
    """Ejecuta diagnóstico completo"""

    print("=" * 80)
    print("DIAGNÓSTICO DE VENTAS Y KARDEX")
    print("=" * 80)

    # Crear engine y session
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with async_session() as session:
        try:
            # 1. Total de ventas
            query_total = select(func.count(VentaModel.id))
            result = await session.execute(query_total)
            total_ventas = result.scalar()

            print(f"\n📊 ESTADÍSTICAS GENERALES")
            print(f"{'─' * 80}")
            print(f"Total de ventas en BD:     {total_ventas}")

            # 2. Ventas por estado
            print(f"\n📋 VENTAS POR ESTADO")
            print(f"{'─' * 80}")
            for estado in EstadoVentaEnum:
                query = select(func.count(VentaModel.id)).where(VentaModel.estado == estado)
                result = await session.execute(query)
                count = result.scalar()
                print(f"  {estado.value:15} {count}")

            # 3. Ventas procesadas/no procesadas
            print(f"\n🔄 PROCESAMIENTO DE INVENTARIO")
            print(f"{'─' * 80}")

            query_procesado = select(func.count(VentaModel.id)).where(
                VentaModel.procesado_inventario == True
            )
            result = await session.execute(query_procesado)
            procesadas = result.scalar()

            query_no_procesado = select(func.count(VentaModel.id)).where(
                or_(
                    VentaModel.procesado_inventario == False,
                    VentaModel.procesado_inventario.is_(None)
                )
            )
            result = await session.execute(query_no_procesado)
            no_procesadas = result.scalar()

            print(f"Con procesado_inventario = True:    {procesadas}")
            print(f"Con procesado_inventario = False:   {no_procesadas}")

            # 4. Movimientos en kardex
            print(f"\n📦 MOVIMIENTOS EN KARDEX")
            print(f"{'─' * 80}")

            query_kardex = select(func.count(MovimientoInventarioModel.id)).where(
                MovimientoInventarioModel.doc_tipo == 'VENTA'
            )
            result = await session.execute(query_kardex)
            movimientos_venta = result.scalar()

            print(f"Movimientos con doc_tipo='VENTA':   {movimientos_venta}")

            # 5. Ventas validadas sin procesamiento
            print(f"\n⚠️  VENTAS VALIDADAS SIN PROCESAR INVENTARIO")
            print(f"{'─' * 80}")

            query_validadas_sin_procesar = select(VentaModel).where(
                and_(
                    VentaModel.estado == EstadoVentaEnum.VALIDADO,
                    or_(
                        VentaModel.procesado_inventario == False,
                        VentaModel.procesado_inventario.is_(None)
                    )
                )
            ).limit(10)

            result = await session.execute(query_validadas_sin_procesar)
            ventas = result.scalars().all()

            if ventas:
                print(f"Encontradas {len(ventas)} ventas validadas sin procesamiento (mostrando primeras 10):\n")
                for venta in ventas:
                    print(f"  ID: {venta.id:4} | Número: {venta.numero_venta:15} | "
                          f"Fecha: {venta.fecha_venta.strftime('%Y-%m-%d') if venta.fecha_venta else 'N/A':12} | "
                          f"Total: Q{venta.total:8.2f}")
            else:
                print("✓ No hay ventas validadas sin procesamiento")

            # 6. Ventas procesadas sin movimientos en kardex
            print(f"\n🔍 VENTAS PROCESADAS SIN MOVIMIENTOS EN KARDEX")
            print(f"{'─' * 80}")

            # Obtener ventas procesadas
            query_procesadas = select(VentaModel).where(
                and_(
                    VentaModel.procesado_inventario == True,
                    VentaModel.estado == EstadoVentaEnum.VALIDADO
                )
            ).limit(20)

            result = await session.execute(query_procesadas)
            ventas_procesadas = result.scalars().all()

            ventas_sin_kardex = []
            for venta in ventas_procesadas:
                # Verificar si tiene movimientos en kardex
                query_check = select(func.count(MovimientoInventarioModel.id)).where(
                    and_(
                        MovimientoInventarioModel.doc_tipo == 'VENTA',
                        MovimientoInventarioModel.doc_ref == venta.numero_venta
                    )
                )
                result_check = await session.execute(query_check)
                count = result_check.scalar()

                if count == 0:
                    ventas_sin_kardex.append(venta)

            if ventas_sin_kardex:
                print(f"Encontradas {len(ventas_sin_kardex)} ventas procesadas sin kardex (mostrando primeras 10):\n")
                for venta in ventas_sin_kardex[:10]:
                    print(f"  ID: {venta.id:4} | Número: {venta.numero_venta:15} | "
                          f"Fecha: {venta.fecha_venta.strftime('%Y-%m-%d') if venta.fecha_venta else 'N/A':12} | "
                          f"Total: Q{venta.total:8.2f}")

                print(f"\n💡 SOLUCIÓN:")
                print(f"   Estas ventas PUEDEN reprocesarse con:")
                print(f"   python reprocesar_ventas_kardex.py")
            else:
                print("✓ Todas las ventas procesadas tienen movimientos en kardex")

            # 7. Resumen y recomendaciones
            print(f"\n{'=' * 80}")
            print(f"RESUMEN Y RECOMENDACIONES")
            print(f"{'=' * 80}")

            if no_procesadas > 0 and procesadas == 0:
                print(f"\n⚠️  SITUACIÓN: Tienes {no_procesadas} ventas validadas pero NINGUNA tiene")
                print(f"   procesado_inventario = True")
                print(f"\n💡 ACCIÓN RECOMENDADA:")
                print(f"   1. Las ventas necesitan ser 'validadas' marcando la opción")
                print(f"      'Procesar Inventario' en el frontend")
                print(f"   2. O se puede crear un script para marcar ventas validadas")
                print(f"      como procesadas y crear los movimientos")

            elif len(ventas_sin_kardex) > 0:
                print(f"\n✓ SITUACIÓN: Tienes {len(ventas_sin_kardex)} ventas procesadas sin movimientos")
                print(f"   en kardex")
                print(f"\n💡 ACCIÓN RECOMENDADA:")
                print(f"   Ejecutar: python reprocesar_ventas_kardex.py")

            else:
                print(f"\n✓ Todo está en orden:")
                print(f"   - Las ventas validadas están procesadas")
                print(f"   - Todas tienen movimientos en kardex")

            print(f"\n{'=' * 80}")

        except Exception as e:
            print(f"\n✗ Error durante el diagnóstico: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(diagnostico())
