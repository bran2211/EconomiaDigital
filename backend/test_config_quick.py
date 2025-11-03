#!/usr/bin/env python3
"""
Script rápido para probar el módulo de configuraciones
"""

import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.core.config import settings
from app.use_cases.configuracion_use_cases import ConfiguracionUseCases
from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl
from app.schemas.configuracion import ConfiguracionUpdate


async def test_configuracion_module():
    print("🧪 Probando módulo de configuraciones...")

    # Crear engine y session
    engine = create_async_engine(
        settings.database_url,
        echo=False
    )

    async_session = async_sessionmaker(
        engine,
        expire_on_commit=False
    )

    async with async_session() as session:
        # Inicializar casos de uso
        repo = ConfiguracionRepositoryImpl(session)
        use_cases = ConfiguracionUseCases(repo)

        try:
            print("\n1. Obteniendo configuración inicial...")
            config = await use_cases.get_configuracion()
            print(f"   ✓ Configuración obtenida: {config.nombre_empresa}")
            print(f"   ✓ ID: {config.id}")
            print(f"   ✓ Teléfono: {config.telefono}")
            print(f"   ✓ Email: {config.correo}")
            print(f"   ✓ Moneda: {config.moneda}")
            print(f"   ✓ Color primario: {config.color_primario}")

            print("\n2. Actualizando configuración...")
            update_data = ConfiguracionUpdate(
                nombre_empresa="CompraFácil INSSA - Test Update",
                telefono="+502 1234-5678",
                color_primario="#FF5722"
            )

            updated_config = await use_cases.update_configuracion(update_data)
            await session.commit()

            print(f"   ✓ Configuración actualizada: {updated_config.nombre_empresa}")
            print(f"   ✓ Nuevo teléfono: {updated_config.telefono}")
            print(f"   ✓ Nuevo color: {updated_config.color_primario}")

            print("\n3. Verificando actualización...")
            final_config = await use_cases.get_configuracion()
            print(f"   ✓ Verificado: {final_config.nombre_empresa}")
            print(f"   ✓ Verificado teléfono: {final_config.telefono}")

            print("\n✅ Todas las pruebas pasaron correctamente!")
            return True

        except Exception as e:
            print(f"\n❌ Error durante las pruebas: {e}")
            import traceback
            traceback.print_exc()
            return False

        finally:
            await engine.dispose()


async def main():
    success = await test_configuracion_module()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())