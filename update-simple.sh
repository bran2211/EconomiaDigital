#!/bin/bash

# Script SIMPLE para actualizar producción
# Solo hace lo esencial

echo "🚀 Actualizando producción..."
echo ""

# 1. Aplicar la migración en el backend
echo "1️⃣ Aplicando migración de base de datos..."
cd backend
poetry run alembic upgrade head
echo "✅ Migración aplicada"
echo ""

# 2. Rebuild del frontend
echo "2️⃣ Reconstruyendo frontend..."
cd ../frontend
rm -rf dist .astro
npm run build
echo "✅ Frontend reconstruido"
echo ""

# 3. Reiniciar frontend
echo "3️⃣ Reiniciando frontend..."
pkill -f "node.*dist/server/entry.mjs" 2>/dev/null || true
sleep 2
nohup node dist/server/entry.mjs > ../logs/frontend.log 2>&1 &
echo "✅ Frontend reiniciado"
echo ""

echo "✨ ¡Listo!"
echo ""
echo "📝 IMPORTANTE: Dile a los usuarios que:"
echo "   1. Cierren sesión"
echo "   2. Presionen Ctrl+Shift+R"
echo "   3. Inicien sesión de nuevo"
echo ""
echo "Para ver logs del frontend:"
echo "   tail -f logs/frontend.log"
