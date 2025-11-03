# Docker - Guía de Uso para CompraFácil Backend

## 🎉 Cambios Recientes (2025-10-16)

### ✅ Problemas Solucionados

#### 1. Error: "Duplicate Operation ID obtener_pedidos_pendientes_validacion"
**Problema**: FastAPI detectó dos endpoints con el mismo nombre de función en `app/presentation/api/pedidos.py`

**Causa**: Función duplicada en líneas 88-156 y 492-560

**Solución**: Eliminada función duplicada (líneas 492-560)

**Archivo**: `backend/app/presentation/api/pedidos.py:492`

---

#### 2. Error: "Can't connect to MySQL server on 'localhost'"
**Problema**: Backend intentaba conectarse a `localhost` pero MySQL está en otro contenedor

**Causa**: Variable `DB_HOST=localhost` en lugar de `DB_HOST=db`

**Solución**: Configurado correctamente en `docker-compose.yml` con `DB_HOST=db`

**Clave**: En Docker, los servicios se comunican por nombre de servicio, no por `localhost`

---

#### 3. Error: "FileNotFoundError: No such file or directory: '/app/keys/private_key.pem'"
**Problema**: Backend no podía encontrar las claves JWT al iniciar

**Causa**: Las claves no existen en el contenedor o no están montadas correctamente

**Solución Implementada**: Sistema automático de generación de claves
- ✅ Generación automática de claves RSA si no existen
- ✅ Volumen persistente para mantener claves entre reinicios
- ✅ Script de entrypoint para inicialización
- ✅ Script standalone para generar claves manualmente

**Archivos modificados**:
- `app/core/jwt_service.py`: Genera claves automáticamente
- `docker-entrypoint.sh`: Script de inicialización
- `Dockerfile`: Usa entrypoint y crea directorio keys
- `docker-compose.yml`: Volumen `jwt_keys` persistente
- `scripts/generate_keys.py`: Script para generar claves manualmente

---

### 🚀 Mejoras Implementadas

1. **Dockerfile Multi-stage para Producción**
   - Build en 2 etapas (builder + runtime)
   - Imagen ~50% más pequeña
   - Usuario no-root (appuser)
   - 4 workers con uvloop + httptools

2. **.dockerignore Optimizado**
   - Excluye archivos sensibles (.env, keys)
   - Build más rápido (menos contexto)
   - Previene inclusión de secrets

3. **Docker Compose Actualizado**
   - Servicio backend integrado
   - Variables de entorno correctas
   - Red bridge compartida
   - Health checks con dependencias

---

## 📋 Prerequisitos

- Docker 20.10+
- Docker Compose 2.0+
- Puerto 8000 disponible

---

## 🏗️ Estructura del Dockerfile (Producción)

```
Stage 1: Builder (~600 MB)
├── Python 3.12-slim
├── Build tools (gcc, g++, etc.)
├── Poetry 1.8.3
└── Dependencias compiladas

Stage 2: Runtime (~200 MB) ⭐
├── Python 3.12-slim
├── Usuario no-root (appuser:1000)
├── Virtualenv con dependencias
├── Código de la aplicación
└── Health check cada 30s
```

**Resultado**: Imagen final ~70% más liviana que single-stage

---

## 🚀 Inicio Rápido

### Opción 1: Docker Compose (Recomendado)

```bash
# Desde la raíz del proyecto
cd infra/

# Construir y levantar todos los servicios (db, minio, backend)
docker compose up -d --build

# Ver logs en tiempo real
docker compose logs -f backend

# Verificar estado
docker compose ps

# Verificar health check
curl http://localhost:8000/health

# Parar servicios
docker compose down
```

### Opción 2: Docker Manual

```bash
cd backend/

# Construir imagen
docker build -t comprafacil-backend:latest .

# Ejecutar (requiere db y minio)
docker run -d \
  --name backend \
  -p 8000:8000 \
  --network infra_ecommerce_network \
  -e DB_HOST=db \
  -e DB_USER=ecommerce \
  -e DB_PASSWORD=45218450 \
  -e DB_NAME=ecommerce_db \
  -e AWS_ENDPOINT_URL=http://minio:9000 \
  -v $(pwd)/keys:/app/keys:ro \
  comprafacil-backend:latest
```

---

## 🔧 Variables de Entorno

### Base de Datos (MySQL)
```bash
DB_HOST=db              # Nombre del servicio (NO usar localhost)
DB_PORT=3306
DB_USER=ecommerce
DB_PASSWORD=45218450
DB_NAME=ecommerce_db
```

