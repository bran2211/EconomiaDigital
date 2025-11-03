# 🔐 Sistema de Autenticación JWT - CompraFácil

Sistema completo de autenticación implementado con JWT RS256, tabla users, seeders y endpoints seguros.

## 🏗️ Arquitectura Implementada

### Capa de Dominio
- **User Entity**: `app/domain/entities/user.py`
- **User Repository Interface**: `app/domain/repositories/user_repository.py`

### Capa de Infraestructura
- **User Model (ORM)**: `app/infrastructure/orm/models.py`
- **User Repository Implementation**: `app/infrastructure/repositories/user_repository_impl.py`

### Servicios Core
- **JWT Service**: `app/core/jwt_service.py` - Manejo de tokens RS256
- **Auth Service**: `app/core/auth_service.py` - Hash passwords y blacklist
- **Dependencies**: `app/core/dependencies.py` - Middleware de autenticación

### Casos de Uso
- **Auth Use Cases**: `app/use_cases/auth_use_cases.py`
- **User Use Cases**: `app/use_cases/user_use_cases.py`

### Endpoints API
- **Auth Endpoints**: `app/presentation/api/auth.py`
- **User Endpoints**: `app/presentation/api/users.py`
- **Protected Endpoints**: `app/presentation/api/protected.py`

## 🔑 Configuración JWT

### Algoritmo de Seguridad
- **Algoritmo**: RS256 (RSA con SHA-256)
- **Claves RSA**: Generadas en `backend/keys/`
  - `private_key.pem` - Clave privada (protegida con password)
  - `public_key.pem` - Clave pública
- **Expiración Access Token**: 5 minutos
- **Expiración Refresh Token**: 30 días

### Variables de Entorno
```env
JWT_PRIVATE_KEY_PASSWORD=comprafacil2024
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=5
JWT_ALGORITHM=RS256
```

## 🗃️ Tabla Users

### Estructura de la Tabla
```sql
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT NOW(),
    updated_at DATETIME DEFAULT NOW() ON UPDATE NOW()
);
```

### Índices
- `ix_users_id` - Clave primaria
- `ix_users_email` - Único para email
- `ix_users_username` - Único para username

## 🌱 Seeders de Usuarios

### Usuarios de Prueba (5)
1. **Admin**: admin@comprafacil.com / admin123456
2. **Carlos**: carlos.rodriguez@gmail.com / carlos123456  
3. **María**: maria.gonzalez@yahoo.com / maria123456
4. **Juan**: juan.perez@hotmail.com / juan123456
5. **Ana**: ana.martinez@outlook.com / ana123456

### Ejecutar Seeders
```bash
# Con Makefile
make seed

# Directamente
poetry run python -m app.seeders.user_seeder
```

## 🚀 Endpoints Disponibles

### Autenticación
- `POST /auth/login` - Login con email/username y password
- `POST /auth/logout` - Logout (blacklist token)
- `POST /auth/refresh` - Renovar access token
- `GET /auth/me` - Información del usuario actual (protegido)

### Usuarios
- `POST /users/register` - Registrar nuevo usuario

### Rutas Protegidas (requieren JWT)
- `GET /protected/profile` - Perfil del usuario actual
- `GET /protected/dashboard` - Dashboard personalizado

### Health Check
- `GET /health` - Estado de la API

## 🔧 Uso del Sistema

### 1. Aplicar Migración
```bash
# Con Makefile
make migrate

# Con Alembic directamente
poetry run alembic upgrade head
```

### 2. Ejecutar Seeders
```bash
make seed
```

### 3. Ejecutar API
```bash
make run
```

### 4. Probar Endpoints

#### Login
```bash
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "login": "admin@comprafacil.com",
    "password": "admin123456"
  }'
```

**Respuesta:**
```json
{
  "user": {
    "id": 1,
    "email": "admin@comprafacil.com",
    "username": "admin",
    "first_name": "Admin",
    "last_name": "CompraFácil",
    "phone": "+1234567890",
    "is_active": true,
    "created_at": "2025-09-08T01:00:00"
  },
  "tokens": {
    "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 300
  }
}
```

#### Acceso a Ruta Protegida
```bash
curl -X GET "http://localhost:8000/protected/profile" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### Refresh Token
```bash
curl -X POST "http://localhost:8000/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

#### Logout
```bash
curl -X POST "http://localhost:8000/auth/logout" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## 🛡️ Seguridad Implementada

### Características de Seguridad
✅ **Algoritmo RS256** - Más seguro que HS256  
✅ **Claves RSA protegidas** - Clave privada con password  
✅ **Tokens de corta duración** - 5 minutos para access token  
✅ **Refresh tokens** - 30 días de validez  
✅ **Blacklist de tokens** - Logout efectivo  
✅ **Hash de passwords** - bcrypt con salt  
✅ **Validación de entrada** - Pydantic schemas  
✅ **Middleware de autenticación** - Protección automática  

### Validaciones
- Email único en la base de datos
- Username único en la base de datos
- Contraseñas hasheadas con bcrypt
- Tokens firmados con RSA
- Verificación de tokens en cada request protegido
- Blacklist para logout efectivo

## 📋 Comandos Disponibles

```bash
# Instalar dependencias
make install

# Ejecutar servidor de desarrollo
make run

# Crear migración
make revision msg="descripción"

# Aplicar migraciones
make migrate

# Ejecutar seeders
make seed

# Limpiar archivos temporales
make clean

# Ejecutar tests
make test
```

## 🎯 URLs de Desarrollo

- **API**: http://localhost:8000
- **Documentación**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health**: http://localhost:8000/health

## ⚠️ Notas Importantes

1. **Claves RSA**: Las claves están en `backend/keys/` - NO commitear a producción
2. **Password de Clave**: Cambiar `JWT_PRIVATE_KEY_PASSWORD` en producción
3. **Base de datos**: Asegurar que MySQL esté ejecutándose
4. **Dependencies**: Instalar todas las nuevas dependencias JWT
5. **Migración**: Ejecutar migración antes de usar la API
6. **Seeders**: Ejecutar solo una vez o verificará duplicados

¡El sistema de autenticación JWT está completamente funcional y listo para usar! 🚀