#!/usr/bin/env python3
"""Script para crear productos de prueba"""
import asyncio
from decimal import Decimal
from datetime import datetime

from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import ProductoModel, TipoCategoriaModel, ClaseCategoriaModel


PRODUCTOS_DEMO = [
    {
        "codigo": "PROD-001",
        "nombre": "Refrigerador Samsung 18 pies",
        "marca": "Samsung",
        "modelo": "RF-18",
        "precio_unitario": Decimal("4500.00"),
        "saldo": 10,
        "tipo_nombre": "ELECTRODOMÉSTICOS",
        "clase_nombre": "REFRIGERADORES",
        "en_oferta": False
    },
    {
        "codigo": "PROD-002",
        "nombre": "Lavadora LG 20 libras",
        "marca": "LG",
        "modelo": "WM-20",
        "precio_unitario": Decimal("3200.00"),
        "saldo": 15,
        "tipo_nombre": "ELECTRODOMÉSTICOS",
        "clase_nombre": "LAVADORAS",
        "en_oferta": True,
        "precio_oferta": Decimal("2800.00"),
        "descuento_porcentaje": 12
    },
    {
        "codigo": "PROD-003",
        "nombre": "Televisor Sony 55 pulgadas",
        "marca": "Sony",
        "modelo": "BRAVIA-55",
        "precio_unitario": Decimal("5500.00"),
        "saldo": 8,
        "tipo_nombre": "ELECTRÓNICOS",
        "clase_nombre": "TELEVISORES",
        "en_oferta": False
    },
    {
        "codigo": "PROD-004",
        "nombre": "Microondas Panasonic 1.2 CF",
        "marca": "Panasonic",
        "modelo": "NN-12",
        "precio_unitario": Decimal("850.00"),
        "saldo": 20,
        "tipo_nombre": "ELECTRODOMÉSTICOS",
        "clase_nombre": "MICROONDAS",
        "en_oferta": True,
        "precio_oferta": Decimal("750.00"),
        "descuento_porcentaje": 12
    },
    {
        "codigo": "PROD-005",
        "nombre": "Laptop HP Pavilion i5",
        "marca": "HP",
        "modelo": "Pavilion-15",
        "precio_unitario": Decimal("6500.00"),
        "saldo": 5,
        "tipo_nombre": "ELECTRÓNICOS",
        "clase_nombre": "COMPUTADORAS",
        "en_oferta": False
    },
    {
        "codigo": "PROD-006",
        "nombre": "Sofá 3 plazas",
        "marca": "Confort",
        "modelo": "SF-3P",
        "precio_unitario": Decimal("3500.00"),
        "saldo": 12,
        "tipo_nombre": "MUEBLES",
        "clase_nombre": "SALAS",
        "en_oferta": False
    },
    {
        "codigo": "PROD-007",
        "nombre": "Estufa Mabe 4 quemadores",
        "marca": "Mabe",
        "modelo": "EM-4Q",
        "precio_unitario": Decimal("2200.00"),
        "saldo": 10,
        "tipo_nombre": "ELECTRODOMÉSTICOS",
        "clase_nombre": "ESTUFAS",
        "en_oferta": True,
        "precio_oferta": Decimal("1950.00"),
        "descuento_porcentaje": 11
    },
    {
        "codigo": "PROD-008",
        "nombre": "Aire Acondicionado Carrier 12000 BTU",
        "marca": "Carrier",
        "modelo": "CA-12K",
        "precio_unitario": Decimal("3800.00"),
        "saldo": 7,
        "tipo_nombre": "ELECTRODOMÉSTICOS",
        "clase_nombre": "AIRES ACONDICIONADOS",
        "en_oferta": False
    },
    {
        "codigo": "PROD-009",
        "nombre": "Mesa de comedor 6 sillas",
        "marca": "Elegance",
        "modelo": "MC-6S",
        "precio_unitario": Decimal("4200.00"),
        "saldo": 6,
        "tipo_nombre": "MUEBLES",
        "clase_nombre": "COMEDORES",
        "en_oferta": False
    },
    {
        "codigo": "PROD-010",
        "nombre": "Smartphone Samsung Galaxy A54",
        "marca": "Samsung",
        "modelo": "A54-5G",
        "precio_unitario": Decimal("2800.00"),
        "saldo": 25,
        "tipo_nombre": "ELECTRÓNICOS",
        "clase_nombre": "CELULARES",
        "en_oferta": True,
        "precio_oferta": Decimal("2500.00"),
        "descuento_porcentaje": 11
    }
]