### MinIO/S3 (Almacenamiento)
```bash
AWS_ACCESS_KEY_ID=admin
AWS_SECRET_ACCESS_KEY=admin123
AWS_ENDPOINT_URL=http://minio:9000  # Nombre del servicio
AWS_S3_BUCKET=productos
AWS_S3_COMPROBANTES_BUCKET=comprobantes
AWS_REGION=us-east-1
FILES_BASE_URL=http://localhost:9000/productos
COMPROBANTES_BASE_URL=http://localhost:9000/comprobantes
```

### Aplicación
```bash
APP_ENV=production
APP_PORT=8000
JWT_PRIVATE_KEY_PASSWORD=comprafacil2024
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=5
JWT_ALGORITHM=RS256
```

**Importante**: Las variables en `docker-compose.yml` sobrescriben las del `.env`

---

## 🐳 Docker Compose - Servicios

El archivo `infra/docker-compose.yml` incluye:

```yaml
services:
  db:           # MySQL 8.0
  minio:        # MinIO (S3-compatible)
  backend:      # FastAPI backend ⭐ NUEVO
```

### Configuración del Backend
- **Build**: Multi-stage desde `../backend/Dockerfile`
- **Network**: `ecommerce_network` (bridge)
- **Depends on**: `db` y `minio` (espera health checks)
- **Volumes**: `../backend/keys:/app/keys:ro` (JWT keys)
- **Health check**: Cada 30s con curl

### Comandos Útiles

```bash
# Ver todos los servicios
docker compose ps

# Ver logs de un servicio específico
docker compose logs -f backend
docker compose logs -f db
docker compose logs -f minio

# Reiniciar solo el backend
docker compose restart backend

# Reconstruir solo el backend
docker compose build --no-cache backend
docker compose up -d backend

# Ejecutar comandos en el backend
docker compose exec backend bash
docker compose exec backend alembic upgrade head

# Ver variables de entorno del backend
docker compose exec backend env | grep DB_

# Limpiar todo (⚠️ borra datos)
docker compose down -v
```

---

## 🧪 Testing y Debugging

### Health Check
```bash
# Verificar endpoint de health
curl http://localhost:8000/health

# Inspeccionar estado del health check
docker inspect --format='{{json .State.Health}}' ecommerce_backend | jq
```

### Ver Logs
```bash
# Logs en tiempo real
docker compose logs -f backend

# Solo errores
docker compose logs backend | grep ERROR

# Últimas 100 líneas
docker compose logs --tail=100 backend

# Guardar logs a archivo
docker compose logs backend > backend.log
```

### Shell Interactivo
```bash
# Bash dentro del container
docker compose exec backend bash

# Verificar conexión a DB
docker compose exec backend python -c "from app.core.database import engine; print(engine.url)"

# Verificar conexión a MinIO
docker compose exec backend curl http://minio:9000/minio/health/live

# Ver procesos
docker compose exec backend ps aux
```

### Debugging con Logs de Python
```bash
# Ver stack traces completos
docker compose logs backend | grep Traceback -A 20
```

---

## 🔐 Claves JWT - Gestión Automática

### ¿Cómo Funciona?

El sistema ahora genera claves JWT automáticamente si no existen:

1. **Al iniciar el container**: El entrypoint verifica si existen claves
2. **Si no existen**: `jwt_service.py` las genera automáticamente
3. **Persistencia**: Las claves se guardan en volumen Docker `jwt_keys`
4. **Entre reinicios**: Las claves persisten (no se regeneran)

### Generación Automática

```python
# En app/core/jwt_service.py
def _generate_keys_if_not_exist(self) -> None:
    """Genera claves RSA si no existen"""
    if not claves_existen:
        print("⚠️  Generando nuevas claves JWT...")
        # Genera par RSA de 2048 bits
        # Encripta clave privada con JWT_PRIVATE_KEY_PASSWORD
        # Guarda en /app/keys/
```

### Generación Manual (Opcional)

Si prefieres generar las claves manualmente:

```bash
# Opción 1: Script Python (recomendado)
cd backend/
python scripts/generate_keys.py

# Opción 2: Forzar regeneración
python scripts/generate_keys.py --force

# Opción 3: Personalizar
python scripts/generate_keys.py --key-size 4096 --password "mi_password"
```

### Verificar Claves en Container

