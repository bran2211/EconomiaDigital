# 🔔 Sistema de Notificaciones - CompraFácil

## 📋 Resumen

Sistema completo de notificaciones en tiempo real con monitoreo automático de stock, alertas personalizadas por producto y soporte para notificaciones dirigidas a usuarios específicos o roles completos.

---

## ✨ Características Principales

### 🎯 Notificaciones Inteligentes
- **Alertas de Stock**: Notificaciones automáticas cuando el stock baja del umbral
- **Umbrales Personalizables**: Cada producto puede tener su propio umbral (ej: Producto A → 10 unidades, Producto B → 2 unidades)
- **Dos Niveles de Alerta**:
  - **Stock Bajo** (Warning) - Para managers
  - **Stock Crítico** (Urgente) - Para admins
- **Sistema Anti-Spam**: Cooldown de 60 minutos entre notificaciones del mismo producto

### 👥 Destinatarios Flexibles
- **Usuario Específico**: Notificación individual
- **Por Rol**: Notificación para todos los usuarios con ese rol (admin, manager, sales)
- **Ejemplos**:
  - Stock crítico → Todos los admins
  - Stock bajo → Todos los managers
  - Pedido asignado → Usuario específico

### ⏰ Actualizaciones en Tiempo Real
- **Polling Automático**: Revisa notificaciones cada 30 segundos
- **Badge Dinámico**: Contador de notificaciones no leídas
- **Auto-refresh**: Se actualiza sin recargar la página

---

## 🏗️ Arquitectura

### Backend (FastAPI + Clean Architecture)

```
backend/
├── alembic/versions/
│   └── 20e87f02639e_add_notificaciones_and_umbrales_stock.py  # Migración
├── app/
│   ├── domain/
│   │   ├── entities/
│   │   │   ├── notificacion.py              # Entidad Notificacion
│   │   │   └── producto_umbral_stock.py     # Entidad UmbralStock
│   │   └── repositories/
│   │       ├── notificacion_repository.py
│   │       └── producto_umbral_stock_repository.py
│   ├── infrastructure/
│   │   ├── orm/models.py                     # NotificacionModel, ProductoUmbralStockModel
│   │   └── repositories/
│   │       ├── notificacion_repository_impl.py
│   │       └── producto_umbral_stock_repository_impl.py
│   ├── schemas/
│   │   ├── notificacion.py                   # DTOs de notificaciones
│   │   └── producto_umbral_stock.py          # DTOs de umbrales
│   ├── presentation/api/
│   │   ├── notificaciones.py                 # 6 endpoints
│   │   └── umbrales_stock.py                 # 9 endpoints
│   └── services/
│       └── stock_monitor_service.py          # Monitoreo automático
```

### Frontend (Astro + Svelte + TypeScript)

```
frontend/
└── src/
    ├── lib/
    │   ├── api/
    │   │   └── notificaciones.ts              # API Client
    │   └── stores/
    │       └── systemNotifications.ts         # Store con polling
    └── components/
        ├── NotificationBell.svelte            # Campanita con badge
        ├── NotificationDropdown.svelte        # Lista de notificaciones
        └── Sidebar.svelte                     # Integración
```

---

## 🗄️ Base de Datos

### Tabla: `notificaciones`

```sql
CREATE TABLE notificaciones (
    id INT PRIMARY KEY AUTO_INCREMENT,
    tipo ENUM('stock_bajo', 'stock_critico', 'info', 'warning', 'error', 'success'),
    titulo VARCHAR(200) NOT NULL,
    mensaje TEXT NOT NULL,
    usuario_id INT NULL,                    -- Si NULL y rol != NULL → notificar a todos del rol
    rol ENUM('admin', 'manager', 'sales') NULL,  -- Si NULL y usuario_id != NULL → solo a ese usuario
    leida BOOLEAN DEFAULT FALSE,
    fecha_creacion DATETIME DEFAULT NOW(),
    fecha_lectura DATETIME NULL,
    producto_id INT NULL,                   -- Producto relacionado (para alertas de stock)
    metadata JSON NULL,                     -- Info adicional
    FOREIGN KEY (usuario_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE SET NULL,
    CHECK ((usuario_id IS NOT NULL AND rol IS NULL) OR (usuario_id IS NULL AND rol IS NOT NULL))
);
```

