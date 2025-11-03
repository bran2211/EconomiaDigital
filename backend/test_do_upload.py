
import asyncio
import os
from app.infrastructure.s3_storage import s3_storage
from app.core.config import settings

async def main():
    file_path = "test_upload.txt"
    bucket_name = settings.aws_s3_bucket
    object_name = f"test-upload/{os.path.basename(file_path)}"

    print(f"Intentando subir el archivo '{file_path}' al bucket '{bucket_name}'...")
    print(f"Endpoint: {settings.aws_endpoint_url}")
    print(f"Bucket de productos: {settings.aws_s3_bucket}")
    print(f"Bucket de comprobantes: {settings.aws_s3_comprobantes_bucket}")

    success = await s3_storage.upload_file(
        file_path=file_path,
        bucket_name=bucket_name,
        object_name=object_name,
    )

    if success:
        print("\n\033[92mÉxito: El archivo se ha subido correctamente.\033[0m")
        public_url = f"{settings.FILES_BASE_URL}/{object_name}"
        print(f"Puedes verificarlo en la siguiente URL (si el bucket es público): {public_url}")
    else:
        print("\n\033[91mFallo: No se pudo subir el archivo.\033[0m")
        print("Por favor, revisa las credenciales, la configuración del bucket y los logs del backend.")

if __name__ == "__main__":
    asyncio.run(main())
