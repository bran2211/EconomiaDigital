# ✅ Resumen: Configuración de MinIO S3 para CompraFácil

## 📋 Cambios Realizados

### 1. **Docker Compose** (`infra/docker-compose.yml`)
   - ✅ Agregado contenedor MinIO
   - ✅ Puertos configurados: 9000 (API) y 9001 (Console)
   - ✅ Credenciales: admin / admin123
   - ✅ Volumen persistente: `minio_data`

### 2. **Configuración Backend** (`backend/app/core/config.py`)
   - ✅ `files_base_url` actualizado a MinIO: `http://localhost:9000/productos`
   - ✅ Variables S3 configuradas para MinIO local

### 3. **Servicio S3** (`backend/app/infrastructure/s3_storage.py`)
   - ✅ Ya existía implementación completa
   - ✅ Soporte para MinIO mediante `endpoint_url`
   - ✅ Subida asíncrona de archivos
   - ✅ Validación de tamaño (5MB máx) y tipo MIME
   - ✅ Organización por carpetas (productos/{codigo}/)

### 4. **Endpoint de Upload** (`backend/app/presentation/api/configuraciones.py`)
   - ✅ Actualizado de mock a implementación real con MinIO
   - ✅ Upload de logos funcional
   - ✅ Retorna URL pública de MinIO

### 5. **Scripts de Inicialización**
   - ✅ `backend/scripts/init_minio.py` - Crea bucket y configura política pública
   - ✅ `quick_start_minio.sh` - Script bash de inicio rápido

### 6. **Documentación**
   - ✅ `MINIO_SETUP.md` - Guía completa de configuración
   - ✅ `RESUMEN_MINIO.md` - Este archivo de resumen

## 🚀 Cómo Iniciar MinIO

### Opción 1: Script Automático (Recomendado)
```bash
./quick_start_minio.sh
```

### Opción 2: Manual
```bash
# 1. Levantar MinIO
cd infra/
docker compose up -d minio

# 2. Inicializar bucket
cd ../backend/
python scripts/init_minio.py

# 3. Acceder a console
# http://localhost:9001 (admin/admin123)
```

## 📍 URLs Importantes

| Servicio | URL | Credenciales |
|----------|-----|--------------|
| MinIO Console | http://localhost:9001 | admin / admin123 |
| MinIO API | http://localhost:9000 | - |
| Backend API | http://localhost:8000 | - |
| Upload Logo | POST http://localhost:8000/configuraciones/upload-logo | - |

## 🔧 Uso en la Aplicación

### Frontend - Upload de Logo
```typescript
const formData = new FormData();
formData.append('logo', logoFile);

const response = await fetch('http://localhost:8000/configuraciones/upload-logo', {
  method: 'POST',
  body: formData
});

const { logo_url } = await response.json();
// logo_url = "http://localhost:9000/productos/logos/20250103120000-abc123.png"
```

### Backend - Upload de Imágenes de Producto
```python
from app.infrastructure.s3_storage import get_s3_storage

s3_storage = get_s3_storage()

# Una imagen
url = await s3_storage.upload_file(
    file=upload_file,
    codigo_producto="PROD-001"
)

# Múltiples imágenes
urls = await s3_storage.upload_multiple_files(
    files=[file1, file2, file3],
    codigo_producto="PROD-001"
)
```

## 📁 Estructura de Archivos en MinIO

```
productos/                              # Bucket
├── logos/                              # Logos del sistema
│   ├── 20250103120000-abc123.png
│   └── 20250103120100-def456.png
├── PROD-001/                           # Imágenes de producto
│   ├── 20250103120200-ghi789.jpg
│   └── 20250103120300-jkl012.jpg
├── PROD-002/
│   └── 20250103120400-mno345.jpg
└── comprobantes/                       # Comprobantes de pago (futuro)
    └── PEDIDO-001/
        └── 20250103120500-pqr678.jpg
```

## 🔄 Migración de Imágenes Existentes

Si tienes imágenes almacenadas localmente en `backend/uploads/`:

1. **Revisar imágenes locales**:
   ```bash
   ls -lah backend/uploads/
   ```

2. **Crear script de migración** (ejemplo):
   ```python
   # scripts/migrate_images_to_minio.py
   import asyncio
   from pathlib import Path
   from app.infrastructure.s3_storage import get_s3_storage

   async def migrate():
       s3 = get_s3_storage()
       uploads_dir = Path("uploads/")

       for img in uploads_dir.rglob("*.jpg"):
           # Subir a MinIO
           with open(img, 'rb') as f:
               # Implementar lógica según estructura
               pass
   ```

3. **Actualizar referencias en BD**:
   ```sql
   -- Actualizar URLs de logos en configuracion
   UPDATE configuracion
   SET logo_url = REPLACE(logo_url, '/uploads/', 'http://localhost:9000/productos/')
   WHERE logo_url LIKE '%/uploads/%';

   -- Actualizar URLs de imágenes de productos
   UPDATE producto_imagenes
   SET url = REPLACE(url, '/uploads/', 'http://localhost:9000/productos/')
   WHERE url LIKE '%/uploads/%';
   ```

## ✅ Verificación

### 1. MinIO está corriendo
```bash
docker ps | grep minio
# Debería mostrar: ecommerce_minio ... Up
```

### 2. Bucket existe y es público
```bash
python scripts/init_minio.py
# Debería mostrar: ✓ Bucket 'productos' ya existe
```

### 3. Upload funciona
```bash
curl -X POST "http://localhost:8000/configuraciones/upload-logo" \
  -F "logo=@/path/to/test-image.png"

# Respuesta esperada:
# {"logo_url":"http://localhost:9000/productos/logos/20250103120000-abc123.png"}
```

### 4. Imagen es accesible
```bash
# Abrir en navegador la URL retornada
# O usar curl:
curl -I "http://localhost:9000/productos/logos/20250103120000-abc123.png"
# Debería retornar HTTP 200
```

## 🐛 Problemas Comunes

### MinIO no inicia
```bash
docker compose logs minio
docker compose restart minio
```

### Bucket no existe
```bash
python scripts/init_minio.py
```

### Error 403 Forbidden al acceder a imagen
- Verificar política pública del bucket en MinIO console
- Re-ejecutar `init_minio.py` para aplicar política

### URLs no se resuelven
- Verificar `FILES_BASE_URL` en `backend/app/core/config.py`
- Debe ser: `http://localhost:9000/productos`

## 🔒 Seguridad (Producción)

Para producción, cambiar:

1. **Credenciales** en docker-compose.yml:
   ```yaml
   MINIO_ROOT_USER: admin_prod
   MINIO_ROOT_PASSWORD: contraseña_muy_segura
   ```

2. **HTTPS** para MinIO con certificado SSL

3. **Dominio público** para `FILES_BASE_URL`:
   ```env
   FILES_BASE_URL=https://cdn.comprafacil.com/productos
   ```

4. **Autenticación** en endpoints de upload

## 📚 Siguiente Pasos

1. ✅ MinIO configurado y funcionando
2. ✅ Upload de logos implementado
3. ⏳ **Pendiente**: Migrar imágenes de productos a MinIO
4. ⏳ **Pendiente**: Actualizar frontend para usar nuevas URLs
5. ⏳ **Pendiente**: Implementar upload de comprobantes de pago
6. ⏳ **Pendiente**: Configurar backup de bucket MinIO

## 📞 Soporte

- Documentación MinIO: https://min.io/docs/
- Documentación aioboto3: https://aioboto3.readthedocs.io/
- Problemas: Ver `MINIO_SETUP.md` sección Troubleshooting
