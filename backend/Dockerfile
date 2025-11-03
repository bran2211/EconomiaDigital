# ============================================================
# Dockerfile para producción con multi-stage build
# Optimizado para menor tamaño de imagen y mejor seguridad
# ============================================================

# ------------------------------------------------------------
# Stage 1: Builder - Instalar dependencias
# ------------------------------------------------------------
FROM python:3.12-slim AS builder

# Variables de entorno para Python y Poetry
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_VERSION=1.8.3 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=1 \
    POETRY_VIRTUALENVS_CREATE=1 \
    POETRY_CACHE_DIR=/tmp/poetry_cache

# Instalar dependencias del sistema necesarias para compilación
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    libjpeg62-turbo-dev \
    zlib1g-dev \
    libfreetype6-dev \
    liblcms2-dev \
    libwebp-dev \
    libtiff5-dev \
    libpng-dev \
    libharfbuzz-dev \
    libfribidi-dev \
    libmariadb-dev-compat \
    && rm -rf /var/lib/apt/lists/*

# Instalar Poetry
RUN pip install --no-cache-dir poetry==${POETRY_VERSION}

WORKDIR /app

# Copiar solo archivos de dependencias primero (mejor cache de Docker)
COPY pyproject.toml poetry.lock ./

# Instalar dependencias en un virtualenv
# --no-root: no instalar el proyecto mismo, solo dependencias
# --only main: solo dependencias de producción (sin dev)
RUN poetry install --no-root --only main && \
    rm -rf $POETRY_CACHE_DIR

# ------------------------------------------------------------
# Stage 2: Runtime - Imagen final ligera
# ------------------------------------------------------------
FROM python:3.12-slim AS runtime

# Variables de entorno para Python
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PATH="/app/.venv/bin:$PATH" \
    APP_ENV=production

# Crear usuario no-root para mayor seguridad
RUN groupadd -r appuser && \
    useradd -r -g appuser -u 1000 -d /app -s /bin/bash appuser

# Instalar solo dependencias de runtime (no build tools)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    libjpeg62-turbo \
    zlib1g \
    libfreetype6 \
    liblcms2-2 \
    libwebp7 \
    libtiff6 \
    libpng16-16 \
    libharfbuzz0b \
    libfribidi0 \
    libmariadb3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiar virtualenv desde el stage de build
COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv

# Copiar código de la aplicación
COPY --chown=appuser:appuser . .

# Crear directorio de claves con permisos correctos
RUN mkdir -p /app/keys && chown appuser:appuser /app/keys

# Copiar entrypoint y convertir saltos de línea + dar permisos
COPY --chown=appuser:appuser docker-entrypoint.sh /usr/local/bin/
RUN sed -i 's/\r$//' /usr/local/bin/docker-entrypoint.sh && \
    chmod +x /usr/local/bin/docker-entrypoint.sh

# Cambiar a usuario no-root
USER appuser

# Exponer puerto
EXPOSE 8000

# Health check mejorado
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Usar entrypoint para inicialización
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Comando para ejecutar la aplicación
# TEMPORALMENTE en modo debug para diagnosticar error 403
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "1", \
     "--log-level", "debug"]
