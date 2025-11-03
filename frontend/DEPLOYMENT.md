# 🚀 Guía de Deployment - CompraFácil Frontend

## Variables de Entorno

### Desarrollo Local

Copia el archivo `.env.example` a `.env`:

```bash
cp .env.example .env
```

El archivo `.env` debe contener:

```env
# URL base del backend API
PUBLIC_API_BASE_URL=http://localhost:8000
```

### Producción

Para deployment en producción, configura las siguientes variables de entorno:

#### Vercel / Netlify / Otras plataformas

1. Ve a la configuración de tu proyecto en la plataforma
2. Agrega las siguientes variables de entorno:

```
PUBLIC_API_BASE_URL=https://api.tu-dominio.com
```

**Importante**: Reemplaza `https://api.tu-dominio.com` con la URL real de tu backend en producción.

#### Ejemplo con Vercel CLI

```bash
vercel env add PUBLIC_API_BASE_URL
# Cuando te pregunte el valor, ingresa: https://api.tu-dominio.com
```

#### Ejemplo con Netlify

En tu archivo `netlify.toml`:

```toml
[build.environment]
  PUBLIC_API_BASE_URL = "https://api.tu-dominio.com"
```

O desde la UI de Netlify:
1. Site settings → Build & deploy → Environment
2. Agrega `PUBLIC_API_BASE_URL` con el valor de tu API en producción

#### Docker

En tu `docker-compose.yml`:

```yaml
services:
  frontend:
    build: ./frontend
    environment:
      - PUBLIC_API_BASE_URL=https://api.tu-dominio.com
    ports:
      - "4321:4321"
```

O usando archivo `.env`:

```bash
docker run -e PUBLIC_API_BASE_URL=https://api.tu-dominio.com -p 4321:4321 frontend
```

## 🔧 Configuración del Backend API

### Desarrollo

El frontend usa dos formas de conectarse al backend:

1. **Servidor (SSR)**: Usa `PUBLIC_API_BASE_URL` directamente
   - Ejemplo: `http://localhost:8000`

2. **Cliente (Browser)**: Usa el proxy `/api` configurado en Astro
   - Las peticiones a `/api/*` se redirigen a `http://localhost:8000/*`

### Producción

En producción, necesitas:

1. **Configurar `PUBLIC_API_BASE_URL`** con la URL de tu backend
   - Ejemplo: `https://api.comprafacil.com`

2. **Configurar CORS** en tu backend para permitir peticiones desde tu dominio
   - Dominio frontend: `https://www.comprafacil.com`
   - Dominio backend: `https://api.comprafacil.com`

3. **Opcional**: Configurar proxy inverso en nginx/Apache si el backend está en el mismo servidor

### Ejemplo de configuración nginx (Producción)

```nginx
server {
    listen 80;
    server_name www.comprafacil.com;

    # Frontend (Astro build)
    location / {
        root /var/www/comprafacil/dist;
        try_files $uri $uri/ /index.html;
    }

    # Proxy al backend
    location /api/ {
        proxy_pass http://localhost:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🏗️ Build para Producción

```bash
# Instalar dependencias
npm install

# Build
npm run build

# Preview del build
npm run preview
```

El build se generará en la carpeta `dist/`.

## ✅ Checklist de Deployment

- [ ] Variables de entorno configuradas correctamente
- [ ] Backend accesible desde la URL configurada
- [ ] CORS configurado en el backend
- [ ] Certificados SSL configurados (HTTPS)
- [ ] Build de producción generado sin errores
- [ ] Archivos estáticos servidos correctamente
- [ ] API endpoints funcionando desde el frontend
- [ ] Imágenes de productos cargando correctamente

## 🐛 Troubleshooting

### Error: "Failed to fetch"

**Causa**: El backend no es accesible desde la URL configurada

**Solución**:
1. Verifica que `PUBLIC_API_BASE_URL` esté correcta
2. Verifica que el backend esté corriendo
3. Verifica CORS en el backend

### Error: "CORS policy"

**Causa**: El backend no permite peticiones desde tu dominio

**Solución**: Configura CORS en tu backend FastAPI:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://www.comprafacil.com"],  # Tu dominio frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Imágenes no cargan

**Causa**: Las URLs de las imágenes apuntan a localhost

**Solución**: Configura `FILES_BASE_URL` en el backend con la URL pública de tu storage (S3, MinIO, etc.)

## 📚 Más Información

- [Documentación de Astro - Environment Variables](https://docs.astro.build/en/guides/environment-variables/)
- [Documentación de FastAPI - CORS](https://fastapi.tiangolo.com/tutorial/cors/)