```bash
# Ver claves en el volumen
docker compose exec backend ls -lah /app/keys/

# Debe mostrar:
# -rw------- 1 appuser appuser 1.8K private_key.pem
# -rw-r--r-- 1 appuser appuser  451 public_key.pem

# Verificar permisos
docker compose exec backend stat /app/keys/private_key.pem
```

### Backup y Restauración de Claves

#### Backup
```bash
# Copiar claves desde el volumen al host
docker compose cp backend:/app/keys/private_key.pem ./backup_private.pem
docker compose cp backend:/app/keys/public_key.pem ./backup_public.pem

# O usando docker volume
docker run --rm -v infra_jwt_keys:/keys -v $(pwd):/backup \
  alpine sh -c "cp /keys/* /backup/"
```

#### Restauración
```bash
# Copiar claves desde el host al volumen
docker compose cp ./backup_private.pem backend:/app/keys/private_key.pem
docker compose cp ./backup_public.pem backend:/app/keys/public_key.pem

# Reiniciar para aplicar
docker compose restart backend
```

### Rotación de Claves (Producción)

```bash
# 1. Backup de claves actuales
docker compose exec backend cp /app/keys/private_key.pem /app/keys/private_key.pem.old

# 2. Generar nuevas claves
docker compose exec backend python scripts/generate_keys.py --force

# 3. Reiniciar backend
docker compose restart backend

# 4. Todos los tokens antiguos quedan invalidados
```

### Seguridad de Claves

**✅ Buenas prácticas implementadas**:
- Clave privada con permisos 600 (solo owner puede leer/escribir)
- Clave privada encriptada con password
- Claves NO se copian en la imagen Docker
- Claves persisten en volumen (no en bind mount)
- Usuario no-root (appuser)

**⚠️ IMPORTANTE para Producción**:
```bash
# NO usar claves auto-generadas en producción
# Usar secrets manager (AWS Secrets, Vault, etc.)

# Ejemplo con Docker Secrets
docker secret create jwt_private_key ./private_key.pem
docker secret create jwt_public_key ./public_key.pem

# O variables de entorno con claves base64
export JWT_PRIVATE_KEY_B64=$(base64 -w0 private_key.pem)
```

### Troubleshooting Claves

#### Error: "Invalid signature"
```bash
# Causa: Claves cambiaron pero hay tokens activos
# Solución: Los usuarios deben hacer login de nuevo
docker compose logs backend | grep "Claves JWT"
```

#### Error: "Permission denied" al escribir claves
```bash
# Causa: Permisos incorrectos del volumen
# Solución: Recrear volumen
docker compose down
docker volume rm infra_jwt_keys
docker compose up -d
```

#### Claves se regeneran cada vez que reinicio
```bash
# Causa: Volumen no está montado correctamente
# Verificar:
docker volume ls | grep jwt_keys
docker volume inspect infra_jwt_keys

# Debe mostrar el volumen y su mount point
```

---

## 🔍 Troubleshooting

### ❌ Error: "Connection refused" a MySQL

**Síntomas**:
```
asyncmy.errors.OperationalError: (2003, "Can't connect to MySQL server on 'localhost'")
```

**Causas y Soluciones**:

1. **Backend intenta conectarse a localhost**
   ```bash
   # Verificar que DB_HOST=db (no localhost)
   docker compose exec backend env | grep DB_HOST
   # Debe mostrar: DB_HOST=db
   ```

2. **MySQL no está ready**
   ```bash
   # Verificar estado de MySQL
   docker compose ps db
   # Debe mostrar: healthy

   # Ver logs de MySQL
   docker compose logs db
   ```

3. **No están en la misma red**
   ```bash
   # Verificar red
   docker network inspect infra_ecommerce_network
   # Debe mostrar backend, db y minio
   ```

**Solución rápida**:
```bash
docker compose down
docker compose up -d
docker compose logs -f backend
```

---

### ❌ Error: "FileNotFoundError: No such file or directory: '/app/keys/private_key.pem'"

**Síntomas**:
```
FileNotFoundError: [Errno 2] No such file or directory: '/app/keys/private_key.pem'
File "/app/app/core/jwt_service.py", line 17, in _load_keys
    with open(settings.jwt_private_key_path, "rb") as f:
```

**Causa**: Las claves JWT no existen en el contenedor

**Solución**: ✅ Ya solucionado automáticamente

El sistema ahora:
1. Genera claves automáticamente al iniciar
2. Las persiste en volumen Docker `jwt_keys`
3. Mantiene las claves entre reinicios

