#!/bin/bash

# Script para rebuilder y deployar el frontend con fix de HTTPS
# Uso: ./rebuild-and-deploy.sh

echo "🚀 Iniciando rebuild del frontend con fix de HTTPS..."
echo ""

# Ir al directorio del frontend
cd "$(dirname "$0")"

# Limpiar caché
echo "🧹 Limpiando caché..."
rm -rf dist .astro node_modules/.vite
echo "✅ Caché limpiado"
echo ""

# Rebuilder
echo "🔨 Buildeando proyecto..."
npm run build
if [ $? -ne 0 ]; then
    echo "❌ Error en el build"
    exit 1
fi
echo "✅ Build completado"
echo ""

# Reiniciar servicio (ajusta según tu setup)
echo "🔄 Reiniciando servicio..."

# Descomenta la línea que corresponda a tu setup:

# Si usas PM2:
# pm2 restart frontend

# Si usas systemd:
# sudo systemctl restart frontend

# Si usas Docker:
# cd ../infra && docker compose restart frontend

# Si usas node directamente:
# pkill -f "node.*dist/server/entry.mjs" && nohup node dist/server/entry.mjs &

echo "✅ ¡Deploy completado!"
echo ""
echo "🔍 Verifica en https://inssa-utatlan.shop/tienda"
echo "   No debería haber errores de Mixed Content"
