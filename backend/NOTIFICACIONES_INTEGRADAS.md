# 🔔 Sistema de Notificaciones Integradas - CompraFácil

## 📋 Resumen

El sistema de notificaciones ahora está **completamente integrado** en los flujos de negocio principales del sistema. Las notificaciones se generan automáticamente cuando ocurren eventos importantes.

---

## ✅ Eventos que Generan Notificaciones Automáticas

### 📊 VENTAS

| Evento | Notificación | Destinatario | Trigger |
|--------|--------------|--------------|---------|
| **Venta Creada** | ✅ Nueva Venta Registrada | Usuario que creó | POST `/ventas/` |
| **Venta Validada** | 📋 Venta Pendiente de Autorización | Todos los Managers | POST `/ventas/{id}/validar` |
| **Venta Autorizada** | ✅ Venta Autorizada | Vendedor | POST `/ventas/{id}/autorizar` |
| **Venta Rechazada/Anulada** | ⚠️ Venta Rechazada | Vendedor | POST `/ventas/{id}/anular` |

#### Ejemplo de Flujo de Venta

```mermaid
graph LR
    A[Vendedor crea venta] --> B[Notificación: Venta Creada]
    B --> C[Manager valida]
    C --> D[Notificación: Pendiente Autorización]
    D --> E[Manager autoriza]
    E --> F[Notificación: Venta Autorizada]
```

**Notificaciones generadas:**
1. **Usuario vendedor**: "✅ Nueva Venta Registrada: 202510000001"
2. **Managers**: "📋 Venta Pendiente de Autorización: 202510000001"
3. **Usuario vendedor**: "✅ Venta Autorizada: 202510000001"

---

### 🛒 PEDIDOS ONLINE

| Evento | Notificación | Destinatario | Trigger |
|--------|--------------|--------------|---------|
| **Pedido Confirmado** | ✅ Pedido Confirmado | Cliente (opcional) | POST `/pedidos/{id}/confirmar` |
| **Pedido Recibido** | 🛒 Nuevo Pedido Online | Todos los Managers | POST `/pedidos/{id}/confirmar` |
| **En Preparación** | 📦 Pedido en Preparación | Cliente (opcional) | POST `/pedidos/{id}/cambiar-estado` |
| **Listo** | ✅ Pedido Listo | Cliente (opcional) | POST `/pedidos/{id}/cambiar-estado` |
| **Entregado** | ✅ Pedido Entregado | Cliente (opcional) | POST `/pedidos/{id}/cambiar-estado` |
| **Cancelado** | ❌ Pedido Cancelado | Cliente (opcional) | POST `/pedidos/{id}/cancelar` |

#### Ejemplo de Flujo de Pedido

```mermaid
graph LR
    A[Cliente hace pedido] --> B[Admin confirma]
    B --> C1[Notif: Pedido Confirmado - Cliente]
    B --> C2[Notif: Nuevo Pedido - Managers]
    C2 --> D[Admin cambia a En Preparación]
    D --> E[Notif: En Preparación - Cliente]
    E --> F[Admin marca Listo]
    F --> G[Notif: Pedido Listo - Cliente]
    G --> H[Admin marca Entregado]
    H --> I[Notif: Entregado - Cliente]
```

---

### 📊 STOCK

| Evento | Notificación | Destinatario | Trigger |
|--------|--------------|--------------|---------|
| **Stock Bajo** | 📊 Stock Bajo: Producto X | Todos los Managers | Monitoreo automático |
| **Stock Crítico** | ⚠️ Stock CRÍTICO: Producto X | Todos los Admins | Monitoreo automático |
| **Sin Stock** | ❌ Sin Stock: Producto X | Todos los Admins | Cuando stock = 0 |

#### Monitoreo Automático

El sistema revisa el stock automáticamente según los umbrales configurados por producto:

```python
# Ejemplo: Producto "Laptop HP"
umbral_minimo: 10    # Notifica a managers cuando stock <= 10
umbral_critico: 2    # Notifica a admins cuando stock <= 2
```

**Anti-spam**: No envía más de 1 notificación por producto cada 60 minutos.

---

## 🛠️ Servicio Centralizado de Notificaciones

### Ubicación

```
backend/app/services/notification_service.py
```

### Características

