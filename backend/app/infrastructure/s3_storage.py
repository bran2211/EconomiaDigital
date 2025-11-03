import asyncio
import uuid
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse
import mimetypes
import logging

import aioboto3
from botocore.exceptions import ClientError, NoCredentialsError
from fastapi import HTTPException, UploadFile

from app.core.config import settings

logger = logging.getLogger(__name__)


class S3StorageService:
    """
    Servicio para manejo de archivos en Amazon S3.
    
    Características:
    - Subida asíncrona de múltiples archivos
    - Validación de tipo MIME y tamaño
    - Generación de keys únicos con estructura organizada
    - Manejo de errores con reintentos
    - Eliminación de archivos por URL
    """
    
    # Tipos MIME permitidos para imágenes de productos
    ALLOWED_MIME_TYPES = {
        'image/jpeg': '.jpg',
        'image/jpg': '.jpg',
        'image/png': '.png',
        'image/webp': '.webp'
    }

    # Tipos MIME permitidos para comprobantes (incluye PDF)
    ALLOWED_COMPROBANTE_TYPES = {
        'image/jpeg': '.jpg',
        'image/jpg': '.jpg',
        'image/png': '.png',
        'image/webp': '.webp',
        'application/pdf': '.pdf'
    }
    
    # Tamaño máximo por archivo (5MB)
    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB en bytes
    
    def __init__(self):
        """Inicializa el servicio S3 con configuración del settings"""
        self.bucket_name = settings.aws_s3_bucket
        self.files_base_url = settings.files_base_url
        self.aws_access_key_id = settings.aws_access_key_id
        self.aws_secret_access_key = settings.aws_secret_access_key
        self.aws_region = settings.aws_region
        self.aws_endpoint_url = settings.aws_endpoint_url
        
        # Validar configuración requerida
        if not all([
            self.bucket_name,
            self.files_base_url, 
            self.aws_access_key_id,
            self.aws_secret_access_key,
            self.aws_region
        ]):
            raise ValueError(
                "Configuración S3 incompleta. Verificar variables: "
                "AWS_S3_BUCKET, FILES_BASE_URL, AWS_ACCESS_KEY_ID, "
                "AWS_SECRET_ACCESS_KEY, AWS_REGION"
            )

    def _get_s3_session(self):
        """Crea una sesión aioboto3 configurada"""
        return aioboto3.Session(
            aws_access_key_id=self.aws_access_key_id,
            aws_secret_access_key=self.aws_secret_access_key,
            region_name=self.aws_region
        )

    def _validate_file(self, file: UploadFile) -> None:
        """
        Valida que el archivo cumple con los requisitos.
        
        Args:
            file: Archivo a validar
            
        Raises:
            HTTPException: Si el archivo no es válido
        """
        # Validar tipo MIME
        if file.content_type not in self.ALLOWED_MIME_TYPES:
            allowed_types = ', '.join(self.ALLOWED_MIME_TYPES.keys())
            raise HTTPException(
                status_code=400,
                detail=f"Tipo de archivo no permitido. Tipos permitidos: {allowed_types}"
            )
        
        # Validar tamaño (si está disponible)
        if hasattr(file, 'size') and file.size:
            if file.size > self.MAX_FILE_SIZE:
                size_mb = self.MAX_FILE_SIZE / (1024 * 1024)
                raise HTTPException(
                    status_code=400,
                    detail=f"Archivo demasiado grande. Tamaño máximo: {size_mb}MB"
                )

    def _generate_file_key(self, codigo_producto: str, filename: str) -> str:
        """
        Genera una key única para el archivo en S3.
        
        Estructura: productos/{codigo}/{yyyyMMddHHmmss}-{uuid4}.{ext}
        
        Args:
            codigo_producto: Código del producto
            filename: Nombre original del archivo
            
        Returns:
            Key única para S3
        """
        # Obtener extensión del archivo
        extension = ''
        if '.' in filename:
            extension = filename.rsplit('.', 1)[1].lower()
        
        # Generar timestamp y UUID
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        unique_id = str(uuid.uuid4())[:8]  # Solo primeros 8 caracteres
        
        # Construir key
        filename_part = f"{timestamp}-{unique_id}"
        if extension:
            filename_part += f".{extension}"
            
        return f"productos/{codigo_producto}/{filename_part}"

    def _construct_public_url(self, key: str) -> str:
        """
        Construye la URL pública del archivo.
        
        Args:
            key: Key del archivo en S3
            
        Returns:
            URL pública completa
        """
        base_url = self.files_base_url.rstrip('/')
        return f"{base_url}/{key}"

    def _extract_key_from_url(self, url: str) -> Optional[str]:
        """
        Extrae la key de S3 desde una URL pública.
        
        Args:
            url: URL pública del archivo
            
        Returns:
            Key del archivo o None si no se puede extraer
        """
        try:
            parsed = urlparse(url)
            # Quitar el primer '/' del path
            key = parsed.path.lstrip('/')
            return key if key else None
        except Exception as e:
            logger.error(f"Error al extraer key de URL {url}: {e}")
            return None

    async def upload_file(
        self,
        file: UploadFile,
        codigo_producto: str,
        max_retries: int = 3
    ) -> str:
        """
        Sube un archivo a S3 con reintentos.
        
        Args:
            file: Archivo a subir
            codigo_producto: Código del producto (para organizar en carpetas)
            max_retries: Número máximo de reintentos
            
        Returns:
            URL pública del archivo subido
            
        Raises:
            HTTPException: En caso de error en la subida
        """
        # Validar archivo
        self._validate_file(file)
        
        # Generar key única
        key = self._generate_file_key(codigo_producto, file.filename or 'image')
        
        # Reintentos con backoff exponencial
        for attempt in range(max_retries + 1):
            try:
                session = self._get_s3_session()
                async with session.client('s3', endpoint_url=self.aws_endpoint_url) as s3:
                    # Leer contenido del archivo
                    await file.seek(0)  # Asegurar que estamos al inicio
                    file_content = await file.read()
                    
                    # Validar tamaño real del contenido
                    if len(file_content) > self.MAX_FILE_SIZE:
                        size_mb = self.MAX_FILE_SIZE / (1024 * 1024)
                        raise HTTPException(
                            status_code=400,
                            detail=f"Archivo demasiado grande. Tamaño máximo: {size_mb}MB"
                        )
                    
                    # Subir a S3
                    await s3.put_object(
                        Bucket=self.bucket_name,
                        Key=key,
                        Body=file_content,
                        ContentType=file.content_type,
                        ACL='public-read'  # Hacer público para acceso directo
                    )
                    
                    url = self._construct_public_url(key)
                    logger.info(f"Archivo subido exitosamente: {url}")
                    return url
                    
            except NoCredentialsError:
                raise HTTPException(
                    status_code=500,
                    detail="Credenciales AWS no configuradas correctamente"
                )
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', 'Unknown')
                if attempt == max_retries:
                    logger.error(f"Error S3 después de {max_retries + 1} intentos: {e}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Error al subir archivo a S3: {error_code}"
                    )
                else:
                    # Backoff exponencial: 1s, 2s, 4s...
                    wait_time = 2 ** attempt
                    logger.warning(f"Intento {attempt + 1} falló, reintentando en {wait_time}s: {e}")
                    await asyncio.sleep(wait_time)
            except Exception as e:
                if attempt == max_retries:
                    logger.error(f"Error inesperado en subida S3: {e}")
                    raise HTTPException(
                        status_code=500,
                        detail="Error inesperado al subir archivo"
                    )
                else:
                    wait_time = 2 ** attempt
                    logger.warning(f"Error inesperado, reintentando en {wait_time}s: {e}")
                    await asyncio.sleep(wait_time)

    async def upload_multiple_files(
        self,
        files: List[UploadFile],
        codigo_producto: str
    ) -> List[str]:
        """
        Sube múltiples archivos de forma concurrente.
        
        Args:
            files: Lista de archivos a subir
            codigo_producto: Código del producto
            
        Returns:
            Lista de URLs de archivos subidos exitosamente
            
        Raises:
            HTTPException: Si ningún archivo se pudo subir
        """
        if not files:
            return []
        
        # Subir archivos concurrentemente
        upload_tasks = [
            self.upload_file(file, codigo_producto)
            for file in files
        ]
        
        # Esperar a que todas las subidas terminen
        results = await asyncio.gather(*upload_tasks, return_exceptions=True)
        
        # Separar URLs exitosas de errores
        urls_exitosas = []
        errores = []
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                filename = files[i].filename or f"archivo_{i}"
                errores.append(f"{filename}: {str(result)}")
                logger.error(f"Error subiendo {filename}: {result}")
            else:
                urls_exitosas.append(result)
        
        # Si todas fallaron, lanzar excepción
        if not urls_exitosas and errores:
            raise HTTPException(
                status_code=500,
                detail=f"Error al subir archivos: {'; '.join(errores)}"
            )
        
        # Log de errores parciales
        if errores:
            logger.warning(f"Algunas subidas fallaron: {errores}")
        
        return urls_exitosas

    async def delete_file_by_url(self, url: str) -> bool:
        """
        Elimina un archivo de S3 usando su URL pública.
        
        Args:
            url: URL pública del archivo
            
        Returns:
            True si se eliminó exitosamente, False en caso contrario
        """
        key = self._extract_key_from_url(url)
        if not key:
            logger.error(f"No se pudo extraer key de la URL: {url}")
            return False
        
        try:
            session = self._get_s3_session()
            async with session.client('s3', endpoint_url=self.aws_endpoint_url) as s3:
                await s3.delete_object(
                    Bucket=self.bucket_name,
                    Key=key
                )
                logger.info(f"Archivo eliminado de S3: {key}")
                return True
                
        except ClientError as e:
            logger.error(f"Error al eliminar archivo de S3 {key}: {e}")
            return False
        except Exception as e:
            logger.error(f"Error inesperado al eliminar archivo {key}: {e}")
            return False

    async def file_exists(self, url: str) -> bool:
        """
        Verifica si un archivo existe en S3.

        Args:
            url: URL pública del archivo

        Returns:
            True si existe, False en caso contrario
        """
        key = self._extract_key_from_url(url)
        if not key:
            return False

        try:
            session = self._get_s3_session()
            async with session.client('s3', endpoint_url=self.aws_endpoint_url) as s3:
                await s3.head_object(
                    Bucket=self.bucket_name,
                    Key=key
                )
                return True

        except ClientError as e:
            if e.response.get('Error', {}).get('Code') == '404':
                return False
            logger.error(f"Error verificando existencia de archivo {key}: {e}")
            return False
        except Exception as e:
            logger.error(f"Error inesperado verificando archivo {key}: {e}")
            return False

    async def upload_comprobante(
        self,
        file: UploadFile,
        pedido_id: int,
        max_retries: int = 3
    ) -> str:
        """
        Sube un comprobante de pago a S3 (MinIO).

        Args:
            file: Archivo del comprobante a subir
            pedido_id: ID del pedido asociado
            max_retries: Número máximo de reintentos

        Returns:
            URL pública del comprobante subido

        Raises:
            HTTPException: En caso de error en la subida
        """
        # Validar tipo de archivo
        if file.content_type not in self.ALLOWED_COMPROBANTE_TYPES:
            allowed_types = ', '.join(self.ALLOWED_COMPROBANTE_TYPES.keys())
            raise HTTPException(
                status_code=400,
                detail=f"Tipo de archivo no permitido. Tipos permitidos: {allowed_types}"
            )

        # Validar tamaño del archivo
        if hasattr(file, 'size') and file.size and file.size > self.MAX_FILE_SIZE:
            size_mb = self.MAX_FILE_SIZE / (1024 * 1024)
            raise HTTPException(
                status_code=400,
                detail=f"Archivo demasiado grande. Tamaño máximo: {size_mb}MB"
            )

        # Generar key única para el comprobante
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        unique_id = str(uuid.uuid4())[:8]
        extension = self.ALLOWED_COMPROBANTE_TYPES.get(file.content_type, '.jpg')
        key = f"comprobantes/pedido_{pedido_id}/{timestamp}-{unique_id}{extension}"

        # Reintentos con backoff exponencial
        for attempt in range(max_retries + 1):
            try:
                session = self._get_s3_session()
                async with session.client('s3', endpoint_url=self.aws_endpoint_url) as s3:
                    # Leer contenido del archivo
                    await file.seek(0)
                    file_content = await file.read()

                    # Validar tamaño real del contenido
                    if len(file_content) > self.MAX_FILE_SIZE:
                        size_mb = self.MAX_FILE_SIZE / (1024 * 1024)
                        raise HTTPException(
                            status_code=400,
                            detail=f"Archivo demasiado grande. Tamaño máximo: {size_mb}MB"
                        )

                    # Subir a S3/MinIO en bucket de comprobantes
                    bucket_name = settings.aws_s3_comprobantes_bucket
                    await s3.put_object(
                        Bucket=bucket_name,
                        Key=key,
                        Body=file_content,
                        ContentType=file.content_type,
                        ACL='public-read'
                    )

                    # Construir URL pública
                    base_url = settings.comprobantes_base_url.rstrip('/')
                    url = f"{base_url}/{key}"
                    logger.info(f"Comprobante subido exitosamente: {url}")
                    return url

            except NoCredentialsError:
                raise HTTPException(
                    status_code=500,
                    detail="Credenciales AWS no configuradas correctamente"
                )
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', 'Unknown')
                if attempt == max_retries:
                    logger.error(f"Error S3 después de {max_retries + 1} intentos: {e}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Error al subir comprobante a S3: {error_code}"
                    )
                else:
                    wait_time = 2 ** attempt
                    logger.warning(f"Intento {attempt + 1} falló, reintentando en {wait_time}s: {e}")
                    await asyncio.sleep(wait_time)
            except Exception as e:
                if attempt == max_retries:
                    logger.error(f"Error inesperado en subida de comprobante: {e}")
                    raise HTTPException(
                        status_code=500,
                        detail="Error inesperado al subir comprobante"
                    )
                else:
                    wait_time = 2 ** attempt
                    logger.warning(f"Error inesperado, reintentando en {wait_time}s: {e}")
                    await asyncio.sleep(wait_time)


# Instancia global del servicio (lazy initialization)
_s3_storage_instance = None

def get_s3_storage() -> S3StorageService:
    """
    Obtiene la instancia singleton del servicio S3.
    Inicialización lazy para evitar errores al importar el módulo.
    """
    global _s3_storage_instance
    if _s3_storage_instance is None:
        _s3_storage_instance = S3StorageService()
    return _s3_storage_instance

# Crear una clase proxy que se inicializa solo cuando se usa
class S3StorageProxy:
    def __getattr__(self, name):
        return getattr(get_s3_storage(), name)
    
    def __call__(self, *args, **kwargs):
        return get_s3_storage()(*args, **kwargs)

# Instancia proxy que no falla al importar
s3_storage = S3StorageProxy()