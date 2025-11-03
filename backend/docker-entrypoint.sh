#!/bin/bash
set -e

# ============================================================
# Docker Entrypoint para CompraFácil Backend
# ============================================================
# Este script se ejecuta al iniciar el container y:
# 1. Crea el directorio de claves JWT si no existe
# 2. Establece permisos correctos
# 3. Ejecuta el comando especificado (uvicorn)
# ============================================================

echo "🚀 Iniciando CompraFácil Backend..."

# Crear directorio de claves si no existe
KEYS_DIR="/app/keys"
if [ ! -d "$KEYS_DIR" ]; then
    echo "📁 Creando directorio de claves: $KEYS_DIR"
    mkdir -p "$KEYS_DIR"
fi

# Establecer permisos del directorio (ignoring errors if volume-mounted)
chmod 755 "$KEYS_DIR" 2>/dev/null || echo "⚠️  No se pudieron establecer permisos en $KEYS_DIR (probablemente montado como volumen)"

# Verificar si las claves existen
PRIVATE_KEY="$KEYS_DIR/private_key.pem"
PUBLIC_KEY="$KEYS_DIR/public_key.pem"

if [ -f "$PRIVATE_KEY" ] && [ -f "$PUBLIC_KEY" ]; then
    echo "✅ Claves JWT encontradas"
    # Asegurar permisos correctos (ignoring errors if volume-mounted)
    chmod 600 "$PRIVATE_KEY" 2>/dev/null || true
    chmod 644 "$PUBLIC_KEY" 2>/dev/null || true
else
    echo "⚠️  Claves JWT no encontradas"
    echo "   Las claves se generarán automáticamente al iniciar la aplicación"
fi

# Mostrar información del entorno
echo "📊 Información del entorno:"
echo "   - Usuario: $(whoami)"
echo "   - Directorio de trabajo: $(pwd)"
echo "   - DB_HOST: ${DB_HOST:-localhost}"
echo "   - APP_ENV: ${APP_ENV:-development}"

# Ejecutar migraciones si se solicita
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    echo "🗄️  Ejecutando migraciones de base de datos..."
    MIGRATION_ACTION=${MIGRATION_ACTION:-upgrade}
    if [ "$MIGRATION_ACTION" = "stamp" ]; then
        echo "   (Modo stamp) Marcando migraciones como aplicadas..."
        alembic stamp head
    else
        alembic upgrade head
    fi
    echo "✅ Migraciones completadas"
fi

# Ejecutar seeders opcionalmente
if [ "${RUN_SEEDERS:-false}" = "true" ]; then
    echo "🌱 Ejecutando seeders iniciales..."
    python -m app.seeders.user_seeder
    python -m app.seeders.branch_seeder
    python -m app.seeders.tipos_clases_seeder
    python -m app.seeders.proveedor_seeder
    python -m app.seeders.caja_seeder
    python -m app.seeders.cliente_seeder
    echo "✅ Seeders ejecutados"
fi

# Ejecutar comando especificado (normalmente uvicorn)
echo "▶️  Ejecutando: $@"
exec "$@"
