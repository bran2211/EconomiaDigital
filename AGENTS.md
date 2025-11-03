# CLAUDE.md - CompraFácil E-commerce Monorepo

Este archivo contiene información específica para Claude Code sobre el proyecto CompraFácil.

## 🏗️ Arquitectura del Proyecto

### Monorepo Structure
```
CompraFacil/
├── backend/          # FastAPI + Clean Architecture
├── frontend/         # Astro + Svelte + Tailwind
├── infra/           # Docker Compose
└── docs/            # Documentación (futuro)
```

### Backend - Clean Architecture
```
backend/app/
├── core/            # Configuración y servicios base
├── domain/          # Entidades y repositorios (interfaces)
├── infrastructure/  # Implementaciones (ORM, repositorios)
├── use_cases/       # Casos de uso de negocio
├── presentation/    # API endpoints (FastAPI routers)
└── schemas/         # DTOs con Pydantic
```

## 🛠️ Tecnologías y Versiones

### Backend
- **FastAPI**: 0.116.1 (framework web async)
- **SQLAlchemy**: 2.0.43 (ORM async)
- **Alembic**: 1.16.5 (migraciones async)
- **Pydantic**: 2.11.7 (validación y serialización)
- **AsyncMy**: Driver MySQL async
- **Python**: 3.12+

### Frontend
- **Astro**: 4.15+ (framework estático)
- **Svelte**: 4.2+ (componentes reactivos)
- **Tailwind CSS**: 3.4+ (estilos utility-first)
- **TypeScript**: Configurado y funcional
- **Node**: 20+ LTS

### Base de Datos
- **MySQL**: 8.0
- **Conexiones**: Asíncronas vía AsyncMy
- **Migraciones**: Alembic async configurado

## ⚙️ Comandos de Desarrollo

### Backend
```bash
# Instalación (con Poetry)
cd backend/
poetry install

# Instalación (con pip/venv)
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt  # Si existe, sino instalar manualmente

# Ejecutar servidor de desarrollo
make run
# o: poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Migraciones
make revision msg="descripción"  # Crear migración
make migrate                     # Aplicar migraciones

# Testing
make test
# o: poetry run pytest
```

### Frontend
```bash
cd frontend/
npm install           # Instalar dependencias
npm run dev          # Servidor de desarrollo
npm run build        # Build para producción
npm run preview      # Preview del build
```

### Docker
```bash
cd infra/
docker compose up -d      # Levantar todos los servicios
docker compose logs -f    # Ver logs
docker compose down       # Parar servicios
docker compose down -v    # Parar y limpiar volúmenes
```

## 🚀 URLs y Servicios

### Desarrollo Local
- **Frontend**: http://localhost:4321
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### Docker
- **Frontend**: http://localhost:4321
- **Backend**: http://localhost:8000
- **MySQL**: localhost:3306 (usuario: ecommerce, pass: 45218450)

## 🔧 Configuración

### Variables de Entorno (Backend)
```env
APP_ENV=development
APP_PORT=8000
DB_USER=ecommerce
DB_PASSWORD=45218450
DB_HOST=localhost      # 'db' para Docker
DB_PORT=3306
DB_NAME=ecommerce_db
```

### Archivos de Configuración
- `backend/.env` - Variables de entorno del backend
- `backend/alembic.ini` - Configuración de migraciones
- `frontend/astro.config.mjs` - Configuración de Astro
- `frontend/tailwind.config.cjs` - Configuración de Tailwind
- `infra/docker-compose.yml` - Orquestación de containers

## 📝 Patrones de Desarrollo

### Backend - Clean Architecture
1. **Entities** (`domain/entities/`): POPOs sin dependencias
2. **Repositories** (`domain/repositories/`): Interfaces abstractas
3. **Use Cases** (`use_cases/`): Lógica de negocio pura
4. **Infrastructure** (`infrastructure/`): Implementaciones concretas
5. **Presentation** (`presentation/api/`): Controllers/Endpoints

### Frontend - Component Architecture
1. **Layouts** (`src/layouts/`): Plantillas base de página
2. **Components** (`src/components/`): Componentes reutilizables (Astro + Svelte)
3. **Pages** (`src/pages/`): Rutas de la aplicación
4. **Styles** (`src/styles/`): Estilos globales y Tailwind

## 🧪 Testing

### Backend Testing
```bash
# Estructura de tests (futuro)
tests/
├── unit/           # Tests unitarios
├── integration/    # Tests de integración
└── e2e/           # Tests end-to-end
```

### Frontend Testing
```bash
# Para verificar compilación
npm run build

# TypeScript check
npx tsc --noEmit --skipLibCheck
```

## 🚨 Consideraciones Importantes

### Seguridad
- No commitear archivos `.env` con credenciales reales
- Usar variables de entorno para configuración sensible
- Validar entrada de datos con Pydantic
- Sanitizar queries SQL (SQLAlchemy se encarga)

### Performance
- Usar conexiones async en toda la aplicación
- Implementar paginación en endpoints futuros
- Optimizar queries SQL con relaciones lazy/eager apropiadas
- Usar Astro para renderizado estático cuando sea posible

### Mantenimiento
- Seguir convenciones de naming establecidas
- Mantener Clean Architecture separando responsabilidades
- Documentar nuevos endpoints en docstrings
- Usar TypeScript estricto en frontend

## 🔄 Flujo de Trabajo

### Agregar Nueva Funcionalidad
1. **Backend**:
   - Crear entidad en `domain/entities/`
   - Definir repositorio en `domain/repositories/`
   - Implementar repositorio en `infrastructure/repositories/`
   - Crear caso de uso en `use_cases/`
   - Agregar endpoint en `presentation/api/`
   - Crear migración con Alembic

2. **Frontend**:
   - Crear componente Svelte si es necesario
   - Agregar página Astro o modificar existente
   - Integrar con API del backend
   - Aplicar estilos con Tailwind

### Base de Datos
```bash
# Crear nueva migración
cd backend/
make revision msg="add user table"

# Revisar migración generada
# Editar si es necesario: alembic/versions/xxxxx_add_user_table.py

# Aplicar migración
make migrate
```

## 📋 Checklist para Nuevas Features

- [ ] Tests unitarios escritos
- [ ] Documentación actualizada
- [ ] Migraciones de BD creadas y probadas
- [ ] Validación de entrada implementada
- [ ] Manejo de errores apropiado
- [ ] Logging agregado donde sea necesario
- [ ] Performance revisada
- [ ] Seguridad evaluada

## 🎯 Estado Actual del Proyecto

### ✅ Completado
- Estructura base del monorepo
- Backend con Clean Architecture
- Endpoint `/health` funcional
- Frontend con Astro + Svelte + Tailwind
- Configuración de Docker Compose
- Alembic para migraciones async
- Documentación básica

### 🚧 Por Implementar (ejemplos futuros)
- Autenticación y autorización
- Modelos de usuario, producto, pedido
- CRUD APIs para entidades principales
- Tests unitarios e integración
- CI/CD pipeline
- Logging estructurado
- Monitoreo y métricas
- Cache con Redis
- Queue system para tareas async

## 📚 Referencias

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Astro Documentation](https://astro.build/)
- [Svelte Documentation](https://svelte.dev/)
- [Tailwind CSS Documentation](https://tailwindcss.com/)

---

**Nota para Claude**: Este proyecto sigue Clean Architecture en el backend y utiliza tecnologías modernas. Al trabajar con él, mantén la separación de responsabilidades y sigue los patrones establecidos.