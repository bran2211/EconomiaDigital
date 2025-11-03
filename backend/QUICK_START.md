# 🚀 Guía de Inicio Rápido - CompraFácil Backend

## 📋 Ver Comandos Disponibles

```bash
make help
# o simplemente:
make
```

---

## 🔥 Comandos Más Usados

### Resetear Base de Datos Completamente

```bash
# Método recomendado (usa Alembic)
make reset
```

**Lo que hace:**
1. ⚠️ Solicita confirmación
2. 🔄 Elimina todas las tablas (`alembic downgrade base`)
3. ✅ Recrea todas las tablas (`alembic upgrade head`)
4. 🌱 Ejecuta todos los seeders

---

### Resetear Base de Datos (Método Agresivo)

```bash
# Si tienes problemas con make reset
make hard-reset
```

**Lo que hace:**
1. ⚠️ Solicita confirmación
2. 🗑️ Dropea la base de datos completa
3. 🔧 Crea la base de datos nueva
4. ✅ Aplica todas las migraciones
5. 🌱 Ejecuta todos los seeders

**Requiere:** Cliente MySQL instalado

---

## 📊 Flujo de Trabajo Típico

### 1️⃣ Desarrollo Normal

```bash
# Ejecutar servidor
make run
```

### 2️⃣ Crear Nueva Migración

```bash
# 1. Modificar modelos en app/infrastructure/orm/models.py

# 2. Generar migración
make revision msg="agregar campo email a usuarios"

# 3. Revisar archivo generado en alembic/versions/

# 4. Aplicar migración
make migrate
```

### 3️⃣ Resetear Durante Desarrollo

```bash
# Cuando necesitas empezar de cero
make reset

# Si hay problemas con migraciones
make hard-reset
```

---

## ⚡ Atajos Rápidos

| Comando | Descripción |
|---------|-------------|
| `make` | Muestra ayuda |
| `make run` | Ejecuta servidor |
| `make migrate` | Aplica migraciones |
| `make seed` | Ejecuta seeders |
| `make reset` | 🔄 Resetea BD completa |
| `make hard-reset` | 🗑️ Resetea BD agresivo |

---

## ⚠️ Advertencias Importantes

### NO uses en producción:
- ❌ `make reset`
- ❌ `make hard-reset`
- ❌ `make drop-db`

### Solo para desarrollo:
- ✅ `make reset` - Desarrollo local
- ✅ `make hard-reset` - Cuando algo falla

### Siempre revisa:
- 📝 Migraciones autogeneradas antes de aplicar
- 💾 Haz backup de datos importantes
- 🔐 No commits accidentales de `.env`

---

## 🆘 Solución de Problemas

### Error: "mysql: command not found"
```bash
# Para make hard-reset necesitas MySQL CLI
# Ubuntu/Debian:
sudo apt install mysql-client

# macOS:
brew install mysql-client
```

### Error: Migraciones inconsistentes
```bash
# Opción 1: Reset limpio
make reset

# Opción 2: Reset completo
make hard-reset
```

### Error: Puerto 8000 en uso
```bash
# Encontrar proceso
lsof -i :8000

# Matar proceso
kill -9 <PID>

# O usar otro puerto
poetry run uvicorn app.main:app --port 8001
```

---

## 📚 Documentación Completa

Para más detalles ver: **`MAKEFILE_COMMANDS.md`**

---

## ✨ Ejemplos Prácticos

### Ejemplo 1: Nuevo Desarrollador

```bash
cd backend/
make install
cp .env.example .env
# Editar .env con credenciales
make create-db
make migrate
make seed
make run
```

### Ejemplo 2: Resetear Todo

```bash
make reset
# Presiona Enter cuando pregunte
# Espera a que termine
# ¡Listo!
```

### Ejemplo 3: Agregar Nueva Tabla

```bash
# 1. Crear modelo en models.py
# 2. Generar migración
make revision msg="add productos table"

# 3. Revisar alembic/versions/xxxxx_add_productos_table.py
# 4. Aplicar
make migrate

# 5. Crear seeder si necesario
# 6. Ejecutar seeder
make seed
```

---

## 🎯 Tips Pro

1. **Usa `make reset` frecuentemente** durante desarrollo
2. **Commitea migraciones** al git
3. **Documenta seeders** complejos
4. **Revisa siempre** migraciones autogeneradas
5. **Backup antes** de cambios grandes

---

**¡Listo para desarrollar! 🚀**
