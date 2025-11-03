#!/usr/bin/env python3
"""
Script de diagnóstico para verificar el estado de las compras y kardex.

Similar al diagnóstico de ventas, pero para compras.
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
    CompraModel,
    DetalleCompraModel,
    MovimientoInventarioModel,
    EstadoCompraEnum
)
from app.core.config import settings


async def diagnostico():
    """Ejecuta diagnóstico completo de compras"""

    print("=" * 80)
    print("DIAGNÓSTICO DE COMPRAS Y KARDEX")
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
            # 1. Total de compras
            query_total = select(func.count(CompraModel.id))
            result = await session.execute(query_total)
            total_compras = result.scalar()

            print(f"\n📊 ESTADÍSTICAS GENERALES")
            print(f"{'─' * 80}")
            print(f"Total de compras en BD:     {total_compras}")

            # 2. Compras por estado
            print(f"\n📋 COMPRAS POR ESTADO")
            print(f"{'─' * 80}")
            for estado in EstadoCompraEnum:
                query = select(func.count(CompraModel.id)).where(CompraModel.estado == estado)
                result = await session.execute(query)
                count = result.scalar()
                print(f"  {estado.value:15} {count}")

            # 3. Compras procesadas/no procesadas
            print(f"\n🔄 PROCESAMIENTO DE INVENTARIO")
            print(f"{'─' * 80}")

            query_procesado = select(func.count(CompraModel.id)).where(
                CompraModel.procesado_inventario == True
            )
            result = await session.execute(query_procesado)
            procesadas = result.scalar()

            query_no_procesado = select(func.count(CompraModel.id)).where(
                or_(
                    CompraModel.procesado_inventario == False,
                    CompraModel.procesado_inventario.is_(None)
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
                MovimientoInventarioModel.doc_tipo == 'COMPRA'
            )
            result = await session.execute(query_kardex)
            movimientos_compra = result.scalar()

            print(f"Movimientos con doc_tipo='COMPRA':  {movimientos_compra}")

            # 5. Compras validadas sin procesamiento
            print(f"\n⚠️  COMPRAS VALIDADAS/AUTORIZADAS SIN PROCESAR INVENTARIO")
            print(f"{'─' * 80}")

            query_validadas_sin_procesar = select(CompraModel).where(
                and_(
                    CompraModel.estado.in_([
                        EstadoCompraEnum.VALIDADO,
                        EstadoCompraEnum.AUTORIZADO,
                        EstadoCompraEnum.RECIBIDO,
                        EstadoCompraEnum.CERRADO
                    ]),
                    or_(
                        CompraModel.procesado_inventario == False,
                        CompraModel.procesado_inventario.is_(None)
                    )
                )
            ).limit(10)

            result = await session.execute(query_validadas_sin_procesar)
            compras = result.scalars().all()

            if compras:
                print(f"Encontradas {len(compras)} compras sin procesamiento (mostrando primeras 10):\n")
                for compra in compras:
                    print(f"  ID: {compra.id:4} | Número: {compra.numero_compra:15} | "
                          f"Estado: {compra.estado.value:12} | "
                          f"Fecha: {compra.fecha_compra.strftime('%Y-%m-%d') if compra.fecha_compra else 'N/A':12} | "
                          f"Total: Q{compra.total:8.2f}")
            else:
                print("✓ No hay compras validadas sin procesamiento")

            # 6. Compras procesadas sin movimientos en kardex
            print(f"\n🔍 COMPRAS PROCESADAS SIN MOVIMIENTOS EN KARDEX")
            print(f"{'─' * 80}")

            # Obtener compras procesadas
            query_procesadas = select(CompraModel).where(
                and_(
                    CompraModel.procesado_inventario == True
                )
            ).limit(20)

            result = await session.execute(query_procesadas)
            compras_procesadas = result.scalars().all()

            compras_sin_kardex = []
            for compra in compras_procesadas:
                # Verificar si tiene movimientos en kardex
                query_check = select(func.count(MovimientoInventarioModel.id)).where(
                    and_(
                        MovimientoInventarioModel.doc_tipo == 'COMPRA',
                        MovimientoInventarioModel.doc_ref == compra.numero_compra
                    )
                )
                result_check = await session.execute(query_check)
                count = result_check.scalar()

                if count == 0:
                    compras_sin_kardex.append(compra)

            if compras_sin_kardex:
                print(f"Encontradas {len(compras_sin_kardex)} compras procesadas sin kardex (mostrando primeras 10):\n")
                for compra in compras_sin_kardex[:10]:
                    print(f"  ID: {compra.id:4} | Número: {compra.numero_compra:15} | "
                          f"Estado: {compra.estado.value:12} | "
                          f"Fecha: {compra.fecha_compra.strftime('%Y-%m-%d') if compra.fecha_compra else 'N/A':12} | "
                          f"Total: Q{compra.total:8.2f}")

                print(f"\n💡 SOLUCIÓN:")
                print(f"   Estas compras PUEDEN reprocesarse con:")
                print(f"   python reprocesar_compras_kardex.py")
            else:
                print("✓ Todas las compras procesadas tienen movimientos en kardex")

            # 7. Última compra creada (para ver el estado)
            print(f"\n🔍 ÚLTIMA COMPRA CREADA")
            print(f"{'─' * 80}")

            query_ultima = select(CompraModel).order_by(CompraModel.created_at.desc()).limit(1)
            result = await session.execute(query_ultima)
            ultima_compra = result.scalar_one_or_none()

            if ultima_compra:
                print(f"  ID: {ultima_compra.id}")
                print(f"  Número: {ultima_compra.numero_compra}")
                print(f"  Estado: {ultima_compra.estado.value}")
                print(f"  Procesado inventario: {'SÍ' if ultima_compra.procesado_inventario else 'NO'}")
                print(f"  Fecha compra: {ultima_compra.fecha_compra.strftime('%Y-%m-%d') if ultima_compra.fecha_compra else 'N/A'}")
                print(f"  Total: Q{ultima_compra.total:.2f}")

                # Verificar si tiene movimientos
                query_mov = select(func.count(MovimientoInventarioModel.id)).where(
                    and_(
                        MovimientoInventarioModel.doc_tipo == 'COMPRA',
                        MovimientoInventarioModel.doc_ref == ultima_compra.numero_compra
                    )
                )
                result_mov = await session.execute(query_mov)
                count_mov = result_mov.scalar()
                print(f"  Movimientos en kardex: {count_mov}")

            # 8. Resumen y recomendaciones
            print(f"\n{'=' * 80}")
            print(f"RESUMEN Y RECOMENDACIONES")
            print(f"{'=' * 80}")

            if no_procesadas > 0 and procesadas == 0:
                print(f"\n⚠️  SITUACIÓN: Tienes {no_procesadas} compras pero NINGUNA tiene")
                print(f"   procesado_inventario = True")
                print(f"\n💡 ACCIÓN RECOMENDADA:")
                print(f"   1. Las compras necesitan ser validadas/autorizadas marcando")
                print(f"      la opción 'Procesar Inventario' en el frontend")
                print(f"   2. O ejecutar: python reprocesar_compras_kardex.py")

            elif len(compras_sin_kardex) > 0:
                print(f"\n⚠️  SITUACIÓN: Tienes {len(compras_sin_kardex)} compras procesadas sin movimientos")
                print(f"   en kardex")
                print(f"\n💡 ACCIÓN RECOMENDADA:")
                print(f"   Ejecutar: python reprocesar_compras_kardex.py")

            elif no_procesadas > 0:
                print(f"\n⚠️  SITUACIÓN: Tienes {no_procesadas} compras validadas sin procesar")
                print(f"\n💡 ACCIÓN RECOMENDADA:")
                print(f"   Las compras necesitan ser procesadas marcando 'Procesar Inventario'")
                print(f"   O ejecutar: python reprocesar_compras_kardex.py")

            else:
                print(f"\n✓ Todo está en orden:")
                print(f"   - Las compras validadas están procesadas")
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
