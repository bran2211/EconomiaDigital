🎯 Prompt para Generar CRUDs Backend - Basado en Clean Architecture (Usuarios CompraFácil)

  Formato de solicitud:
  Crear CRUD de [ENTIDAD] para el backend siguiendo Clean Architecture y el patrón de usuarios, incluyendo:
  - [OPERACIONES] (Create, Read, Update, Delete, especiales)
  - [CAMPOS_PRINCIPALES]
  - [VALIDACIONES_ESPECÍFICAS]
  - [RELACIONES_Y_FUNCIONALIDADES]

  📋 Plantilla Completa:

  Crear CRUD de [ENTIDAD] para el backend siguiendo Clean Architecture:

  **Entidad:** [NOMBRE_ENTIDAD]
  **Operaciones:** [Create/Read/Update/Delete/SoftDelete/Restore/etc.]

  **Campos principales:**
  - [campo1]: [tipo] - [descripción, validaciones, constraints]
  - [campo2]: [tipo] - [descripción, validaciones, constraints]
  - [campoN]: [tipo] - [descripción, validaciones, constraints]

  **Relaciones:**
  - [entidad_relacionada]: [tipo_relación] - [descripción]

  **Validaciones específicas:**
  - [validación1]: [descripción y reglas]
  - [validación2]: [descripción y reglas]

  **Funcionalidades especiales:**
  - [paginación, soft delete, filtros, búsqueda, etc.]

  **Consideraciones:**
  - [requirements específicos, integraciones, business rules]

  🏗️ Lo que Claude implementará automáticamente siguiendo Clean Architecture:

  Estructura de Archivos Generada (siguiendo patrón usuarios):

  backend/app/
  ├── domain/
  │   ├── entities/[entidad].py              # Entity pura (dataclass)
  │   └── repositories/[entidad]_repository.py  # Interface/Protocol
  ├── infrastructure/
  │   ├── orm/models.py                      # Agregar [Entidad]Model
  │   └── repositories/[entidad]_repository_impl.py  # Implementación SQLAlchemy
  ├── schemas/[entidad].py                   # DTOs Pydantic
  ├── use_cases/[entidad]_use_cases.py       # Business Logic
  └── presentation/api/[entidad]s.py         # FastAPI Router

  Características implementadas automáticamente:

  ✅ Domain Entity (domain/entities/[entidad].py):
  - Dataclass pura sin dependencias externas
  - Properties y métodos de negocio
  - Enums para valores controlados
  - Validation properties (is_deleted, etc.)
  - Equals y hash methods apropiados

  ✅ Repository Interface (domain/repositories/[entidad]_repository.py):
  - Hereda de BaseRepository[Entidad]
  - Métodos abstractos específicos de la entidad
  - get_by_id, create, update, delete base
  - Métodos especiales (get_by_email, exists, etc.)
  - get_paginated con filtros avanzados
  - soft_delete, restore si aplica
  - Métodos para relaciones específicas

  ✅ SQLAlchemy Model (infrastructure/orm/models.py):
  - Mapped columns con tipos apropiados
  - Indexes automáticos para búsquedas
  - Foreign Keys y relaciones
  - Constraints únicos y validaciones DB
  - Campos de auditoría (created_at, updated_at)
  - Soft delete fields si aplica
  - Enums SQLAlchemy para valores controlados

  ✅ Repository Implementation (infrastructure/repositories/[entidad]_repository_impl.py):
  - Implementación completa de interface
  - Métodos helper _model_to_entity y _entity_to_model
  - Async SQLAlchemy queries optimizadas
  - Paginación robusta con math.ceil
  - Filtros dinámicos (search, status, etc.)
  - Ordenamiento configurable (asc/desc)
  - Manejo de errores y validaciones
  - Soft delete/restore logic
  - Joins eficientes para relaciones

  ✅ Pydantic Schemas (schemas/[entidad].py):
  - [Entidad]Base: campos comunes
  - [Entidad]Create: validaciones para creación
  - [Entidad]Update: campos opcionales para update
  - [Entidad]Response: respuesta con metadatos
  - [Entidad]ListParams: parámetros de filtrado
  - [Entidad]PaginatedResponse: respuesta paginada
  - [Entidad]StatusResponse: respuestas de status
  - Validators personalizados con regex
  - Field descriptions y constraints
  - from_attributes = True para ORM integration

  ✅ Use Cases (use_cases/[entidad]_use_cases.py):
  - Lógica de negocio pura
  - Validaciones de dominio avanzadas
  - Manejo de HTTPException con status codes
  - create_[entidad]: validaciones úniques
  - update_[entidad]: validaciones de existencia
  - get_[entidad]_by_id: con manejo de not found
  - get_[entidad]s_paginated: filtros y ordenamiento
  - soft_delete/restore si aplica
  - activate/deactivate si tiene is_active
  - Conversion Entity <-> Schema

  ✅ API Router (presentation/api/[entidad]s.py):
  - FastAPI router con prefix y tags
  - Dependency injection pattern
  - POST / - crear (201 status)
  - GET / - listar paginado con Query params
  - GET /{id} - obtener por ID
  - PUT /{id} - actualizar completo
  - DELETE /{id} - eliminar (soft si aplica)
  - PATCH /{id}/restore - restaurar si soft delete
  - PATCH /{id}/activate|deactivate - si aplica
  - Docstrings detallados
  - Response models específicos
  - Query parameter validation
  - Manejo de errores HTTP

  ✅ Funcionalidades avanzadas automáticas:
  - Paginación completa: page, limit, total, has_next, has_prev
  - Búsqueda flexible: múltiples campos con ILIKE
  - Filtros dinámicos: por estado, categoría, etc.
  - Ordenamiento: cualquier campo, asc/desc
  - Soft Delete: deleted_at, deleted_by tracking
  - Auditoría: created_at, updated_at automáticos
  - Validaciones Pydantic: regex, constraints, custom validators
  - Relaciones optimizadas: selectinload, joins eficientes
  - Error handling: HTTPException con messages descriptivos
  - Type safety: Full typing con generics
  - Async/await: Todo asíncrono con AsyncSession

  💎 Ejemplos de Uso:

  Productos E-commerce:

  Crear CRUD de productos para el backend siguiendo Clean Architecture:

  **Entidad:** Producto
  **Operaciones:** Create, Read, Update, SoftDelete, Restore, Activate, Deactivate

  **Campos principales:**
  - nombre: str(200) - Único, requerido, min_length=3
  - descripcion: text - Opcional, descripción larga
  - precio: Decimal(10,2) - Requerido, > 0, validación monetaria
  - sku: str(50) - Único, alfanumérico, auto-generado si no se proporciona
  - categoria_id: int - FK a categories, requerido
  - stock: int - Default 0, >= 0
  - stock_minimo: int - Default 5, >= 0
  - imagen_principal: str(500) - URL imagen, opcional
  - imagenes_adicionales: JSON - Array de URLs, opcional
  - peso: Decimal(8,2) - Gramos, opcional, > 0
  - dimensiones: JSON - {largo, ancho, alto}, opcional
  - activo: bool - Default True
  - featured: bool - Default False, productos destacados

  **Relaciones:**
  - categoria: Many-to-One - Producto pertenece a una categoría
  - variantes: One-to-Many - Variantes del producto (talla, color)
  - reviews: One-to-Many - Reseñas de clientes

  **Validaciones específicas:**
  - SKU único en sistema, formato alfanumérico
  - Precio mayor a 0, formato monetario GTQ
  - Stock no negativo, alertas stock mínimo
  - Categoría debe existir y estar activa
  - URLs de imágenes válidas si se proporcionan

  **Funcionalidades especiales:**
  - Búsqueda por nombre, SKU, descripción
  - Filtros: categoría, precio (min/max), stock, featured, activo
  - Ordenamiento: nombre, precio, stock, created_at, featured
  - Paginación completa con metadatos
  - Soft delete con restauración
  - Activar/desactivar productos
  - Stock tracking y alertas
  - Productos destacados

  Categorías Jerárquicas:

  Crear CRUD de categorías para el backend siguiendo Clean Architecture:

  **Entidad:** Categoria
  **Operaciones:** Create, Read, Update, SoftDelete, Restore, Reorder

  **Campos principales:**
  - nombre: str(100) - Único por nivel, requerido
  - descripcion: text - Descripción opcional
  - slug: str(150) - Único, URL-friendly, auto-generado
  - parent_id: int - FK self-reference, opcional
  - nivel: int - Calculado automático, depth en jerarquía
  - ruta: str(500) - Path completo "/cat1/cat2/cat3"
  - icono: str(50) - Clase CSS icono, opcional
  - color: str(7) - Hex color (#FFFFFF), opcional
  - imagen_url: str(500) - URL imagen categoría
  - orden: int - Orden de display, auto-asignado
  - activa: bool - Default True
  - meta_title: str(200) - SEO title
  - meta_description: str(300) - SEO description

  **Relaciones:**
  - parent: Many-to-One self - Categoría padre
  - children: One-to-Many self - Sub-categorías
  - productos: One-to-Many - Productos en categoría

  **Validaciones específicas:**
  - Slug único y formato URL válido
  - No puede ser padre de sí misma (circular reference)
  - Máximo 3 niveles de profundidad
  - Nombre único dentro del mismo nivel/padre
  - Color formato hexadecimal válido

  **Funcionalidades especiales:**
  - Vista jerárquica con niveles
  - Búsqueda en nombre y descripción
  - Filtros: nivel, activa, parent_id
  - Ordenamiento jerárquico automático
  - Mover categorías (cambiar parent)
  - Conteo de productos por categoría
  - Generar breadcrumbs automáticos
  - Validar referencias antes de eliminar

  Pedidos (Complejo con Estados):

  Crear CRUD de pedidos para el backend siguiendo Clean Architecture:

  **Entidad:** Pedido
  **Operaciones:** Create, Read, Update (solo estado), Cancel, GetByStatus

  **Campos principales:**
  - numero_pedido: str(20) - Único, auto-generado (PED-YYYYMMDD-0001)
  - cliente_id: int - FK usuarios, requerido
  - sucursal_id: int - FK sucursales, requerido
  - estado: enum - pendiente, confirmado, preparando, listo, entregado, cancelado
  - fecha_pedido: datetime - Auto-asignada
  - fecha_entrega: datetime - Opcional, estimada
  - subtotal: Decimal(10,2) - Calculado, sum productos
  - impuestos: Decimal(10,2) - Calculado, % subtotal
  - descuento: Decimal(10,2) - Default 0, aplicado
  - total: Decimal(10,2) - Calculado, subtotal + impuestos - descuento
  - metodo_pago: enum - efectivo, tarjeta, transferencia
  - notas: text - Comentarios adicionales
  - direccion_entrega: JSON - Datos completos dirección
  - telefono_contacto: str(20) - Para delivery

  **Relaciones:**
  - cliente: Many-to-One - Usuario cliente
  - sucursal: Many-to-One - Sucursal origen
  - items: One-to-Many - Items del pedido (productos + cantidad)
  - pagos: One-to-Many - Registro de pagos

  **Validaciones específicas:**
  - Solo actualizar estado en flujo lógico válido
  - No retroceder estados (excepto admin)
  - Validar stock disponible al crear
  - Total debe coincidir con sum(items)
  - Cliente debe existir y estar activo

  **Funcionalidades especiales:**
  - Estados con máquina de estados
  - Búsqueda por número, cliente, teléfono
  - Filtros: estado, fecha, sucursal, método_pago
  - Reportes por período y estado
  - Cálculo automático de totales
  - Reserva temporal de stock
  - Notificaciones cambio estado
  - Audit trail de cambios

  🛠️ Personalización Disponible:

  Campos Especiales:

  **Campos principales:**
  - precio: Decimal(10,2) - Con validación monetaria GTQ
  - fecha: datetime - Con timezone UTC
  - coordenadas: JSON - {lat: float, lng: float}
  - configuracion: JSON - Objeto flexible key-value
  - archivo: str(500) - URL con validación formato
  - enum_personalizado: enum - valores específicos del dominio

  Validaciones Personalizadas:

  **Validaciones específicas:**
  - formato_guatemalteco: telefono regex +502
  - nit_guatemalteco: validación DPI/NIT format
  - rango_fechas: fecha_inicio < fecha_fin
  - stock_suficiente: validar disponibilidad
  - jerarquia_valida: no circular references

  Relaciones Avanzadas:

  **Relaciones:**
  - many_to_many: tabla_intermedia con campos extra
  - self_reference: jerárquicas con niveles
  - polymorphic: diferentes tipos relacionados
  - cascade_delete: eliminación en cascada
  - lazy_loading: optimización queries N+1

  ⚡ Ventajas del Patrón Clean Architecture:

  1. Separación de responsabilidades: Cada capa tiene una función específica
  2. Testeable: Lógica de negocio independiente de framework
  3. Escalable: Fácil agregar nuevas features
  4. Mantenible: Cambios en una capa no afectan otras
  5. Database agnostic: Cambiar ORM sin afectar business logic
  6. Async optimized: Toda la arquitectura es asíncrona
  7. Type safe: Full typing con MyPy compatibility

  🚀 Comandos Incluidos:

  Al generar el CRUD, Claude también incluirá:

  # Crear migración
  make revision msg="add [entidad] table"

  # Aplicar migración
  make migrate

  # Ejecutar tests
  make test

  # Poblar datos ejemplo
  python -m app.seeders.[entidad]_seeder