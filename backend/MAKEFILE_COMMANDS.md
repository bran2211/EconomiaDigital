# 📖 Comandos del Makefile

Guía de referencia rápida para los comandos disponibles en el Makefile del backend.

## 🎯 Comandos Básicos

### `make install`
Instala todas las dependencias del proyecto usando Poetry.

```bash
make install
```

### `make run`
Ejecuta el servidor de desarrollo con hot-reload.

```bash
make run
```
- Copia `.env.example` a `.env` si no existe
- Inicia Uvicorn en http://localhost:8000
- Hot-reload activado

### `make test`
Ejecuta todos los tests usando pytest.

```bash
make test
```

### `make clean`
Limpia archivos temporales de Python (`.pyc`, `__pycache__`).

```bash
make clean
```

---

## 🗄️ Comandos de Base de Datos

### `make migrate`
Aplica todas las migraciones pendientes.

```bash
make migrate
```
- Ejecuta: `alembic upgrade head`
- Aplica todas las migraciones desde la última aplicada hasta la más reciente

### `make revision msg="descripción"`
Crea una nueva migración automáticamente.

```bash
make revision msg="add user table"
```
- Genera un archivo de migración en `alembic/versions/`
- Detecta cambios automáticamente comparando modelos con la BD
- **Importante**: Siempre revisa el archivo generado antes de aplicarlo

### `make seed`
Ejecuta todos los seeders para poblar la base de datos con datos iniciales.

```bash
make seed
```

Ejecuta los siguientes seeders en orden:
1. `user_seeder` - Usuarios y roles
2. `branch_seeder` - Sucursales
3. `tipos_clases_seeder` - Tipos y clases de productos
4. `proveedor_seeder` - Proveedores
5. `caja_seeder` - Cajas
6. `cliente_seeder` - Clientes de prueba

---

## 🔄 Comandos de Reseteo de Base de Datos

### ⚠️ ADVERTENCIA
**Estos comandos eliminan TODOS los datos de la base de datos. Úsalos con precaución.**

### `make reset` (Recomendado)
Resetea la base de datos usando Alembic de forma segura.

```bash
make reset
```

**Proceso:**
1. ⚠️ Solicita confirmación (presiona Enter para continuar o Ctrl+C para cancelar)
2. 🔄 Ejecuta `alembic downgrade base` (elimina todas las tablas)
3. ✅ Ejecuta `alembic upgrade head` (recrea todas las tablas)
4. 🌱 Ejecuta todos los seeders

**Ventajas:**
- Usa el sistema de migraciones de Alembic
- Más controlado y predecible
- Mantiene el historial de migraciones

**Cuándo usar:**
- Durante desarrollo cuando necesitas resetear completamente
- Cuando las migraciones se corrompen
- Para volver a un estado limpio conocido

---

### `make hard-reset` (Método Agresivo)
Elimina y recrea completamente la base de datos.

```bash
make hard-reset
```

**Proceso:**
1. ⚠️ Solicita confirmación (presiona Enter para continuar o Ctrl+C para cancelar)
2. 🗑️ Ejecuta `DROP DATABASE` (elimina la base de datos completa)
3. 🔧 Ejecuta `CREATE DATABASE` (crea la base de datos nueva)
4. ✅ Ejecuta `alembic upgrade head` (crea todas las tablas)
5. 🌱 Ejecuta todos los seeders

**Ventajas:**
- Garantiza una base de datos completamente limpia
- Útil cuando hay problemas con metadatos o tablas de sistema
- Resetea también el historial de migraciones de Alembic

**Cuándo usar:**
- Cuando `make reset` no funciona correctamente
- Problemas graves con la estructura de la base de datos
- Quieres empezar completamente desde cero

**Requisitos:**
- Cliente MySQL instalado (`mysql`)
- Variables de entorno en `.env`: `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`

---

### `make drop-db`
Solo elimina la base de datos (no la recrea).

```bash
make drop-db
```
- Ejecuta: `DROP DATABASE IF EXISTS ecommerce_db`
- **No solicita confirmación**, úsalo con cuidado

### `make create-db`
Solo crea la base de datos (si no existe).

```bash
make create-db
```
- Ejecuta: `CREATE DATABASE IF NOT EXISTS ecommerce_db`
- Usa charset UTF8MB4 y collation unicode_ci

---

## 📋 Flujos de Trabajo Comunes

### 🆕 Nuevo Desarrollador (Configuración Inicial)

```bash
# 1. Clonar el repositorio y entrar al backend
cd backend/

# 2. Instalar dependencias
make install

# 3. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales

# 4. Crear base de datos (si no existe)
make create-db

# 5. Aplicar migraciones
make migrate

# 6. Poblar con datos iniciales
make seed

# 7. Ejecutar servidor
make run
```

---

### 🔄 Resetear Base de Datos Durante Desarrollo

```bash
# Método seguro (recomendado)
make reset

# Método agresivo (si hay problemas)
make hard-reset
```

---

### 🏗️ Crear Nueva Migración

```bash
# 1. Modificar modelos en app/infrastructure/orm/models.py

# 2. Generar migración automáticamente
make revision msg="add campo_nuevo to users table"

# 3. Revisar el archivo generado en alembic/versions/

# 4. Aplicar la migración
make migrate

# 5. (Opcional) Si hay datos, actualizar seeders
```

---

### 🐛 Solución de Problemas

#### Migraciones corruptas o inconsistentes
```bash
# Opción 1: Reseteo limpio con Alembic
make reset

# Opción 2: Si no funciona, reseteo completo
make hard-reset
```

#### Base de datos en estado desconocido
```bash
# Eliminar y recrear desde cero
make hard-reset
```

#### Solo quiero datos frescos (sin cambiar estructura)
```bash
# Truncar tablas y re-seedear
# (Necesitarías crear un comando custom para esto)
```

---

## 💡 Tips y Mejores Prácticas

### ✅ Buenas Prácticas

1. **Siempre revisa las migraciones autogeneradas** antes de aplicarlas
2. **Usa `make reset`** en lugar de `make hard-reset` cuando sea posible
3. **Haz backup** de datos importantes antes de resetear
4. **Documenta tus migraciones** con mensajes descriptivos
5. **Commitea las migraciones** al repositorio

### ⚠️ Advertencias

1. **Nunca uses `make reset` o `make hard-reset` en producción**
2. **Los seeders sobrescriben datos** - ten cuidado si hay datos reales
3. **`make hard-reset` requiere MySQL CLI** instalado en el sistema
4. **Los comandos no piden confirmación dos veces** - sé cuidadoso

### 🔒 En Producción

En entornos de producción, **NUNCA** uses:
- `make reset`
- `make hard-reset`
- `make drop-db`

En su lugar, usa:
- `make migrate` para aplicar migraciones
- Scripts específicos para data migrations
- Backups antes de cualquier cambio estructural

---

## 🆘 Ayuda Rápida

Ver todos los comandos disponibles:
```bash
make help
# O simplemente:
make
```

Verificar sintaxis del Makefile:
```bash
make -n reset  # Muestra lo que haría sin ejecutar
```

---

## 📚 Referencias

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Poetry Documentation](https://python-poetry.org/docs/)
- [Uvicorn Documentation](https://www.uvicorn.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