- ✅ **Métodos helper** para cada tipo de evento
- ✅ **Metadata** personalizada para cada notificación
- ✅ **Manejo de errores** sin interrumpir operaciones principales
- ✅ **Logging** detallado de todas las notificaciones
- ✅ **Función helper global** para uso desde cualquier parte

### Uso del Servicio

#### Opción 1: Usar NotificationService (Recomendado)

```python
from app.services.notification_service import NotificationService
from sqlalchemy.ext.asyncio import AsyncSession

# En tu endpoint
async def tu_endpoint(db: AsyncSession = Depends(get_database)):
    # ... tu lógica de negocio ...

    # Crear notificación
    try:
        notification_service = NotificationService(db)
        await notification_service.notify_venta_created(
            venta_id=venta.id,
            numero_venta=venta.numero_venta,
            cliente_nombre="Juan Pérez",
            total=1500.00,
            usuario_id=current_user.id
        )
    except Exception as e:
        # No fallar si la notificación falla
        logger.error(f"Error creando notificación: {e}")
```

#### Opción 2: Usar función helper global

```python
from app.services.notification_service import create_notification_helper

await create_notification_helper(
    db=session,
    tipo='success',
    titulo='Operación Exitosa',
    mensaje='La operación se completó correctamente',
    usuario_id=123
)
```

---

## 📚 Métodos Helper Disponibles

### Ventas

```python
# Nueva venta
await notification_service.notify_venta_created(
    venta_id, numero_venta, cliente_nombre, total, usuario_id
)

# Venta autorizada
await notification_service.notify_venta_autorizada(
    venta_id, numero_venta, autorizada_por, usuario_vendedor_id
)

# Venta rechazada
await notification_service.notify_venta_rechazada(
    venta_id, numero_venta, rechazada_por, motivo, usuario_vendedor_id
)

# Pendiente de autorización
await notification_service.notify_venta_pendiente_autorizacion(
    venta_id, numero_venta, vendedor_nombre, total
)
```

### Pedidos

```python
# Pedido recibido (online)
await notification_service.notify_pedido_recibido(
    pedido_id, numero_pedido, cliente_nombre, total
)

# Pedido confirmado
await notification_service.notify_pedido_confirmado(
    pedido_id, numero_pedido, cliente_email, cliente_id
)

# En preparación
await notification_service.notify_pedido_en_preparacion(
    pedido_id, numero_pedido, cliente_id
)

# Listo para recoger
await notification_service.notify_pedido_listo(
    pedido_id, numero_pedido, cliente_id
)

# Entregado
await notification_service.notify_pedido_entregado(
    pedido_id, numero_pedido, cliente_id
)

# Cancelado
await notification_service.notify_pedido_cancelado(
    pedido_id, numero_pedido, motivo, cliente_id
)
```

### Stock

```python
# Stock bajo
await notification_service.notify_stock_bajo(
    producto_id, producto_nombre, stock_actual, umbral_minimo
)

# Stock crítico
await notification_service.notify_stock_critico(
    producto_id, producto_nombre, stock_actual, umbral_critico
)

# Sin stock
await notification_service.notify_producto_sin_stock(
    producto_id, producto_nombre
)
```

### Sistema

```python
# Error del sistema
await notification_service.notify_error_sistema(
    titulo="Error en Proceso X",
    descripcion="Descripción del error",
    detalles={"modulo": "ventas", "error_code": "VNT-001"}
)

# Información general
await notification_service.notify_info_general(
    titulo="Mantenimiento Programado",
    mensaje="El sistema estará en mantenimiento mañana",
    rol=RolNotificacion.ADMIN,
    metadata={"fecha": "2025-10-21"}
)
```

---

## 🔧 Cómo Agregar Notificaciones a Nuevos Eventos

### Paso 1: Importar el Servicio

```python
from app.services.notification_service import NotificationService
from app.core.database import get_database
from sqlalchemy.ext.asyncio import AsyncSession
```

### Paso 2: Agregar Dependencia

```python
@router.post("/tu-endpoint")
async def tu_endpoint(
    db: AsyncSession = Depends(get_database),
    current_user: User = Depends(get_current_user)
):
    # Tu lógica aquí
```

### Paso 3: Crear Notificación

