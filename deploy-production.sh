#!/bin/bash

# Script para desplegar cambios a producción
# Este script actualiza tanto el backend como el frontend

set -e  # Salir si hay algún error

echo "🚀 Iniciando deployment a producción..."
echo ""

# Colores para output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Función para imprimir mensajes
print_step() {
    echo -e "${BLUE}➜ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

# Paso 1: Verificar que no hay cambios sin committear
print_step "Verificando estado de git..."
if [[ -n $(git status -s) ]]; then
    print_error "Tienes cambios sin commitear. Por favor haz commit primero."
    echo ""
    git status -s
    exit 1
fi
print_success "Git limpio"
echo ""

# Paso 2: Pull de cambios remotos (por si acaso)
print_step "Sincronizando con repositorio remoto..."
git pull origin main || true
print_success "Repositorio actualizado"
echo ""

# Paso 3: Detener servicios
print_step "Deteniendo servicios..."
cd infra
docker compose down
print_success "Servicios detenidos"
echo ""

# Paso 4: Rebuild del backend (incluye la nueva migración)
print_step "Reconstruyendo backend..."
docker compose build backend
print_success "Backend reconstruido"
echo ""

# Paso 5: Iniciar base de datos primero
print_step "Iniciando base de datos..."
docker compose up -d db minio
echo "Esperando a que la base de datos esté lista..."
sleep 10
print_success "Base de datos iniciada"
echo ""

# Paso 6: Aplicar migraciones
print_step "Aplicando migraciones de base de datos..."
docker compose run --rm backend poetry run alembic upgrade head
print_success "Migraciones aplicadas"
echo ""

# Paso 7: Iniciar backend
print_step "Iniciando backend..."
docker compose up -d backend
echo "Esperando a que el backend esté listo..."
sleep 5
print_success "Backend iniciado"
echo ""

# Paso 8: Rebuild del frontend
print_step "Reconstruyendo frontend..."
cd ../frontend

# Limpiar caché
rm -rf dist .astro node_modules/.vite

# Build de producción
npm run build

print_success "Frontend reconstruido"
echo ""

# Paso 9: Reiniciar el frontend (dependiendo de cómo lo tengas configurado)
print_step "Reiniciando frontend..."

# Aquí necesitas descomentar la línea que corresponda a tu setup:

# Si usas PM2:
# pm2 restart frontend

# Si usas systemd:
# sudo systemctl restart frontend

# Si usas node directamente:
pkill -f "node.*dist/server/entry.mjs" 2>/dev/null || true
nohup node dist/server/entry.mjs > frontend.log 2>&1 &

print_success "Frontend reiniciado"
echo ""

# Paso 10: Verificar que todo está corriendo
print_step "Verificando servicios..."
cd ../infra
docker compose ps

echo ""
print_success "✨ ¡Deployment completado exitosamente!"
echo ""
echo "📝 IMPORTANTE: Los usuarios deben:"
echo "   1. Cerrar sesión en https://inssa-utatlan.shop/"
echo "   2. Presionar Ctrl+Shift+R para limpiar caché"
echo "   3. Iniciar sesión nuevamente"
echo ""
echo "🔍 Verificar en:"
echo "   Frontend: https://inssa-utatlan.shop/"
echo "   Backend: https://api.inssa-utatlan.shop/health"
echo "   Docs: https://api.inssa-utatlan.shop/docs"
