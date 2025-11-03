# Configuración de MinIO (S3) para CompraFácil

Este proyecto utiliza MinIO como almacenamiento S3 para todas las imágenes (productos, logos, comprobantes, etc.).

## 🚀 Inicio Rápido

### 1. Levantar MinIO con Docker Compose

```bash
cd infra/
docker compose up -d minio
```

### 2. Inicializar el Bucket de Productos

```bash
cd ../backend/
python scripts/init_minio.py
```

### 3. Acceder a MinIO Console

- **URL**: http://localhost:9001
- **Usuario**: `admin`
- **Contraseña**: `admin123`

## 📦 Configuración

### Variables de Entorno (backend/.env)

```env
# MinIO / S3 Configuration
AWS_ACCESS_KEY_ID=admin
AWS_SECRET_ACCESS_KEY=admin123
AWS_REGION=us-east-1
AWS_S3_BUCKET=productos
AWS_ENDPOINT_URL=http://localhost:9000
FILES_BASE_URL=http://localhost:9000/productos
```

### Docker Compose (infra/docker-compose.yml)

```yaml
minio:
  image: minio/minio:latest
  container_name: ecommerce_minio
  environment:
    MINIO_ROOT_USER: admin
    MINIO_ROOT_PASSWORD: admin123
  ports:
    - "9000:9000"  # API
    - "9001:9001"  # Console
  volumes:
    - minio_data:/data
  command: server /data --console-address ":9001"
```

## 🔧 Uso en la Aplicación

### Subir Imágenes de Productos

```python
from app.infrastructure.s3_storage import get_s3_storage

s3_storage = get_s3_storage()

# Subir una imagen
url = await s3_storage.upload_file(
    file=upload_file,
    codigo_producto="PROD-001"
)

# Subir múltiples imágenes
urls = await s3_storage.upload_multiple_files(
    files=[file1, file2, file3],
    codigo_producto="PROD-001"
)
```

### Subir Logo de Configuración

```bash
# Endpoint: POST /configuraciones/upload-logo
curl -X POST "http://localhost:8000/configuraciones/upload-logo" \
  -F "logo=@/path/to/logo.png"
```

### Estructura de Archivos en MinIO

```
productos/
├── logos/
│   ├── 20250103120000-abc123.png
│   └── 20250103120100-def456.png
├── PROD-001/
│   ├── 20250103120200-ghi789.jpg
│   └── 20250103120300-jkl012.jpg
└── PROD-002/
    └── 20250103120400-mno345.jpg
```

## 🌐 URLs Públicas

Las imágenes subidas son accesibles públicamente:

```
http://localhost:9000/productos/logos/20250103120000-abc123.png
http://localhost:9000/productos/PROD-001/20250103120200-ghi789.jpg
```

## 🔒 Seguridad

### Desarrollo (actual)

- Bucket público con política de acceso de lectura
- Credenciales estáticas en variables de entorno

### Producción (recomendado)

1. **Cambiar credenciales**:
   ```env
   MINIO_ROOT_USER=admin_produccion
   MINIO_ROOT_PASSWORD=contraseña_segura_aqui
   ```

2. **Usar HTTPS** con certificado SSL

3. **Implementar autenticación** para endpoints de upload:
   ```python
   @router.post("/upload-logo", dependencies=[Depends(get_current_admin_user)])
   ```

4. **Configurar CORS** apropiadamente

5. **Limitar tamaños de archivo** (ya implementado: 5MB máx)

## 📝 Endpoints Disponibles

### Backend

- `POST /configuraciones/upload-logo` - Subir logo del sistema
- `POST /productos/{id}/upload-images` - Subir imágenes de producto
- `POST /pedidos/{id}/upload-comprobante` - Subir comprobante de pago

### MinIO API (directo)

- `http://localhost:9000` - API S3
- `http://localhost:9001` - Console Web

## 🐛 Troubleshooting

### El bucket no existe

```bash
python scripts/init_minio.py
```

### Error de conexión a MinIO

Verificar que el contenedor esté corriendo:

```bash
docker ps | grep minio
docker compose logs minio
```

### Imágenes no se cargan en el frontend

1. Verificar que `FILES_BASE_URL` apunte a MinIO:
   ```env
   FILES_BASE_URL=http://localhost:9000/productos
   ```

2. Verificar política de bucket (debe ser pública)

3. Verificar CORS en MinIO console

### Permisos negados

Verificar credenciales en `.env`:
```bash
AWS_ACCESS_KEY_ID=admin
AWS_SECRET_ACCESS_KEY=admin123
```

## 🔄 Migración de Imágenes Locales

Si tienes imágenes almacenadas localmente, usa este script:

```python
# scripts/migrate_to_minio.py
import asyncio
from pathlib import Path
from app.infrastructure.s3_storage import get_s3_storage

async def migrate_images():
    s3 = get_s3_storage()
    local_path = Path("uploads/")

    for image_path in local_path.rglob("*.jpg"):
        # Subir a MinIO
        # Implementar lógica de migración
        pass

asyncio.run(migrate_images())
```

## ✅ Verificación

1. **MinIO está corriendo**: http://localhost:9001
2. **Bucket existe**: Verificar en MinIO console
3. **Política pública**: Verificar acceso sin autenticación
4. **Upload funciona**: Probar endpoint `/configuraciones/upload-logo`
5. **URLs accesibles**: Abrir URL retornada en navegador

## 📚 Documentación

- [MinIO Documentation](https://min.io/docs/)
- [AWS S3 Python SDK (boto3)](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
- [aioboto3 (async boto3)](https://aioboto3.readthedocs.io/)