```python
# Después de tu lógica principal
try:
    notification_service = NotificationService(db)

    # Opción A: Usar método helper existente
    await notification_service.notify_venta_created(...)

    # Opción B: Crear notificación custom
    await notification_service.create_notification(
        tipo=TipoNotificacion.SUCCESS,
        titulo="Título de tu notificación",
        mensaje="Mensaje detallado",
        usuario_id=current_user.id,  # o None
        rol=RolNotificacion.ADMIN,    # o None
        metadata={"info_extra": "valor"}
    )
except Exception as e:
    # IMPORTANTE: No fallar la operación principal
    logger.error(f"Error creando notificación: {e}")
```

### Paso 4: (Opcional) Agregar Método Helper

Si tu notificación se usará frecuentemente, agrégala a `notification_service.py`:

```python
async def notify_tu_evento(
    self,
    param1: int,
    param2: str,
    usuario_id: int
) -> Notificacion:
    """Descripción de tu evento"""
    return await self.create_notification(
        tipo=TipoNotificacion.INFO,
        titulo=f"Tu Evento: {param2}",
        mensaje=f"Descripción del evento con {param1}",
        usuario_id=usuario_id,
        metadata={
            "param1": param1,
            "param2": param2,
            "tipo_evento": "tu_evento"
        }
    )
```

---

## 📊 Endpoints Modificados con Notificaciones

### Ventas (`/ventas/`)
- ✅ `POST /` - Crear venta
- ✅ `POST /{id}/validar` - Validar venta
- ✅ `POST /{id}/autorizar` - Autorizar venta
- ✅ `POST /{id}/anular` - Anular venta

### Pedidos (`/pedidos/`)
- ✅ `POST /{id}/confirmar` - Confirmar pedido
- ✅ `POST /{id}/cambiar-estado` - Cambiar estado de pedido

### Stock (Automático)
- ✅ Monitoreo de stock bajo/crítico
- ✅ Ejecutar con: `POST /umbrales-stock/ejecutar-monitoreo`

---

## 🧪 Ejemplos Prácticos

### Ejemplo 1: Probar Notificaciones de Ventas

```bash
# 1. Crear una venta (requiere autenticación)
curl -X POST http://localhost:8000/ventas/ \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "cliente_id": 1,
    "vendedor_id": 2,
    "sucursal_id": 1,
    "caja_id": 1,
    "tipo_venta": "CONTADO"
  }'

# El vendedor recibe: "✅ Nueva Venta Registrada: 202510000001"

# 2. Validar la venta
curl -X POST http://localhost:8000/ventas/1/validar \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "validar_stock": true,
    "procesar_inventario": false
  }'

# Managers reciben: "📋 Venta Pendiente de Autorización: 202510000001"

# 3. Autorizar la venta
curl -X POST http://localhost:8000/ventas/1/autorizar \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "procesar_caja": true
  }'

# Vendedor recibe: "✅ Venta Autorizada: 202510000001"
```

### Ejemplo 2: Probar Notificaciones de Pedidos

```bash
# 1. Confirmar un pedido online
curl -X POST http://localhost:8000/pedidos/1/confirmar \
  -H "Authorization: Bearer TU_TOKEN" \
  -d 'usuario_id=1'

# Managers reciben: "🛒 Nuevo Pedido Online: PED-20251020-001"
# Cliente recibe: "✅ Pedido Confirmado: PED-20251020-001"

# 2. Cambiar a En Preparación
curl -X POST http://localhost:8000/pedidos/1/cambiar-estado \
  -H "Authorization: Bearer TU_TOKEN" \
  -d 'nuevo_estado=EN_PREPARACION&usuario_id=1'

# Cliente recibe: "📦 Pedido en Preparación: PED-20251020-001"

# 3. Marcar como Listo
curl -X POST http://localhost:8000/pedidos/1/cambiar-estado \
  -H "Authorization: Bearer TU_TOKEN" \
  -d 'nuevo_estado=LISTO&usuario_id=1'

# Cliente recibe: "✅ Pedido Listo: PED-20251020-001"
```

### Ejemplo 3: Probar Notificaciones de Stock