### Tabla: `producto_umbrales_stock`

```sql
CREATE TABLE producto_umbrales_stock (
    id INT PRIMARY KEY AUTO_INCREMENT,
    producto_id INT UNIQUE NOT NULL,        -- Un producto = un umbral
    umbral_minimo INT NOT NULL,             -- Stock mínimo (warning)
    umbral_critico INT NOT NULL,            -- Stock crítico (urgente)
    notificar_al_llegar BOOLEAN DEFAULT TRUE,
    ultima_notificacion DATETIME NULL,      -- Para cooldown
    activo BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT NOW(),
    updated_at DATETIME DEFAULT NOW() ON UPDATE NOW(),
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
    CHECK (umbral_critico < umbral_minimo),
    CHECK (umbral_minimo > 0 AND umbral_critico >= 0)
);
```

---

## 🔌 API Endpoints

### Notificaciones (`/notificaciones/`)

| Método | Endpoint | Descripción | Permisos |
|--------|----------|-------------|----------|
| GET | `/` | Obtener notificaciones del usuario (propias + de su rol) | Usuario autenticado |
| GET | `/count` | Contar notificaciones no leídas (para badge) | Usuario autenticado |
| PUT | `/{id}/leer` | Marcar una notificación como leída | Usuario autenticado |
| PUT | `/leer-todas` | Marcar todas como leídas | Usuario autenticado |
| POST | `/` | Crear notificación manual | Solo admin |
| DELETE | `/{id}` | Eliminar notificación | Propietario o admin |

### Umbrales de Stock (`/umbrales-stock/`)

| Método | Endpoint | Descripción | Permisos |
|--------|----------|-------------|----------|
| GET | `/` | Listar todos los umbrales | Admin/Manager |
| GET | `/producto/{id}` | Obtener umbral de un producto | Admin/Manager |
| POST | `/` | Crear umbral para un producto | Admin/Manager |
| PUT | `/{id}` | Actualizar umbral | Admin/Manager |
| DELETE | `/{id}` | Eliminar umbral | Solo admin |
| POST | `/{id}/activar` | Activar monitoreo | Admin/Manager |
| POST | `/{id}/desactivar` | Desactivar monitoreo | Admin/Manager |
| GET | `/productos-stock-bajo` | Obtener alertas de stock | Admin/Manager |
| POST | `/ejecutar-monitoreo` | Ejecutar monitoreo manual | Solo admin |

---

## 💻 Uso del Sistema

### 1. Configurar Umbrales de Stock

```bash
# Crear un umbral para un producto
POST /umbrales-stock/
{
  "producto_id": 123,
  "umbral_minimo": 10,      # Alertar cuando stock <= 10
  "umbral_critico": 2,      # Alertar cuando stock <= 2
  "notificar_al_llegar": true,
  "activo": true
}
```

**Ejemplo Real**:
- Laptop HP: umbral_minimo = 5, umbral_critico = 1
- Mouse Logitech: umbral_minimo = 50, umbral_critico = 10
- Cable HDMI: umbral_minimo = 100, umbral_critico = 20

### 2. Monitoreo Automático

El servicio revisa automáticamente el stock cada cierto tiempo (configurable):

```python
# En el backend, ejecutar periódicamente (cron job, scheduler, etc.)
from app.services.stock_monitor_service import run_stock_monitor

# Ejecutar monitoreo
stats = await run_stock_monitor(session, cooldown_minutes=60)

# Retorna:
# {
#   "productos_revisados": 45,
#   "notificaciones_creadas": 3,
#   "productos_stock_bajo": 2,
#   "productos_stock_critico": 1
# }
```

También se puede ejecutar manualmente desde el frontend:

```bash
POST /umbrales-stock/ejecutar-monitoreo
# Solo admin puede ejecutar
```

