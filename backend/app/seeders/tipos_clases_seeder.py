"""
Seeder para Tipos y Clases de Categoría
Ejecutar con: python -m app.seeders.tipos_clases_seeder
"""
import asyncio
import json
from datetime import datetime
from typing import List, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.domain.entities.tipo_categoria import TipoCategoria
from app.domain.entities.clase_categoria import ClaseCategoria
from app.infrastructure.repositories.tipo_categoria_repository_impl import TipoCategoriaRepositoryImpl
from app.infrastructure.repositories.clase_categoria_repository_impl import ClaseCategoriaRepositoryImpl


# Data para seeders
TIPOS_DATA = [
    {
        "id_tipo": 100,
        "nombre": "ELECTRODOMÉSTICOS",
        "slug": "electrodomesticos",
        "descripcion": "Aparatos eléctricos para el hogar",
        "orden": 1,
        "is_active": True,
        "meta_title": "Electrodomésticos - CompraFácil",
        "meta_description": "Encuentra los mejores electrodomésticos para tu hogar"
    },
    {
        "id_tipo": 200,
        "nombre": "MUEBLES",
        "slug": "muebles",
        "descripcion": "Muebles y mobiliario para el hogar",
        "orden": 2,
        "is_active": True,
        "meta_title": "Muebles - CompraFácil",
        "meta_description": "Muebles de calidad para tu hogar"
    },
    {
        "id_tipo": 300,
        "nombre": "ELECTRÓNICOS",
        "slug": "electronicos",
        "descripcion": "Dispositivos electrónicos y tecnología",
        "orden": 3,
        "is_active": True,
        "meta_title": "Electrónicos - CompraFácil",
        "meta_description": "Tecnología y dispositivos electrónicos"
    }
]

CLASES_DATA = [
    # Electrodomésticos (100)
    {
        "id_clase": 100001,
        "tipo_id": 100,
        "nombre": "REFRIGERADORES",
        "slug": "refrigeradores",
        "descripcion": "Refrigeradores y frigoríficos",
        "orden": 1,
        "is_active": True
    },
    {
        "id_clase": 100002,
        "tipo_id": 100,
        "nombre": "CONGELADORES",
        "slug": "congeladores",
        "descripcion": "Congeladores verticales y horizontales",
        "orden": 2,
        "is_active": True
    },
    {
        "id_clase": 100003,
        "tipo_id": 100,
        "nombre": "LAVADORAS",
        "slug": "lavadoras",
        "descripcion": "Lavadoras automáticas y semiautomáticas",
        "orden": 3,
        "is_active": True
    },
    {
        "id_clase": 100004,
        "tipo_id": 100,
        "nombre": "SECADORAS",
        "slug": "secadoras",
        "descripcion": "Secadoras de ropa",
        "orden": 4,
        "is_active": True
    },
    {
        "id_clase": 100005,
        "tipo_id": 100,
        "nombre": "MICROONDAS",
        "slug": "microondas",
        "descripcion": "Hornos microondas",
        "orden": 5,
        "is_active": True
    },
    
    # Muebles (200)
    {
        "id_clase": 200001,
        "tipo_id": 200,
        "nombre": "SALAS",
        "slug": "salas",
        "descripcion": "Muebles para sala de estar",
        "orden": 1,
        "is_active": True
    },
    {
        "id_clase": 200002,
        "tipo_id": 200,
        "nombre": "COMEDORES",
        "slug": "comedores",
        "descripcion": "Mesas y sillas de comedor",
        "orden": 2,
        "is_active": True
    },
    {
        "id_clase": 200003,
        "tipo_id": 200,
        "nombre": "DORMITORIOS",
        "slug": "dormitorios",
        "descripcion": "Muebles para dormitorio",
        "orden": 3,
        "is_active": True
    },
    {
        "id_clase": 200004,
        "tipo_id": 200,
        "nombre": "OFICINA",
        "slug": "oficina",
        "descripcion": "Muebles de oficina y estudio",
        "orden": 4,
        "is_active": True
    },
    
    # Electrónicos (300)
    {
        "id_clase": 300001,
        "tipo_id": 300,
        "nombre": "TELEVISORES",
        "slug": "televisores",
        "descripcion": "Televisores y pantallas",
        "orden": 1,
        "is_active": True
    },
    {
        "id_clase": 300002,
        "tipo_id": 300,
        "nombre": "COMPUTADORAS",
        "slug": "computadoras",
        "descripcion": "Computadoras de escritorio y portátiles",
        "orden": 2,
        "is_active": True
    },
    {
        "id_clase": 300003,
        "tipo_id": 300,
        "nombre": "CELULARES",
        "slug": "celulares",
        "descripcion": "Teléfonos móviles y smartphones",
        "orden": 3,
        "is_active": True
    },
    {
        "id_clase": 300004,
        "tipo_id": 300,
        "nombre": "AUDIO",
        "slug": "audio",
        "descripcion": "Equipos de audio y sonido",
        "orden": 4,
        "is_active": True
    }
]