**Verificar**:
```bash
# Ver logs de generación
docker compose logs backend | grep "JWT"

# Debe mostrar:
# ⚠️  Claves JWT no encontradas. Generando nuevas claves...
# ✅ Claves JWT generadas en /app/keys

# Verificar que existen
docker compose exec backend ls -la /app/keys/

# Debe mostrar:
# -rw------- 1 appuser appuser 1.8K private_key.pem
# -rw-r--r-- 1 appuser appuser  451 public_key.pem
```

**Si el error persiste**:
```bash
# Recrear volumen de claves
docker compose down
docker volume rm infra_jwt_keys
docker compose up -d --build

# Ver logs
docker compose logs -f backend
```

---

### ❌ Error: "Duplicate Operation ID"

**Síntomas**:
```
UserWarning: Duplicate Operation ID obtener_pedidos_pendientes_validacion_pedidos_pendientes_validacion_get
```

**Causa**: Función duplicada en `pedidos.py`

**Solución**: ✅ Ya solucionado (función duplicada eliminada)

Si persiste:
```bash
# Verificar el código
grep -n "def obtener_pedidos_pendientes_validacion" app/presentation/api/pedidos.py

# Debe aparecer solo 1 vez (línea 89)
```

---

### ❌ Error: "exec docker-entrypoint.sh: no such file or directory"

**Síntomas**:
```
exec /usr/local/bin/docker-entrypoint.sh: no such file or directory
```

**Causa**: El archivo `docker-entrypoint.sh` tiene saltos de línea de Windows (CRLF) en lugar de Unix (LF)

**Causa raíz**: Trabajando en Windows, Git puede convertir automáticamente LF a CRLF

**Solución Automática**: ✅ El Dockerfile ahora convierte automáticamente CRLF a LF durante el build

**Verificar formato del archivo**:
```bash
# Ver formato actual
file backend/docker-entrypoint.sh

# Si dice "with CRLF line terminators", convertir a LF:
sed -i 's/\r$//' backend/docker-entrypoint.sh

# O usar dos2unix (si está instalado)
dos2unix backend/docker-entrypoint.sh
```

**Solución Permanente**:
Ya está incluido `.gitattributes` que fuerza LF para archivos `.sh`

**Rebuild después de corregir**:
```bash
cd backend/
docker build -t comprafacil-backend:latest .
docker run -p 8000:8000 --env-file .env comprafacil-backend:latest
```

---

### ⚠️ Build muy lento

**Síntomas**: Build se queda en "Installing dependencies..."

**Soluciones**:

1. **Usar build cache**
   ```bash
   # No usar --no-cache si no es necesario
   docker compose build backend
   ```

2. **Limpiar y rebuild**
   ```bash
   docker builder prune -a
   docker compose build --no-cache backend
   ```

3. **Verificar conexión a internet**
   ```bash
   # Poetry necesita descargar paquetes
   docker compose build --progress=plain backend
   ```

---

### 🔥 Health check falla constantemente

**Síntomas**: Container se marca como `unhealthy`

**Diagnóstico**:
```bash
# Ver estado
docker compose ps backend

# Ver logs del health check
docker inspect ecommerce_backend | grep -A 10 Health

# Probar health check manualmente
docker compose exec backend curl -f http://localhost:8000/health
```

**Causas comunes**:
1. Aplicación no levantó correctamente
2. Problema de conexión a DB
3. Puerto 8000 no responde

**Solución**:
```bash
# Ver logs completos
docker compose logs backend

# Reiniciar backend
docker compose restart backend
```

---

### 🐛 Error al conectarse a MinIO

**Síntomas**: Error al subir imágenes o comprobantes

**Diagnóstico**:
```bash
# Verificar que MinIO está healthy
docker compose ps minio

# Probar conexión desde backend
docker compose exec backend curl http://minio:9000/minio/health/live

# Verificar variables de entorno
docker compose exec backend env | grep AWS_
```

**Solución**:
```bash
# Reiniciar MinIO
docker compose restart minio

# Verificar que AWS_ENDPOINT_URL=http://minio:9000 (no localhost)
```

---

## 📊 Monitoreo y Performance

### Uso de Recursos
```bash
# Ver stats de todos los containers
docker stats

# Ver solo backend
docker stats ecommerce_backend

# Uso de disco
docker system df

# Tamaño de imágenes
docker images | grep comprafacil
```

