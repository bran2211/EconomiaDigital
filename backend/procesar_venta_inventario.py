#!/usr/bin/env python3
"""
Script para procesar inventario de ventas específicas.

Este script procesa ventas que:
- Tienen procesado_inventario = False
- Están en estado VALIDADO, AUTORIZADO, EN_CAMINO, ENTREGADO o CERRADO
- Necesitan descontar stock y registrar en kardex

Uso:
    python procesar_venta_inventario.py --venta-id ID [--dry-run]
    python procesar_venta_inventario.py --all [--dry-run]

Opciones:
    --venta-id ID  Procesa una venta específica por ID
    --all          Procesa TODAS las ventas sin procesar (¡Cuidado!)
    --dry-run      Muestra qué se haría sin ejecutar cambios
"""

import asyncio
import sys
import argparse
from datetime import datetime
from typing import List

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.future import select
from sqlalchemy import and_, or_

# Importar modelos
sys.path.insert(0, '.')
from app.infrastructure.orm.models import (
    VentaModel,
    EstadoVentaEnum,
    MovimientoInventarioModel
)
from app.core.config import settings
from app.infrastructure.repositories.venta_repository_impl import VentaRepositoryImpl


class VentaInventarioProcessor:
    """Procesador de inventario para ventas"""

    def __init__(self, session: AsyncSession, dry_run: bool = False):
        self.session = session
        self.dry_run = dry_run
        self.venta_repo = VentaRepositoryImpl(session)
        self.stats = {
            'ventas_encontradas': 0,
            'ventas_procesadas': 0,
            'ventas_saltadas': 0,
            'errores': 0
        }

    async def find_ventas_sin_procesar(self, venta_id: int = None) -> List[VentaModel]:
        """Encuentra ventas que no han sido procesadas en inventario"""

        # Estados válidos para procesar
        estados_validos = [
            EstadoVentaEnum.VALIDADO,
            EstadoVentaEnum.AUTORIZADO,
            EstadoVentaEnum.EN_CAMINO,
            EstadoVentaEnum.ENTREGADO,
            EstadoVentaEnum.CERRADO
        ]

        query = select(VentaModel).where(
            and_(
                VentaModel.procesado_inventario == False,
                VentaModel.estado.in_(estados_validos),
                VentaModel.deleted_at.is_(None)  # No eliminadas
            )
        )

        if venta_id:
            query = query.where(VentaModel.id == venta_id)

        result = await self.session.execute(query)
        ventas = result.scalars().all()

        self.stats['ventas_encontradas'] = len(ventas)
        return ventas

    async def verificar_kardex_existe(self, numero_venta: str) -> bool:
        """Verifica si ya existen movimientos en kardex para esta venta"""
        query = select(MovimientoInventarioModel).where(
            and_(
                MovimientoInventarioModel.doc_tipo == 'VENTA',
                MovimientoInventarioModel.doc_ref == numero_venta
            )
        )
        result = await self.session.execute(query)
        movimientos = result.scalars().all()
        return len(movimientos) > 0

    async def process_venta(self, venta: VentaModel) -> dict:
        """Procesa una venta individual"""
        resultado = {
            'venta_id': venta.id,
            'numero_venta': venta.numero_venta,
            'success': False,
            'error': None
        }

        try:
            print(f"\n{'[DRY-RUN] ' if self.dry_run else ''}Procesando venta #{venta.numero_venta} (ID: {venta.id})")
            print(f"  Estado: {venta.estado.value}")
            print(f"  Procesado inventario: {venta.procesado_inventario}")
            print(f"  Sucursal ID: {venta.sucursal_id}")

            # Verificar si ya existe en kardex (por si acaso)
            ya_existe = await self.verificar_kardex_existe(venta.numero_venta)
            if ya_existe:
                print(f"  ⚠️  ADVERTENCIA: Ya existen movimientos en kardex para esta venta")
                print(f"  ⏭️  Saltando esta venta para evitar duplicados")
                self.stats['ventas_saltadas'] += 1
                resultado['error'] = "Ya existe en kardex"
                return resultado

            if not self.dry_run:
                # Usar el método del repositorio que ya existe
                print(f"  🔄 Ejecutando marcar_inventario_procesado()...")
                await self.venta_repo.marcar_inventario_procesado(venta.id)
                resultado['success'] = True
                self.stats['ventas_procesadas'] += 1
                print(f"  ✓ Venta procesada exitosamente")
            else:
                print(f"  ✓ [DRY-RUN] Se procesaría esta venta")
                resultado['success'] = True

        except Exception as e:
            resultado['error'] = str(e)
            self.stats['errores'] += 1
            print(f"  ✗ Error: {e}")
            import traceback
            traceback.print_exc()

        return resultado

    async def process_all(self, venta_id: int = None):
        """Procesa todas las ventas pendientes"""
        print("=" * 80)
        print("PROCESAMIENTO DE INVENTARIO PARA VENTAS")
        print("=" * 80)

        if self.dry_run:
            print("\n⚠️  MODO DRY-RUN: No se realizarán cambios en la base de datos\n")

        # Buscar ventas
        print("\nBuscando ventas sin procesar inventario...")
        ventas = await self.find_ventas_sin_procesar(venta_id)

        if not ventas:
            print("\n✓ No hay ventas pendientes de procesar")
            return

        print(f"\n✓ Encontradas {len(ventas)} venta(s) para procesar\n")

        # Procesar cada venta
        for venta in ventas:
            resultado = await self.process_venta(venta)

        # Commit si no es dry-run
        if not self.dry_run and self.stats['ventas_procesadas'] > 0:
            await self.session.commit()
            print("\n✓ Cambios guardados en la base de datos")
        else:
            if self.dry_run:
                print("\n⚠️  DRY-RUN: Ningún cambio fue guardado")
            else:
                await self.session.rollback()

        # Mostrar resumen
        print("\n" + "=" * 80)
        print("RESUMEN")
        print("=" * 80)
        print(f"Ventas encontradas:    {self.stats['ventas_encontradas']}")
        print(f"Ventas procesadas:     {self.stats['ventas_procesadas']}")
        print(f"Ventas saltadas:       {self.stats['ventas_saltadas']}")
        print(f"Errores:               {self.stats['errores']}")
        print("=" * 80)


async def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Procesa inventario de ventas no procesadas'
    )
    parser.add_argument(
        '--venta-id',
        type=int,
        help='Procesa solo una venta específica por ID'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Procesa TODAS las ventas pendientes (usar con precaución)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Muestra qué se haría sin ejecutar cambios'
    )

    args = parser.parse_args()

    # Validar argumentos
    if not args.venta_id and not args.all:
        print("Error: Debes especificar --venta-id ID o --all")
        parser.print_help()
        sys.exit(1)

    # Crear engine y session
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with async_session() as session:
        try:
            processor = VentaInventarioProcessor(session, dry_run=args.dry_run)
            await processor.process_all(venta_id=args.venta_id)
        except KeyboardInterrupt:
            print("\n\n⚠️  Proceso interrumpido por el usuario")
            await session.rollback()
        except Exception as e:
            print(f"\n\n✗ Error fatal: {e}")
            await session.rollback()
            import traceback
            traceback.print_exc()
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
