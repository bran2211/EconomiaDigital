import asyncio
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.domain.entities.proveedor import (
    Proveedor,
    ProveedorContacto,
    ProveedorDireccion,
    ProveedorBanco,
    TipoPersonaEnum,
    CategoriaProveedorEnum,
    TerminoPagoEnum,
    MetodoPagoPreferidoEnum
)
from app.infrastructure.repositories.proveedor_repository_impl import ProveedorRepositoryImpl


async def seed_proveedores():
    """Seed 10 demo proveedores with related data"""
    async with AsyncSessionLocal() as session:
        proveedor_repository = ProveedorRepositoryImpl(session)

        # Demo proveedores data
        demo_proveedores = [
            {
                "codigo": "PROV-202409-0001",
                "nombre_legal": "Distribuidora Guatemala S.A.",
                "nombre_comercial": "DisGuate",
                "nit": "12345678-K",
                "tipo_persona": TipoPersonaEnum.JURIDICA,
                "email": "ventas@disguate.com",
                "telefono": "+50212345678",
                "website": "https://www.disguate.com",
                "categoria": CategoriaProveedorEnum.DISTRIBUIDOR,
                "pais": "Guatemala",
                "departamento": "Guatemala",
                "municipio": "Guatemala",
                "direccion": "6a Avenida 15-45 Zona 10, Ciudad de Guatemala",
                "observaciones": "Proveedor principal de productos de consumo masivo",
                "activo": True,
                "bloqueado": False,
                "credito_habilitado": True,
                "dias_credito": 30,
                "limite_credito": Decimal("50000.00"),
                "saldo_actual": Decimal("15000.00"),
                "termino_pago": TerminoPagoEnum.CREDITO,
                "metodo_pago_preferido": MetodoPagoPreferidoEnum.TRANSFERENCIA,
                "rating": 5,
                "on_time_pct": 95.5,
                "defect_rate_pct": 2.1,
                "contactos": [
                    {
                        "nombre": "María González",
                        "cargo": "Gerente de Ventas",
                        "email": "maria.gonzalez@disguate.com",
                        "telefono": "+50212345678",
                        "whatsapp": True,
                        "notas": "Contacto principal para pedidos",
                        "principal": True
                    },
                    {
                        "nombre": "Carlos Mendez",
                        "cargo": "Supervisor de Cuentas",
                        "email": "carlos.mendez@disguate.com",
                        "telefono": "+50212345679",
                        "whatsapp": False,
                        "notas": "Contacto para facturación",
                        "principal": False
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Oficina Principal",
                        "pais": "Guatemala",
                        "departamento": "Guatemala",
                        "municipio": "Guatemala",
                        "linea1": "6a Avenida 15-45",
                        "linea2": "Zona 10, Torre Empresarial",
                        "codigo_postal": "01010",
                        "es_facturacion": True,
                        "es_envio": False
                    },
                    {
                        "etiqueta": "Bodega Central",
                        "pais": "Guatemala",
                        "departamento": "Guatemala",
                        "municipio": "Villa Nueva",
                        "linea1": "Km 16.5 Carretera a Amatitlán",
                        "linea2": "Complejo Industrial Las Flores",
                        "codigo_postal": None,
                        "es_facturacion": False,
                        "es_envio": True
                    }
                ],
                "bancos": [
                    {
                        "banco": "Banco Industrial",
                        "tipo_cuenta": "Cuenta Monetaria",
                        "numero_cuenta": "012345678901",
                        "titular": "Distribuidora Guatemala S.A.",
                        "moneda": "GTQ",
                        "swift_aba": "BINDGTGC"
                    }
                ]
            },
            {
                "codigo": "PROV-202409-0002",
                "nombre_legal": "Productos del Campo Ltda.",
                "nombre_comercial": "AgriCampo",
                "nit": "87654321-5",
                "tipo_persona": TipoPersonaEnum.JURIDICA,
                "email": "contacto@agricampo.com",
                "telefono": "+50223456789",
                "website": "https://www.agricampo.com",
                "categoria": CategoriaProveedorEnum.FABRICANTE,
                "pais": "Guatemala",
                "departamento": "Escuintla",
                "municipio": "Escuintla",
                "direccion": "Km 65 Carretera CA-9 Sur",
                "observaciones": "Especialista en productos agrícolas frescos",
                "activo": True,
                "bloqueado": False,
                "credito_habilitado": False,
                "dias_credito": None,
                "limite_credito": None,
                "saldo_actual": Decimal("0.00"),
                "termino_pago": TerminoPagoEnum.CONTADO,
                "metodo_pago_preferido": MetodoPagoPreferidoEnum.EFECTIVO,
                "rating": 4,
                "on_time_pct": 88.2,
                "defect_rate_pct": 5.3,
                "contactos": [
                    {
                        "nombre": "Juan Pérez",
                        "cargo": "Propietario",
                        "email": "juan.perez@agricampo.com",
                        "telefono": "+50223456789",
                        "whatsapp": True,
                        "notas": "Disponible 24/7 para emergencias",
                        "principal": True
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Planta de Procesamiento",
                        "pais": "Guatemala",
                        "departamento": "Escuintla",
                        "municipio": "Escuintla",
                        "linea1": "Km 65 Carretera CA-9 Sur",
                        "linea2": "Finca La Esperanza",
                        "codigo_postal": None,
                        "es_facturacion": True,
                        "es_envio": True
                    }
                ],
                "bancos": [
                    {
                        "banco": "Banco G&T Continental",
                        "tipo_cuenta": "Cuenta de Ahorro",
                        "numero_cuenta": "567890123456",
                        "titular": "Juan Pérez Morales",
                        "moneda": "GTQ",
                        "swift_aba": None
                    }
                ]
            },
            {
                "codigo": "PROV-202409-0003",
                "nombre_legal": "Tecnología Avanzada S.A.",
                "nombre_comercial": "TecnoMax",
                "nit": "11223344-9",
                "tipo_persona": TipoPersonaEnum.JURIDICA,
                "email": "info@tecnomax.gt",
                "telefono": "+50234567890",
                "website": "https://www.tecnomax.gt",
                "categoria": CategoriaProveedorEnum.MAYORISTA,
                "pais": "Guatemala",
                "departamento": "Guatemala",
                "municipio": "Mixco",
                "direccion": "Plaza Comercial Los Próceres, Local 234",
                "observaciones": "Importador de tecnología y electrónicos",
                "activo": True,
                "bloqueado": False,
                "credito_habilitado": True,
                "dias_credito": 45,
                "limite_credito": Decimal("75000.00"),
                "saldo_actual": Decimal("22500.00"),
                "termino_pago": TerminoPagoEnum.CREDITO,
                "metodo_pago_preferido": MetodoPagoPreferidoEnum.TRANSFERENCIA,
                "rating": 5,
                "on_time_pct": 98.7,
                "defect_rate_pct": 1.2,
                "contactos": [
                    {
                        "nombre": "Ana Martínez",
                        "cargo": "Directora Comercial",
                        "email": "ana.martinez@tecnomax.gt",
                        "telefono": "+50234567890",
                        "whatsapp": True,
                        "notas": "Especialista en productos de alta tecnología",
                        "principal": True
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Showroom Principal",
                        "pais": "Guatemala",
                        "departamento": "Guatemala",
                        "municipio": "Mixco",
                        "linea1": "Plaza Comercial Los Próceres",
                        "linea2": "Local 234, Segundo Nivel",
                        "codigo_postal": "01057",
                        "es_facturacion": True,
                        "es_envio": False
                    }
                ],
                "bancos": [
                    {
                        "banco": "Banrural",
                        "tipo_cuenta": "Cuenta Monetaria",
                        "numero_cuenta": "987654321098",
                        "titular": "Tecnología Avanzada S.A.",
                        "moneda": "USD",
                        "swift_aba": "BARUGTGX"
                    }
                ]
            },
            {
                "codigo": "PROV-202409-0004",
                "nombre_legal": "Servicios Logísticos del Norte S.A.",
                "nombre_comercial": "LogiNorte",
                "nit": "55443322-1",
                "tipo_persona": TipoPersonaEnum.JURIDICA,
                "email": "operaciones@loginorte.com.gt",
                "telefono": "+50245678901",
                "website": None,
                "categoria": CategoriaProveedorEnum.LOGISTICA,
                "pais": "Guatemala",
                "departamento": "Petén",
                "municipio": "Flores",
                "direccion": "Barrio La Terminal, Calle Principal",
                "observaciones": "Transporte y logística especializada",
                "activo": True,
                "bloqueado": False,
                "credito_habilitado": True,
                "dias_credito": 15,
                "limite_credito": Decimal("25000.00"),
                "saldo_actual": Decimal("8500.00"),
                "termino_pago": TerminoPagoEnum.CREDITO,
                "metodo_pago_preferido": MetodoPagoPreferidoEnum.CHEQUE,
                "rating": 3,
                "on_time_pct": 75.4,
                "defect_rate_pct": 8.7,
                "contactos": [
                    {
                        "nombre": "Roberto Silva",
                        "cargo": "Gerente de Operaciones",
                        "email": "roberto.silva@loginorte.com.gt",
                        "telefono": "+50245678901",
                        "whatsapp": False,
                        "notas": "Coordina todas las rutas del norte",
                        "principal": True
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Terminal de Carga",
                        "pais": "Guatemala",
                        "departamento": "Petén",
                        "municipio": "Flores",
                        "linea1": "Barrio La Terminal",
                        "linea2": "Calle Principal, frente al mercado",
                        "codigo_postal": None,
                        "es_facturacion": True,
                        "es_envio": True
                    }
                ],
                "bancos": []
            },
            {
                "codigo": "PROV-202409-0005",
                "nombre_legal": "Constructora Maya S.A.",
                "nombre_comercial": "Maya Construcciones",
                "nit": "99887766-4",
                "tipo_persona": TipoPersonaEnum.JURIDICA,
                "email": "proyectos@mayaconstrucciones.com",
                "telefono": "+50256789012",
                "website": "https://www.mayaconstrucciones.com",
                "categoria": CategoriaProveedorEnum.SERVICIOS,
                "pais": "Guatemala",
                "departamento": "Quetzaltenango",
                "municipio": "Quetzaltenango",
                "direccion": "14 Avenida 3-47 Zona 1",
                "observaciones": "Servicios de construcción y obra civil",
                "activo": False,
                "bloqueado": True,
                "credito_habilitado": False,
                "dias_credito": None,
                "limite_credito": None,
                "saldo_actual": Decimal("5500.00"),
                "termino_pago": TerminoPagoEnum.CONTADO,
                "metodo_pago_preferido": None,
                "rating": 2,
                "on_time_pct": 45.8,
                "defect_rate_pct": 25.3,
                "contactos": [
                    {
                        "nombre": "Luis Morales",
                        "cargo": "Gerente General",
                        "email": "luis.morales@mayaconstrucciones.com",
                        "telefono": "+50256789012",
                        "whatsapp": False,
                        "notas": "Proveedor suspendido por incumplimientos",
                        "principal": True
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Oficinas Administrativas",
                        "pais": "Guatemala",
                        "departamento": "Quetzaltenango",
                        "municipio": "Quetzaltenango",
                        "linea1": "14 Avenida 3-47",
                        "linea2": "Zona 1, Segundo Piso",
                        "codigo_postal": None,
                        "es_facturacion": True,
                        "es_envio": False
                    }
                ],
                "bancos": [
                    {
                        "banco": "Banco de Occidente",
                        "tipo_cuenta": "Cuenta Monetaria",
                        "numero_cuenta": "123456789012",
                        "titular": "Constructora Maya S.A.",
                        "moneda": "GTQ",
                        "swift_aba": None
                    }
                ]
            },
            # Consumer final excepcional example
            {
                "codigo": "PROV-202409-0006",
                "nombre_legal": "Pedro Ramírez",
                "nombre_comercial": None,
                "nit": "CF",
                "tipo_persona": TipoPersonaEnum.CONSUMIDOR_FINAL_EXCEPCIONAL,
                "email": "pedro.ramirez@gmail.com",
                "telefono": "+50267890123",
                "website": None,
                "categoria": CategoriaProveedorEnum.OTRO,
                "pais": "Guatemala",
                "departamento": "Sacatepéquez",
                "municipio": "Antigua Guatemala",
                "direccion": "5a Calle Oriente 18",
                "observaciones": "Proveedor ocasional de artesanías",
                "activo": True,
                "bloqueado": False,
                "credito_habilitado": False,
                "dias_credito": None,
                "limite_credito": None,
                "saldo_actual": Decimal("0.00"),
                "termino_pago": TerminoPagoEnum.CONTADO,
                "metodo_pago_preferido": MetodoPagoPreferidoEnum.EFECTIVO,
                "rating": 4,
                "on_time_pct": 90.0,
                "defect_rate_pct": 3.0,
                "contactos": [
                    {
                        "nombre": "Pedro Ramírez",
                        "cargo": "Propietario",
                        "email": "pedro.ramirez@gmail.com",
                        "telefono": "+50267890123",
                        "whatsapp": True,
                        "notas": "Artesano especializado en textiles",
                        "principal": True
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Taller Artesanal",
                        "pais": "Guatemala",
                        "departamento": "Sacatepéquez",
                        "municipio": "Antigua Guatemala",
                        "linea1": "5a Calle Oriente 18",
                        "linea2": "Casa colonial",
                        "codigo_postal": None,
                        "es_facturacion": True,
                        "es_envio": True
                    }
                ],
                "bancos": []
            },
            # More demo providers...
            {
                "codigo": "PROV-202409-0007",
                "nombre_legal": "Importaciones del Pacífico S.A.",
                "nombre_comercial": "ImpaPac",
                "nit": "13579024-6",
                "tipo_persona": TipoPersonaEnum.JURIDICA,
                "email": "compras@impapac.com",
                "telefono": "+50278901234",
                "website": "https://www.impapac.com",
                "categoria": CategoriaProveedorEnum.MAYORISTA,
                "pais": "Guatemala",
                "departamento": "Escuintla",
                "municipio": "Puerto San José",
                "direccion": "Muelle 3, Puerto San José",
                "observaciones": "Importador marítimo especializado",
                "activo": True,
                "bloqueado": False,
                "credito_habilitado": True,
                "dias_credito": 60,
                "limite_credito": Decimal("100000.00"),
                "saldo_actual": Decimal("35000.00"),
                "termino_pago": TerminoPagoEnum.CREDITO,
                "metodo_pago_preferido": MetodoPagoPreferidoEnum.TRANSFERENCIA,
                "rating": 5,
                "on_time_pct": 97.3,
                "defect_rate_pct": 1.8,
                "contactos": [
                    {
                        "nombre": "Laura Vásquez",
                        "cargo": "Directora de Importaciones",
                        "email": "laura.vasquez@impapac.com",
                        "telefono": "+50278901234",
                        "whatsapp": True,
                        "notas": "Experta en logística internacional",
                        "principal": True
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Oficina Puerto",
                        "pais": "Guatemala",
                        "departamento": "Escuintla",
                        "municipio": "Puerto San José",
                        "linea1": "Muelle 3",
                        "linea2": "Edificio Aduanal, Oficina 205",
                        "codigo_postal": None,
                        "es_facturacion": True,
                        "es_envio": False
                    }
                ],
                "bancos": [
                    {
                        "banco": "Banco Industrial",
                        "tipo_cuenta": "Cuenta Monetaria USD",
                        "numero_cuenta": "098765432109",
                        "titular": "Importaciones del Pacífico S.A.",
                        "moneda": "USD",
                        "swift_aba": "BINDGTGC"
                    }
                ]
            },
            {
                "codigo": "PROV-202409-0008",
                "nombre_legal": "Textiles San Marcos S.A.",
                "nombre_comercial": "TexMar",
                "nit": "24681357-9",
                "tipo_persona": TipoPersonaEnum.JURIDICA,
                "email": "ventas@texmar.com.gt",
                "telefono": "+50289012345",
                "website": None,
                "categoria": CategoriaProveedorEnum.FABRICANTE,
                "pais": "Guatemala",
                "departamento": "San Marcos",
                "municipio": "San Marcos",
                "direccion": "Zona Industrial, Lote 15-A",
                "observaciones": "Maquiladora de textiles para exportación",
                "activo": True,
                "bloqueado": False,
                "credito_habilitado": True,
                "dias_credito": 30,
                "limite_credito": Decimal("40000.00"),
                "saldo_actual": Decimal("18000.00"),
                "termino_pago": TerminoPagoEnum.CREDITO,
                "metodo_pago_preferido": MetodoPagoPreferidoEnum.TRANSFERENCIA,
                "rating": 4,
                "on_time_pct": 86.5,
                "defect_rate_pct": 4.2,
                "contactos": [
                    {
                        "nombre": "Fernando López",
                        "cargo": "Gerente de Producción",
                        "email": "fernando.lopez@texmar.com.gt",
                        "telefono": "+50289012345",
                        "whatsapp": False,
                        "notas": "Supervisa calidad y entregas",
                        "principal": True
                    }
                ],
                "direcciones": [
                    {
                        "etiqueta": "Planta Industrial",
                        "pais": "Guatemala",
                        "departamento": "San Marcos",
                        "municipio": "San Marcos",
                        "linea1": "Zona Industrial",
                        "linea2": "Lote 15-A, Nave Industrial",
                        "codigo_postal": None,
                        "es_facturacion": True,
                        "es_envio": True
                    }
                ],
                "bancos": [
                    {
                        "banco": "Banrural",
                        "tipo_cuenta": "Cuenta de Ahorro",
                        "numero_cuenta": "456789012345",
                        "titular": "Textiles San Marcos S.A.",
                        "moneda": "GTQ",
                        "swift_aba": "BARUGTGX"
                    }
                ]
            }
        ]

        print("🌱 Seeding proveedores...")

        created_count = 0
        for proveedor_data in demo_proveedores:
            # Check if proveedor already exists
            existing_proveedor = await proveedor_repository.get_by_nit(proveedor_data["nit"])
            if existing_proveedor:
                print(f"   ⚠️  Proveedor {proveedor_data['nombre_legal']} (NIT: {proveedor_data['nit']}) already exists, skipping...")
                continue

            # Create contactos
            contactos = []
            for contacto_data in proveedor_data.get("contactos", []):
                contacto = ProveedorContacto(
                    id=None,
                    nombre=contacto_data["nombre"],
                    cargo=contacto_data.get("cargo"),
                    email=contacto_data.get("email"),
                    telefono=contacto_data.get("telefono"),
                    whatsapp=contacto_data.get("whatsapp", False),
                    notas=contacto_data.get("notas"),
                    principal=contacto_data.get("principal", False)
                )
                contactos.append(contacto)

            # Create direcciones
            direcciones = []
            for direccion_data in proveedor_data.get("direcciones", []):
                direccion = ProveedorDireccion(
                    id=None,
                    etiqueta=direccion_data["etiqueta"],
                    pais=direccion_data.get("pais", "Guatemala"),
                    departamento=direccion_data.get("departamento"),
                    municipio=direccion_data.get("municipio"),
                    linea1=direccion_data["linea1"],
                    linea2=direccion_data.get("linea2"),
                    codigo_postal=direccion_data.get("codigo_postal"),
                    es_facturacion=direccion_data.get("es_facturacion", False),
                    es_envio=direccion_data.get("es_envio", False)
                )
                direcciones.append(direccion)

            # Create bancos
            bancos = []
            for banco_data in proveedor_data.get("bancos", []):
                banco = ProveedorBanco(
                    id=None,
                    banco=banco_data["banco"],
                    tipo_cuenta=banco_data["tipo_cuenta"],
                    numero_cuenta=banco_data["numero_cuenta"],
                    titular=banco_data["titular"],
                    moneda=banco_data.get("moneda", "GTQ"),
                    swift_aba=banco_data.get("swift_aba")
                )
                bancos.append(banco)

            # Create proveedor entity
            proveedor = Proveedor(
                id=None,
                codigo=proveedor_data["codigo"],
                nombre_legal=proveedor_data["nombre_legal"],
                nombre_comercial=proveedor_data.get("nombre_comercial"),
                nit=proveedor_data["nit"],
                tipo_persona=proveedor_data["tipo_persona"],
                email=proveedor_data["email"],
                telefono=proveedor_data["telefono"],
                website=proveedor_data.get("website"),
                categoria=proveedor_data["categoria"],
                pais=proveedor_data.get("pais", "Guatemala"),
                departamento=proveedor_data.get("departamento"),
                municipio=proveedor_data.get("municipio"),
                direccion=proveedor_data.get("direccion"),
                observaciones=proveedor_data.get("observaciones"),
                activo=proveedor_data.get("activo", True),
                bloqueado=proveedor_data.get("bloqueado", False),
                credito_habilitado=proveedor_data.get("credito_habilitado", False),
                dias_credito=proveedor_data.get("dias_credito"),
                limite_credito=proveedor_data.get("limite_credito"),
                saldo_actual=proveedor_data.get("saldo_actual", Decimal("0.00")),
                termino_pago=proveedor_data.get("termino_pago", TerminoPagoEnum.CONTADO),
                metodo_pago_preferido=proveedor_data.get("metodo_pago_preferido"),
                rating=proveedor_data.get("rating", 5),
                on_time_pct=proveedor_data.get("on_time_pct", 100.0),
                defect_rate_pct=proveedor_data.get("defect_rate_pct", 0.0),
                created_at=datetime.utcnow(),
                updated_at=None,
                deleted_at=None,
                created_by=None,
                updated_by=None,
                deleted_by=None,
                contactos=contactos,
                direcciones=direcciones,
                bancos=bancos
            )

            try:
                # Save to database
                created_proveedor = await proveedor_repository.create(proveedor)
                print(f"   ✅ Created proveedor: {created_proveedor.nombre_legal} (ID: {created_proveedor.id})")
                created_count += 1
            except Exception as e:
                print(f"   ❌ Error creating proveedor {proveedor_data['nombre_legal']}: {e}")
                continue

        await session.commit()
        print(f"🎉 Proveedor seeding completed! Created {created_count} proveedores.")


async def main():
    """Main function to run seeders"""
    try:
        await seed_proveedores()
    except Exception as e:
        print(f"❌ Error al poblar proveedores: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())