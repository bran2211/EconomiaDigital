🎯 Prompt para Generar CRUDs Frontend - Basado en Usuarios CompraFácil

  Formato de solicitud:
  Crear CRUD de [ENTIDAD] para el frontend siguiendo el patrón de usuarios, incluyendo:
  - [OPERACIONES] (Create, Read, Update, Delete)
  - [CAMPOS_PRINCIPALES]
  - [VALIDACIONES_ESPECIALES]
  - [FUNCIONALIDADES_ADICIONALES]

  📋 Plantilla Completa:

  Crear CRUD de [ENTIDAD] para el frontend siguiendo el patrón de usuarios:

  **Entidad:** [NOMBRE_ENTIDAD]
  **Operaciones:** [Create/Read/Update/Delete - especificar cuáles]

  **Campos principales:**
  - [campo1]: [tipo] - [descripción/validación]
  - [campo2]: [tipo] - [descripción/validación]
  - [campoN]: [tipo] - [descripción/validación]

  **Validaciones especiales:**
  - [validación1]
  - [validación2]

  **Funcionalidades adicionales:**
  - [búsqueda, filtros, paginación, etc.]

  **Consideraciones especiales:**
  - [requisitos específicos, integraciones, etc.]

  🏗️ Lo que Claude implementará automáticamente siguiendo el patrón de usuarios:

  Estructura de Archivos Generada:

  frontend/src/
  ├── lib/api/[entidad].ts              # API client siguiendo patrón de users.ts
  ├── components/
  │   ├── Create[Entidad]Modal.svelte   # Modal crear (patrón: CreateUserModal)
  │   ├── Edit[Entidad]Modal.svelte     # Modal editar (patrón: EditUserModal)
  │   └── [Entidad]Page.svelte          # Página principal (patrón: UsuariosPage)
  └── pages/[entidad].astro             # Página Astro (patrón: usuarios.astro)

  Características incluidas automáticamente:

  ✅ API Client (lib/api/[entidad].ts):
  - Interfaces TypeScript para entidad, create, update
  - PaginatedResponse con paginación completa
  - Clase API con métodos async/await
  - Manejo de autenticación (Bearer token)
  - Manejo de errores Pydantic (422)
  - Métodos: getAll, getById, create, update, delete, restore
  - Parámetros de filtrado y búsqueda
  - Ordenamiento y paginación

  ✅ Modal Crear (Create[Entidad]Modal.svelte):
  - Formulario con validación en tiempo real
  - Campos con iconos de Lucide
  - Validaciones personalizadas por campo
  - Estados de loading con spinner animado
  - Manejo de errores y notificaciones
  - Backdrop click y escape key para cerrar
  - Botones con estados disabled
  - Design system Tailwind consistente

  ✅ Modal Editar (Edit[Entidad]Modal.svelte):
  - Pre-población de campos con datos existentes
  - Detección de cambios (solo envía campos modificados)
  - Información del registro (ID, fechas)
  - Validaciones idénticas al create
  - Toggle switches para campos boolean
  - Misma UX que CreateModal

  ✅ Página Principal ([Entidad]Page.svelte):
  - Header con título, descripción y botón crear
  - Card de filtros moderno con:
    - Búsqueda con debounce
    - Filtros por campos específicos
    - Estados y categorías
  - Tabla responsiva con:
    - Columnas adaptativas (ocultan en mobile)
    - Badges de estado con colores
    - Avatares/iconos por entidad
    - Acciones (editar, activar/desactivar, eliminar)
  - Paginación completa:
    - Desktop: números de página
    - Mobile: anterior/siguiente
    - Información de registros mostrados
  - Estados vacíos con call-to-action
  - Loading states con LoadingSpinner
  - Modals integrados

  ✅ Página Astro ([entidad].astro):
  - Layout AuthenticatedLayout
  - Script para montar componente Svelte
  - Título dinámico

  ✅ Funcionalidades avanzadas:
  - Notificaciones: Sistema de toast integrado
  - Confirmaciones: Modal de confirmación para eliminar
  - Estados de carga: Spinners y disabled states
  - Validaciones: Regex personalizados, requeridos, formatos
  - Responsive: Mobile-first con Tailwind
  - Accesibilidad: ARIA labels, roles, keyboard navigation
  - SEO: Meta tags apropiados

  💎 Ejemplos de Uso:

  Productos E-commerce:

  Crear CRUD de productos para el frontend siguiendo el patrón de usuarios:

  **Entidad:** Producto
  **Operaciones:** Create, Read, Update, Delete

  **Campos principales:**
  - nombre: string - Nombre único del producto
  - descripcion: text - Descripción detallada
  - precio: number - Precio en GTQ, debe ser > 0
  - categoria_id: select - Relación con categorías
  - stock: number - Inventario disponible >= 0
  - sku: string - Código único alfanumérico
  - activo: boolean - Estado del producto
  - imagen_url: string - URL de imagen principal

  **Validaciones especiales:**
  - SKU único en el sistema
  - Precio mayor a 0
  - Stock no negativo
  - Nombre mínimo 3 caracteres

  **Funcionalidades adicionales:**
  - Búsqueda por nombre y SKU
  - Filtros por categoría y estado
  - Ordenar por precio, stock, fecha
  - Vista de productos con imágenes

  Categorías:

  Crear CRUD de categorías para el frontend siguiendo el patrón de usuarios:

  **Entidad:** Categoría
  **Operaciones:** Create, Read, Update, Delete

  **Campos principales:**
  - nombre: string - Nombre único de categoría
  - descripcion: text - Descripción opcional
  - slug: string - URL friendly, auto-generado
  - padre_id: select - Categoría padre (opcional)
  - activa: boolean - Estado de la categoría
  - icono: string - Clase de icono opcional

  **Validaciones especiales:**
  - Slug único y formato URL
  - No puede ser padre de sí misma
  - Nombre entre 3-50 caracteres

  **Funcionalidades adicionales:**
  - Vista jerárquica de categorías
  - Contador de productos por categoría
  - Búsqueda por nombre
  - Filtro activas/inactivas

  Pedidos (Solo lectura y actualización de estado):

  Crear CRUD de pedidos para el frontend siguiendo el patrón de usuarios:

  **Entidad:** Pedido
  **Operaciones:** Read, Update (solo estado)

  **Campos principales:**
  - numero_pedido: string - Código único readonly
  - cliente_nombre: string - Nombre readonly
  - fecha_pedido: date - Fecha readonly
  - estado: select - pendiente, confirmado, enviado, entregado, cancelado
  - total: number - Total readonly
  - productos: array - Lista de productos readonly
  - direccion_envio: text - Dirección readonly

  **Validaciones especiales:**
  - Solo actualizar campo estado
  - Estados en flujo lógico (no retroceder)

  **Funcionalidades adicionales:**
  - Filtros por estado y fechas
  - Búsqueda por número de pedido
  - Exportar pedidos por rango de fechas
  - Vista detalle con productos

  🎨 Personalización Disponible:

  Colores y Temas:

  **Consideraciones especiales:**
  - Colores primarios: verde para productos, azul para categorías
  - Iconos: Package para productos, Folder para categorías
  - Badges personalizados por estado

  Campos Especiales:

  **Campos principales:**
  - imagen: file - Campo de upload de imagen
  - fecha_vencimiento: date - Con validación de fecha futura
  - precio: currency - Formato GTQ con validación
  - porcentaje: number - Entre 0-100 con símbolo %

  ⚡ Ventajas del Patrón:

  1. Consistencia: Misma UX en toda la aplicación
  2. Mantenibilidad: Patrón establecido y familiar
  3. Escalabilidad: Fácil agregar nuevas entidades
  4. Responsive: Mobile-first design
  5. Accesibilidad: Cumple estándares WCAG
  6. Performance: Lazy loading y paginación
  7. UX: Feedback inmediato y estados claros