```bash
# 1. Configurar umbral para un producto
curl -X POST http://localhost:8000/umbrales-stock/ \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "producto_id": 1,
    "umbral_minimo": 10,
    "umbral_critico": 2,
    "notificar_al_llegar": true,
    "activo": true
  }'

# 2. Reducir el stock del producto manualmente (o vía venta)
# ...

# 3. Ejecutar monitoreo
curl -X POST http://localhost:8000/umbrales-stock/ejecutar-monitoreo \
  -H "Authorization: Bearer TU_TOKEN"

# Si stock <= 10: Managers reciben "📊 Stock Bajo: Laptop HP"
# Si stock <= 2: Admins reciben "⚠️ Stock CRÍTICO: Laptop HP"
```

---

## 🔐 Permisos y Destinatarios

| Tipo de Notificación | Rol Destinatario | Usuario Específico |
|----------------------|------------------|--------------------|
| Venta Creada | - | ✅ Usuario que creó |
| Venta Pendiente Autorización | ✅ Managers | - |
| Venta Autorizada | - | ✅ Vendedor |
| Venta Rechazada | - | ✅ Vendedor |
| Pedido Online Recibido | ✅ Managers | - |
| Pedido Confirmado | - | ✅ Cliente (opcional) |
| Stock Bajo | ✅ Managers | - |
| Stock Crítico | ✅ Admins | - |
| Error de Sistema | ✅ Admins | - |

---

## 🚀 Próximas Integraciones Recomendadas

### Pendientes (No implementadas aún)

- [ ] **Compras**: Notificaciones cuando se crea/valida/autoriza una compra
- [ ] **Transacciones**: Notificaciones de movimientos de caja importantes
- [ ] **Clientes**: Notificaciones de cumpleaños, promociones
- [ ] **Reportes**: Notificaciones cuando un reporte está listo
- [ ] **Usuarios**: Notificaciones de inicio de sesión sospechoso
- [ ] **Sistema**: Notificaciones de mantenimiento programado

### Mejoras Futuras

- [ ] **WebSocket**: Notificaciones en tiempo real sin polling
- [ ] **Email**: Enviar emails para notificaciones importantes
- [ ] **SMS**: Enviar SMS para alertas críticas
- [ ] **Push Notifications**: Notificaciones del navegador
- [ ] **Plantillas**: Sistema de plantillas para notificaciones
- [ ] **Configuración**: UI para configurar qué notificaciones recibir

---

## ✅ Checklist de Implementación

- [x] Servicio centralizado creado
- [x] Notificaciones integradas en ventas
- [x] Notificaciones integradas en pedidos
- [x] Notificaciones integradas en stock
- [x] Monitoreo automático de stock funcional
- [x] Manejo de errores sin interrumpir operaciones
- [x] Logging de notificaciones
- [x] Metadata personalizada por evento
- [x] Sistema anti-spam (cooldown)
- [x] Documentación completa
- [ ] Notificaciones en compras (opcional)
- [ ] Interfaz frontend para configurar umbrales
- [ ] Tests unitarios del servicio

---

## 📝 Notas Técnicas

- **Transaccional**: Las notificaciones se crean en la misma transacción que el evento
- **No bloquean**: Si falla una notificación, no falla la operación principal
- **Async**: Todo el sistema es asíncrono
- **Type-safe**: Métodos tipados con parámetros específicos
- **Logging**: Todas las notificaciones se registran en logs
- **Metadata**: Cada notificación puede tener información adicional en JSON

---

## 🆘 Troubleshooting

### No se crean notificaciones

1. Verificar logs del backend: `docker compose logs backend --tail=50`
2. Buscar errores relacionados: `docker compose logs backend | grep -i "notificaci"`
3. Verificar que el endpoint se ejecutó correctamente
4. Verificar que el usuario/rol destinatario exista

### Las notificaciones no aparecen en el frontend

1. Verificar polling activo (consola del navegador)
2. Verificar autenticación (token válido)
3. Hacer hard refresh del navegador (`Ctrl + Shift + R`)
4. Revisar consola por errores de API

### Demasiadas notificaciones de stock

1. Ajustar cooldown en monitoreo: `run_stock_monitor(session, cooldown_minutes=120)`
2. Desactivar umbrales que no necesites
3. Ajustar umbrales para que sean más apropiados

---

¡El sistema de notificaciones integradas está listo y funcionando! 🎉
