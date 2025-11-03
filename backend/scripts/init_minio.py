#!/usr/bin/env python3
"""
Script para inicializar MinIO con los buckets necesarios
Ejecutar después de levantar docker-compose
"""
import asyncio
import aioboto3
from botocore.exceptions import ClientError
import json

# Configuración de MinIO
MINIO_ENDPOINT = "http://localhost:9000"
MINIO_ACCESS_KEY = "admin"
MINIO_SECRET_KEY = "admin123"
MINIO_REGION = "us-east-1"
BUCKETS = ["productos", "comprobantes"]  # Buckets a crear

async def create_bucket(s3, bucket_name):
    """Crea un bucket con política de acceso público"""
    try:
        # Verificar si el bucket existe
        await s3.head_bucket(Bucket=bucket_name)
        print(f"✓ Bucket '{bucket_name}' ya existe")
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code')
        if error_code == '404':
            # Crear el bucket
            print(f"⚙️  Creando bucket '{bucket_name}'...")
            await s3.create_bucket(Bucket=bucket_name)

            # Configurar política de acceso público
            bucket_policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Sid": "PublicRead",
                        "Effect": "Allow",
                        "Principal": "*",
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{bucket_name}/*"]
                    }
                ]
            }

            await s3.put_bucket_policy(
                Bucket=bucket_name,
                Policy=json.dumps(bucket_policy)
            )

            print(f"✓ Bucket '{bucket_name}' creado exitosamente")
            print(f"✓ Política de acceso público configurada")
        else:
            print(f"✗ Error al verificar bucket {bucket_name}: {e}")
            raise


async def init_minio():
    """Inicializa MinIO creando todos los buckets necesarios"""
    session = aioboto3.Session(
        aws_access_key_id=MINIO_ACCESS_KEY,
        aws_secret_access_key=MINIO_SECRET_KEY,
        region_name=MINIO_REGION
    )

    async with session.client('s3', endpoint_url=MINIO_ENDPOINT) as s3:
        # Crear todos los buckets
        for bucket_name in BUCKETS:
            await create_bucket(s3, bucket_name)

        # Listar buckets para confirmar
        response = await s3.list_buckets()
        print(f"\n📦 Buckets disponibles en MinIO:")
        for bucket in response.get('Buckets', []):
            print(f"  - {bucket['Name']}")

        print(f"\n✅ MinIO inicializado correctamente")
        print(f"🌐 Console: http://localhost:9001")
        print(f"🔑 Usuario: {MINIO_ACCESS_KEY}")
        print(f"🔑 Contraseña: {MINIO_SECRET_KEY}")

if __name__ == "__main__":
    print("🚀 Inicializando MinIO...\n")
    asyncio.run(init_minio())