async def get_or_create_categoria(session, tipo_nombre: str, clase_nombre: str):
    """Obtiene o crea el tipo y clase de categoría"""
    # Buscar tipo
    result = await session.execute(
        select(TipoCategoriaModel).where(TipoCategoriaModel.nombre == tipo_nombre)
    )
    tipo = result.scalar_one_or_none()

    if not tipo:
        print(f"⚠ Tipo '{tipo_nombre}' no encontrado, usando tipo por defecto")
        result = await session.execute(select(TipoCategoriaModel).limit(1))
        tipo = result.scalar_one()

    # Buscar clase
    result = await session.execute(
        select(ClaseCategoriaModel).where(
            ClaseCategoriaModel.tipo_id == tipo.id_tipo,
            ClaseCategoriaModel.nombre == clase_nombre
        )
    )
    clase = result.scalar_one_or_none()

    if not clase:
        print(f"⚠ Clase '{clase_nombre}' no encontrada para tipo '{tipo_nombre}', usando primera clase disponible")
        result = await session.execute(
            select(ClaseCategoriaModel).where(ClaseCategoriaModel.tipo_id == tipo.id_tipo).limit(1)
        )
        clase = result.scalar_one_or_none()

        if not clase:
            print(f"❌ No hay clases para el tipo '{tipo_nombre}'")
            return None, None

    return tipo, clase


async def seed_productos():
    """Crear productos de prueba"""
    async with AsyncSessionLocal() as session:
        try:
            print("=" * 60)
            print("🌱 CREANDO PRODUCTOS DE PRUEBA")
            print("=" * 60)

            productos_creados = 0

            for producto_data in PRODUCTOS_DEMO:
                # Verificar si ya existe
                result = await session.execute(
                    select(ProductoModel).where(ProductoModel.codigo == producto_data["codigo"])
                )
                exists = result.scalar_one_or_none()

                if exists:
                    print(f"⏭ Producto {producto_data['codigo']} ya existe, saltando...")
                    continue

                # Obtener categorías
                tipo, clase = await get_or_create_categoria(
                    session,
                    producto_data["tipo_nombre"],
                    producto_data["clase_nombre"]
                )

                if not tipo or not clase:
                    print(f"❌ No se pudo crear producto {producto_data['codigo']}: categorías no encontradas")
                    continue

                # Crear producto
                producto = ProductoModel(
                    codigo=producto_data["codigo"],
                    nombre=producto_data["nombre"],
                    marca=producto_data.get("marca"),
                    modelo=producto_data.get("modelo"),
                    precio_unitario=producto_data["precio_unitario"],
                    saldo=producto_data["saldo"],
                    tipo_id=tipo.id_tipo,
                    clase_id=clase.id_clase,
                    is_status=True,
                    en_oferta=producto_data.get("en_oferta", False),
                    precio_oferta=producto_data.get("precio_oferta"),
                    descuento_porcentaje=producto_data.get("descuento_porcentaje"),
                    slug=producto_data["nombre"].lower().replace(" ", "-"),
                    created_at=datetime.now()
                )

                session.add(producto)
                productos_creados += 1

                status_oferta = ""
                if producto.en_oferta:
                    status_oferta = f" (EN OFERTA: Q{producto.precio_oferta} - {producto.descuento_porcentaje}% OFF)"

                print(f"✅ Creado: {producto.codigo} - {producto.nombre} - Q{producto.precio_unitario}{status_oferta}")

            await session.commit()

            print("\n" + "=" * 60)
            print(f"🎉 COMPLETADO: {productos_creados} productos creados")
            print("=" * 60)

        except Exception as e:
            await session.rollback()
            print(f"❌ ERROR: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(seed_productos())
