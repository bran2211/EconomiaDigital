#!/bin/bash

echo "🚀 CompraFácil - Configuración de MinIO"
echo "========================================"
echo ""

# 1. Levantar MinIO
echo "📦 1. Levantando MinIO con Docker Compose..."
cd infra/
docker compose up -d minio
if [ $? -eq 0 ]; then
    echo "✅ MinIO iniciado correctamente"
else
    echo "❌ Error al iniciar MinIO"
    exit 1
fi

# 2. Esperar a que MinIO esté listo
echo ""
echo "⏳ 2. Esperando a que MinIO esté listo..."
sleep 5

# 3. Inicializar bucket
echo ""
echo "🪣 3. Inicializando bucket de productos..."
cd ../backend/
python scripts/init_minio.py
if [ $? -eq 0 ]; then
    echo "✅ Bucket inicializado correctamente"
else
    echo "❌ Error al inicializar bucket"
    exit 1
fi

echo ""
echo "✨ ¡Configuración completada!"
echo ""
echo "📍 Accesos:"
echo "  - MinIO Console: http://localhost:9001"
echo "  - Usuario: admin"
echo "  - Contraseña: admin123"
echo ""
echo "  - API MinIO: http://localhost:9000"
echo "  - Bucket: productos"
echo ""
echo "🔧 Próximos pasos:"
echo "  1. Accede a http://localhost:9001 y verifica el bucket 'productos'"
echo "  2. Prueba subir un logo: POST http://localhost:8000/configuraciones/upload-logo"
echo "  3. Las imágenes estarán disponibles en: http://localhost:9000/productos/"
echo ""
