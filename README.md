# CompraFácil - E-commerce Monorepo

Monorepo minimalista para e-commerce construido con arquitectura limpia y tecnologías modernas.

## 🏗️ Arquitectura

```
ecommerce-monorepo/
├── backend/          # FastAPI + Clean Architecture
├── frontend/         # Astro + Svelte + Tailwind
├── infra/           # Docker Compose
├── .editorconfig
├── .gitignore
└── README.md
```

## 🚀 Tecnologías

### Backend
- **FastAPI** v0.116.1
- **SQLAlchemy** v2.0.43 (async)
- **Alembic** v1.16.5 (async migrations)
- **Pydantic** v2.11.7
- **Python** 3.12

### Frontend
- **Astro** v5.13.5
- **Svelte** v5.38.7
- **Tailwind CSS** v4.1.13
- **Node** 20+

### Base de Datos
- **MySQL** 8.0 con conexiones asíncronas
- **AsyncMy** driver para SQLAlchemy

### Infraestructura
- **Docker** & Docker Compose
- Contenedores para desarrollo

## 🛠️ Desarrollo Local

### Prerrequisitos
- Python 3.12+
- Node 20+ (LTS)
- Poetry (para Python)
- Docker & Docker Compose (opcional)

### Backend

```bash
cd backend/

# Instalar dependencias
make install
# o: poetry install

# Copiar variables de entorno
cp .env.example .env

# Ejecutar servidor de desarrollo
make run
# o: poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Crear migración
make revision msg="descripcion de la migracion"

# Aplicar migraciones
make migrate
```

El backend estará disponible en: http://localhost:8000

### Frontend

```bash
cd frontend/

# Instalar dependencias
npm install

# Ejecutar servidor de desarrollo
npm run dev
```

El frontend estará disponible en: http://localhost:4321

## 🐳 Docker

### Ejecutar todo con Docker Compose

```bash
cd infra/

# Levantar servicios
docker compose up -d

# Ver logs
docker compose logs -f

# Parar servicios
docker compose down

# Parar servicios y eliminar volúmenes
docker compose down -v
```

### Servicios disponibles:
- **Frontend**: http://localhost:4321
- **Backend**: http://localhost:8000
- **Base de datos**: localhost:3306

## 📡 Endpoints

### Health Check
- `GET /health` - Retorna `{"status": "ok"}`

## 🧪 Testing

### Backend
```bash
cd backend/
make test
# o: poetry run pytest
```

### Frontend
```bash
cd frontend/
npm run build  # Verifica que compila correctamente
```

## 📁 Estructura del Backend (Clean Architecture)

```
backend/
├── app/
│   ├── core/              # Configuración y servicios base
│   │   ├── config.py      # Configuración con Pydantic Settings
│   │   ├── database.py    # Conexión async a MySQL
│   │   └── logging.py     # Configuración de logs
│   ├── domain/            # Lógica de negocio
│   │   ├── entities/      # Entidades POPO
│   │   └── repositories/  # Interfaces de repositorios
│   ├── infrastructure/    # Implementaciones
│   │   ├── orm/          # Modelos SQLAlchemy
│   │   └── repositories/ # Implementaciones de repositorios
│   ├── use_cases/        # Casos de uso
│   ├── presentation/     # Capa de presentación
│   │   └── api/         # Routers FastAPI
│   └── schemas/          # DTOs Pydantic
├── alembic/              # Migraciones async
├── pyproject.toml        # Configuración Poetry
├── Makefile              # Scripts de desarrollo
└── Dockerfile
```

## 🎨 Estructura del Frontend

```
frontend/
├── src/
│   ├── layouts/          # Layouts de Astro
│   ├── components/       # Componentes Astro y Svelte
│   ├── pages/           # Páginas de Astro
│   └── styles/          # CSS global (Tailwind)
├── public/              # Archivos estáticos
├── package.json
├── astro.config.mjs
├── tailwind.config.cjs
└── Dockerfile
```

## ⚙️ Variables de Entorno

Copia `backend/.env.example` a `backend/.env` y ajusta según sea necesario:

```bash
APP_ENV=development
APP_PORT=8000
DB_USER=ecommerce
DB_PASSWORD=password123
DB_HOST=localhost
DB_PORT=3306
DB_NAME=ecommerce_db
```

## 📝 Notas de Desarrollo

- El backend usa **Clean Architecture** con capas bien separadas
- Alembic está configurado para **migraciones asíncronas**
- El frontend usa **Astro** con integración de **Svelte**
- Tailwind CSS configurado con **v4.1.13**
- Docker Compose incluye healthchecks y dependencias
- Solo incluye endpoint `/health` como base minimalista

## 🚦 Estado del Proyecto

✅ Estructura base del monorepo  
✅ Backend con FastAPI y Clean Architecture  
✅ Migraciones asíncronas con Alembic  
✅ Frontend con Astro + Svelte + Tailwind  
✅ Docker Compose para desarrollo  
✅ Endpoint `/health` funcional  
⚠️ Sin lógica de negocio (por diseño)  
⚠️ Listo para desarrollo de funcionalidades