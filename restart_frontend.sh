#!/bin/bash
# Script para limpiar caché y reiniciar el frontend

echo "🧹 Limpiando caché de Astro..."

cd /mnt/c/Users/balva/OneDrive/Escritorio/CompraFacil/frontend

# Limpiar caché de Astro
rm -rf .astro
rm -rf dist
rm -rf node_modules/.vite

echo "✅ Caché limpiado"
echo ""
echo "🚀 Ahora ejecuta manualmente:"
echo "   cd frontend"
echo "   npm run dev"
