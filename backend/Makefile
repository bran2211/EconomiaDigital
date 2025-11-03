.PHONY: install run test migrate revision seed clean reset hard-reset drop-db create-db drop-tables fresh help

.DEFAULT_GOAL := help

help: ## Mostrar este mensaje de ayuda
	@echo "╔════════════════════════════════════════════════════════════════╗"
	@echo "║  📋 Comandos Disponibles - CompraFácil Backend                ║"
	@echo "╚════════════════════════════════════════════════════════════════╝"
	@echo ""
	@echo "🎯 Comandos Básicos:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "📚 Documentación completa: ver MAKEFILE_COMMANDS.md"
	@echo ""

install: ## Instalar dependencias con Poetry
	poetry install

run: ## Ejecutar servidor de desarrollo
	cp --update=none .env.example .env || true
	poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

test: ## Ejecutar tests con pytest
	poetry run pytest

migrate: ## Aplicar migraciones pendientes
	poetry run alembic upgrade head

revision: ## Crear nueva migración (usar: make revision msg="descripción")
	poetry run alembic revision --autogenerate -m "$(msg)"

seed-rbac: ## Ejecutar seeder de roles y permisos (RBAC)
	poetry run python seed_rbac.py

seed: ## Ejecutar seeders para poblar BD
	$(MAKE) seed-rbac
	poetry run python -m app.seeders.user_seeder
	poetry run python -m app.seeders.branch_seeder
	poetry run python -m app.seeders.tipos_clases_seeder
	poetry run python -m app.seeders.proveedor_seeder
	poetry run python -m app.seeders.caja_seeder
	poetry run python -m app.seeders.cliente_seeder

clean: ## Limpiar archivos temporales Python
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} +

reset: ## ⚠️  Resetear BD (alembic downgrade+upgrade+seed)
	@echo "⚠️  ADVERTENCIA: Esto eliminará todas las tablas y datos!"
	@echo "Presiona Ctrl+C para cancelar o Enter para continuar..."
	@read confirm
	@echo "🔄 Revirtiendo todas las migraciones..."
	poetry run alembic downgrade base
	@echo "✅ Tablas eliminadas"
	@echo "🔄 Aplicando migraciones..."
	poetry run alembic upgrade head
	@echo "✅ Migraciones aplicadas"
	@echo "🌱 Ejecutando seeders..."
	$(MAKE) seed
	@echo "✅ Base de datos reseteada completamente"

hard-reset: ## ⚠️  Resetear BD completo (drop+create+migrate+seed)
	@echo "⚠️  ADVERTENCIA: Esto eliminará la base de datos completa y todos los datos!"
	@echo "Presiona Ctrl+C para cancelar o Enter para continuar..."
	@read confirm
	$(MAKE) drop-db
	$(MAKE) create-db
	@echo "🔄 Aplicando migraciones..."
	poetry run alembic upgrade head
	@echo "✅ Migraciones aplicadas"
	@echo "🌱 Ejecutando seeders..."
	$(MAKE) seed
	@echo "✅ Base de datos reseteada completamente"

drop-db: ## Eliminar base de datos
	@echo "🗑️  Eliminando base de datos..."
	@mysql -h $(shell grep DB_HOST .env | cut -d '=' -f2) \
		-u $(shell grep DB_USER .env | cut -d '=' -f2) \
		-p$(shell grep DB_PASSWORD .env | cut -d '=' -f2) \
		-e "DROP DATABASE IF EXISTS $(shell grep DB_NAME .env | cut -d '=' -f2);"
	@echo "✅ Base de datos eliminada"

create-db: ## Crear base de datos
	@echo "🔧 Creando base de datos..."
	@mysql -h $(shell grep DB_HOST .env | cut -d '=' -f2) \
		-u $(shell grep DB_USER .env | cut -d '=' -f2) \
		-p$(shell grep DB_PASSWORD .env | cut -d '=' -f2) \
		-e "CREATE DATABASE IF NOT EXISTS $(shell grep DB_NAME .env | cut -d '=' -f2) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
	@echo "✅ Base de datos creada"

drop-tables: ## Eliminar todas las tablas usando SQLAlchemy
	@echo "🗑️  Eliminando todas las tablas..."
	poetry run python drop_all_tables.py
	@echo "✅ Tablas eliminadas"

fresh: ## ⚡ Resetear BD (drop tables + migrate + seed) - RECOMENDADO
	@echo "⚠️  ADVERTENCIA: Esto eliminará todas las tablas y datos!"
	@echo "Presiona Ctrl+C para cancelar o Enter para continuar..."
	@read confirm
	@echo "🔄 Eliminando todas las tablas..."
	$(MAKE) drop-tables
	@echo "🔄 Marcando historia de migraciones como limpia..."
	poetry run alembic stamp base
	@echo "🔄 Aplicando migraciones desde cero..."
	poetry run alembic upgrade head
	@echo "✅ Migraciones aplicadas"
	@echo "🌱 Ejecutando seeders..."
	$(MAKE) seed
	@echo ""
	@echo "✅ ¡Base de datos reseteada completamente!"
	@echo "🚀 Lista para usar"