class TiposClasesSeeder:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.tipo_repo = TipoCategoriaRepositoryImpl(session)
        self.clase_repo = ClaseCategoriaRepositoryImpl(session)

    async def seed_tipos(self) -> Dict[str, int]:
        """Seed tipos de categoría"""
        print("🌱 Insertando tipos de categoría...")
        
        created = 0
        skipped = 0
        
        for tipo_data in TIPOS_DATA:
            try:
                # Check if exists
                existing = await self.tipo_repo.get_by_id_tipo(tipo_data["id_tipo"])
                if existing:
                    print(f"   ⚠️  Tipo {tipo_data['id_tipo']} ({tipo_data['nombre']}) ya existe")
                    skipped += 1
                    continue
                
                # Create entity
                tipo = TipoCategoria(
                    id_tipo=tipo_data["id_tipo"],
                    nombre=tipo_data["nombre"],
                    slug=tipo_data["slug"],
                    descripcion=tipo_data["descripcion"],
                    orden=tipo_data["orden"],
                    is_active=tipo_data["is_active"],
                    meta_title=tipo_data.get("meta_title"),
                    meta_description=tipo_data.get("meta_description"),
                    created_at=datetime.utcnow()
                )
                
                await self.tipo_repo.create(tipo)
                print(f"   ✅ Creado tipo {tipo_data['id_tipo']} - {tipo_data['nombre']}")
                created += 1
                
            except Exception as e:
                print(f"   ❌ Error creando tipo {tipo_data['id_tipo']}: {e}")
        
        await self.session.commit()
        print(f"📊 Tipos: {created} creados, {skipped} existían")
        return {"created": created, "skipped": skipped}

    async def seed_clases(self) -> Dict[str, int]:
        """Seed clases de categoría"""
        print("\n🌱 Insertando clases de categoría...")
        
        created = 0
        skipped = 0
        errors = 0
        
        for clase_data in CLASES_DATA:
            try:
                # Check if exists
                existing = await self.clase_repo.get_by_id_clase(clase_data["id_clase"])
                if existing:
                    print(f"   ⚠️  Clase {clase_data['id_clase']} ({clase_data['nombre']}) ya existe")
                    skipped += 1
                    continue
                
                # Verify tipo exists
                tipo = await self.tipo_repo.get_by_id_tipo(clase_data["tipo_id"])
                if not tipo:
                    print(f"   ❌ Tipo {clase_data['tipo_id']} no existe para clase {clase_data['id_clase']}")
                    errors += 1
                    continue
                
                # Create entity
                clase = ClaseCategoria(
                    id_clase=clase_data["id_clase"],
                    tipo_id=clase_data["tipo_id"],
                    nombre=clase_data["nombre"],
                    slug=clase_data["slug"],
                    descripcion=clase_data["descripcion"],
                    orden=clase_data["orden"],
                    is_active=clase_data["is_active"],
                    meta_title=clase_data.get("meta_title"),
                    meta_description=clase_data.get("meta_description"),
                    created_at=datetime.utcnow()
                )
                
                await self.clase_repo.create(clase)
                print(f"   ✅ Creada clase {clase_data['id_clase']} - {clase_data['nombre']} (tipo {clase_data['tipo_id']})")
                created += 1
                
            except Exception as e:
                print(f"   ❌ Error creando clase {clase_data['id_clase']}: {e}")
                errors += 1
        
        await self.session.commit()
        print(f"📊 Clases: {created} creadas, {skipped} existían, {errors} errores")
        return {"created": created, "skipped": skipped, "errors": errors}

    async def run(self):
        """Ejecutar seeder completo"""
        print("🚀 Iniciando seeder de tipos y clases de categoría")
        print("=" * 50)
        
        start_time = datetime.now()
        
        try:
            # Seed tipos first
            tipos_result = await self.seed_tipos()
            
            # Then seed clases
            clases_result = await self.seed_clases()
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            print("\n" + "=" * 50)
            print("🎉 Seeder completado exitosamente!")
            print(f"⏱️  Tiempo total: {duration:.2f} segundos")
            print(f"📈 Tipos: {tipos_result['created']} creados")
            print(f"📈 Clases: {clases_result['created']} creadas")
            
            return True
            
        except Exception as e:
            print(f"\n❌ Error durante el seeding: {e}")
            await self.session.rollback()
            return False


async def main():
    """Función principal para ejecutar el seeder"""
    try:
        # Get database session
        async with AsyncSessionLocal() as session:
            seeder = TiposClasesSeeder(session)
            success = await seeder.run()
            
            if success:
                print("\n✅ Seeder ejecutado correctamente")
                exit(0)
            else:
                print("\n❌ Seeder falló")
                exit(1)
                
    except Exception as e:
        print(f"❌ Error conectando a la base de datos: {e}")
        exit(1)


if __name__ == "__main__":
    asyncio.run(main())