### 3. Frontend - Notificaciones en Tiempo Real

El componente `NotificationBell` se integra automáticamente en el Sidebar:

```svelte
<!-- Ya incluido en Sidebar.svelte -->
<NotificationBell />
```

**Características**:
- **Badge rojo** con contador de no leídas
- **Animación pulse** cuando hay notificaciones nuevas
- **Dropdown** al hacer clic
- **Polling automático** cada 30 segundos
- **Responsive** (drawer en móvil, dropdown en desktop)

### 4. Crear Notificaciones Manuales (Admin)

```bash
POST /notificaciones/
{
  "tipo": "info",
  "titulo": "Mantenimiento programado",
  "mensaje": "El sistema estará en mantenimiento mañana de 2-4 AM",
  "rol": "admin",              # Notificar a todos los admins
  "metadata": {
    "fecha_mantenimiento": "2025-10-21T02:00:00"
  }
}
```

O para un usuario específico:

```bash
POST /notificaciones/
{
  "tipo": "success",
  "titulo": "Pedido procesado",
  "mensaje": "El pedido #12345 ha sido procesado exitosamente",
  "usuario_id": 42,            # Solo para el usuario 42
  "metadata": {
    "pedido_id": 12345
  }
}
```

---

## 🔄 Flujo Completo

### Escenario: Stock Bajo Detectado

1. **Producto X** tiene stock actual de **8 unidades**
2. **Umbral configurado**: min=10, crítico=2
3. **Servicio de Monitoreo** ejecuta revisión
4. **Detecta** que 8 <= 10 (stock bajo)
5. **Crea notificación** para rol "manager":
   ```
   Tipo: stock_bajo
   Título: "📊 Stock Bajo: Producto X"
   Mensaje: "El producto 'Producto X' tiene stock bajo.
            Stock actual: 8 unidades
            Umbral mínimo: 10 unidades
            Se recomienda reabastecer pronto."
   Rol: manager
   ```
6. **Todos los managers** ven la notificación en su campanita
7. **Badge** muestra el contador de no leídas
8. **Manager hace clic** en la campanita
9. **Ve la notificación** en el dropdown
10. **Marca como leída** y toma acción

### Escenario: Stock Crítico

Si el stock baja a **1 unidad**:
1. **Servicio detecta** que 1 <= 2 (stock crítico)
2. **Crea notificación** para rol "admin":
   ```
   Tipo: stock_critico
   Título: "⚠️ Stock CRÍTICO: Producto X"
   Mensaje: "El producto 'Producto X' tiene stock CRÍTICO.
            Stock actual: 1 unidades
            Umbral crítico: 2 unidades
            Se requiere abastecimiento URGENTE."
   Rol: admin
   ```
3. **Todos los admins** ven la alerta crítica (color rojo)

---

## 🎨 Tipos de Notificaciones

| Tipo | Emoji | Color | Uso |
|------|-------|-------|-----|
| `stock_critico` | ⚠️ | Rojo | Stock por debajo del umbral crítico |
| `stock_bajo` | 📊 | Naranja | Stock por debajo del umbral mínimo |
| `success` | ✅ | Verde | Operación exitosa |
| `error` | ❌ | Rojo | Error en operación |
| `warning` | ⚠️ | Amarillo | Advertencia general |
| `info` | ℹ️ | Azul | Información general |

---

## 🔐 Permisos por Rol

| Acción | Admin | Manager | Sales |
|--------|-------|---------|-------|
| Ver notificaciones propias | ✅ | ✅ | ✅ |
| Ver notificaciones del rol | ✅ | ✅ | ✅ |
| Marcar como leída | ✅ | ✅ | ✅ |
| Eliminar propia | ✅ | ✅ | ✅ |
| Crear notificación | ✅ | ❌ | ❌ |
| Ver umbrales | ✅ | ✅ | ❌ |
| Crear/Editar umbrales | ✅ | ✅ | ❌ |
| Eliminar umbrales | ✅ | ❌ | ❌ |
| Ejecutar monitoreo manual | ✅ | ❌ | ❌ |