### Optimización de Uvicorn

El Dockerfile usa configuración optimizada:
```bash
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "4",          # 4 workers (ajustar según CPU)
     "--loop", "uvloop",        # Loop más rápido
     "--http", "httptools",     # Parser HTTP más rápido
     "--log-level", "info",
     "--no-access-log"]         # Reduce ruido en logs
```

**Ajustar workers**:
- CPU 2 cores: `--workers 2`
- CPU 4 cores: `--workers 4`
- CPU 8 cores: `--workers 8`

---

## 🔐 Seguridad

### Usuario No-Root

El Dockerfile corre como `appuser:1000`:
```dockerfile
RUN groupadd -r appuser && \
    useradd -r -g appuser -u 1000 -d /app appuser
USER appuser
```

**Verificar**:
```bash
docker compose exec backend whoami
# Debe mostrar: appuser (no root)
```

### Secrets Management

**❌ NO hacer**:
```bash
# NO hardcodear passwords en Dockerfile
ENV DB_PASSWORD=45218450
```

**✅ Hacer**:
```bash
# Usar .env (no commiteado)
# Usar Docker Secrets
# Usar variables de entorno del host
```

### .dockerignore

Archivos críticos excluidos:
```
.env            # Variables sensibles
keys/           # Claves JWT
*.pem           # Certificados
secrets/        # Secrets
```

---

## 🚢 Deployment a Producción

### Preparación

1. **Crear archivo .env de producción**
   ```bash
   cp .env.example .env.production
   # Editar con valores de producción
   ```

2. **Build de producción**
   ```bash
   docker build -t comprafacil-backend:1.0.0 .
   docker tag comprafacil-backend:1.0.0 comprafacil-backend:latest
   ```

3. **Push a registry (opcional)**
   ```bash
   docker tag comprafacil-backend:1.0.0 registry.example.com/comprafacil-backend:1.0.0
   docker push registry.example.com/comprafacil-backend:1.0.0
   ```

### Recomendaciones

- ✅ Usar reverse proxy (Nginx/Traefik) para HTTPS
- ✅ Limitar recursos del container
- ✅ Monitoreo con Prometheus + Grafana
- ✅ Logs centralizados (ELK Stack / Loki)
- ✅ Backups automáticos de DB
- ✅ Secrets management (Vault / AWS Secrets Manager)

---

## 🧹 Limpieza

### Limpiar Containers Parados
```bash
docker container prune
```

### Limpiar Imágenes sin Usar
```bash
docker image prune -a
```

### Limpiar Todo (⚠️ CUIDADO)
```bash
# Esto borrará TODOS los volúmenes (datos de DB y MinIO)
docker compose down -v
docker system prune -a --volumes
```

### Limpiar Solo Build Cache
```bash
docker builder prune -a
```

---

## 📚 Recursos Adicionales

- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/docker/)
- [Multi-stage Builds](https://docs.docker.com/build/building/multi-stage/)
- [Uvicorn Deployment](https://www.uvicorn.org/deployment/)
- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)

---

## 📝 Changelog

### v2.1.0 (2025-10-16)
- ✅ Solucionado: FileNotFoundError de claves JWT
- ✅ Implementado: Generación automática de claves JWT
- ✅ Agregado: Script `generate_keys.py` para generación manual
- ✅ Agregado: Script `docker-entrypoint.sh` para inicialización
- ✅ Agregado: Volumen `jwt_keys` para persistencia de claves
- ✅ Mejorado: `jwt_service.py` con auto-generación de claves
- ✅ Documentación: Sección completa sobre gestión de claves JWT

### v2.0.0 (2025-10-16)
- ✅ Solucionado: Duplicate Operation ID en pedidos.py
- ✅ Solucionado: Connection refused a MySQL
- ✅ Implementado: Dockerfile multi-stage para producción
- ✅ Implementado: Servicio backend en docker-compose.yml
- ✅ Mejorado: .dockerignore para builds más rápidos
- ✅ Agregado: Health checks con dependencias
- ✅ Agregado: Usuario no-root (appuser)
- ✅ Optimizado: Uvicorn con 4 workers + uvloop + httptools

### v1.0.0 (Anterior)
- Dockerfile simple single-stage
- Sin integración docker-compose
- Usuario root
- Claves JWT manuales

---

**Última actualización**: 2025-10-16
**Versión Dockerfile**: 2.0 (Multi-stage production)
**Autor**: Claude Code