---

## 🚀 Cómo Iniciar

### 1. Backend

```bash
# Las migraciones ya están aplicadas
cd backend/

# El backend ya está configurado, solo iniciar
make run
# o
docker compose up backend
```

### 2. Frontend

```bash
cd frontend/
npm install
npm run dev
```

### 3. Configurar Umbrales

1. Ir a `/panel/` (como admin o manager)
2. La campanita 🔔 aparecerá en el Sidebar
3. Configurar umbrales manualmente vía API o crear interfaz de administración

**Ejemplo con cURL**:

```bash
# Obtener token de autenticación
TOKEN="tu_token_jwt"

# Crear umbral
curl -X POST http://localhost:8000/umbrales-stock/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "producto_id": 1,
    "umbral_minimo": 10,
    "umbral_critico": 2,
    "notificar_al_llegar": true,
    "activo": true
  }'
```

### 4. Ejecutar Monitoreo (Manual)

```bash
curl -X POST http://localhost:8000/umbrales-stock/ejecutar-monitoreo \
  -H "Authorization: Bearer $TOKEN"
```

---

## ⚙️ Configuración

### Cooldown de Notificaciones

Por defecto: 60 minutos entre notificaciones del mismo producto.

Para cambiar:

```python
# En backend/app/services/stock_monitor_service.py
await run_stock_monitor(session, cooldown_minutes=30)  # 30 minutos
```

### Intervalo de Polling (Frontend)

Por defecto: 30 segundos.

Para cambiar:

```typescript
// En frontend/src/lib/stores/systemNotifications.ts
const POLLING_INTERVAL = 15000; // 15 segundos
```

---

## 📊 Próximas Mejoras (Opcional)

1. **WebSocket en lugar de Polling**: Notificaciones instantáneas
2. **Push Notifications del Navegador**: Notificaciones fuera del sitio
3. **Página de historial completo**: Ver todas las notificaciones archivadas
4. **Filtros avanzados**: Por tipo, fecha, producto
5. **Configuración de umbrales desde UI**: Interfaz gráfica para managers
6. **Notificaciones por email**: Enviar email cuando stock es crítico
7. **Dashboard de alertas**: Panel con estadísticas de notificaciones
8. **Programación de monitoreo**: Configurar horarios específicos para revisión

---

## 🐛 Troubleshooting

### Las notificaciones no aparecen

1. Verificar que el usuario esté autenticado
2. Verificar que haya umbrales configurados
3. Ejecutar monitoreo manual: `POST /umbrales-stock/ejecutar-monitoreo`
4. Revisar consola del navegador para errores

### El badge no actualiza

1. Verificar que el polling esté activo (consola: "Polling de notificaciones iniciado")
2. Verificar token de autenticación válido
3. Limpiar caché y recargar

### No puedo crear umbrales

1. Verificar rol (debe ser admin o manager)
2. Verificar que el producto exista
3. Verificar que umbral_critico < umbral_minimo

---

## 📝 Notas Técnicas

- **Sistema anti-spam**: No notifica más de 1 vez por hora por producto
- **Transaccional**: Todas las operaciones son atómicas (commit/rollback)
- **Asíncrono**: Todo el backend usa async/await
- **Type-safe**: Frontend completamente tipado con TypeScript
- **Reactive**: Svelte stores para reactividad automática
- **Clean Architecture**: Separación de capas (dominio, infraestructura, presentación)

---

## 🎯 Resumen

✅ **Backend Completo**:
- Migración de BD aplicada
- 15 endpoints API
- Servicio de monitoreo automático
- Repositorios con Clean Architecture

✅ **Frontend Completo**:
- API Client
- Store reactivo con polling
- Componente NotificationBell con badge
- Dropdown de notificaciones
- Integrado en Sidebar

✅ **Sistema Funcional**:
- Notificaciones por usuario o rol
- Umbrales personalizables por producto
- Monitoreo automático de stock
- Anti-spam con cooldown
- Tiempo real con polling

¡El sistema está **100% funcional** y listo para usar! 🎉
