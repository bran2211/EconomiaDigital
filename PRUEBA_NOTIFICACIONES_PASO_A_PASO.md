# 🧪 Prueba de Notificaciones - Paso a Paso

## ✅ Preparación Completada
- ✅ Backend funcionando (http://localhost:8000)
- ✅ Frontend funcionando (http://localhost:4321)
- ✅ Sistema de notificaciones instalado

## 🎯 Objetivo
Configurar un umbral de stock y recibir una notificación automática.

---

## 📋 Opción 1: Desde la Interfaz Web (RECOMENDADO)

### Paso 1: Ir a la página de umbrales
1. Abre http://localhost:4321/panel/umbrales-stock
2. Verás la lista de productos con sus stocks

### Paso 2: Configurar umbral para TELEFONO A13
1. Busca el producto **TELEFONO A13** (tiene 15 unidades)
2. Haz clic en **"Configurar Umbral"**
3. En el modal que aparece:
   - **Umbral Mínimo**: 20
   - **Umbral Crítico**: 5
   - **Notificar al llegar**: ✅ (activado)
   - **Activo**: ✅ (activado)
4. Click en **"Guardar"**

### Paso 3: Ejecutar monitoreo
1. En la parte superior de la página, haz clic en el botón **"⚡ Ejecutar Monitoreo"**
2. Verás un mensaje confirmando la ejecución

### Paso 4: Ver la notificación
1. Mira la **campanita 🔔** en el sidebar (al lado de tu nombre)
2. Deberías ver un **badge rojo con "1"**
3. Haz clic en la campanita
4. Verás la notificación:
   ```
   📊 Stock Bajo: TELEFONO A13

   El producto 'TELEFONO A13' tiene stock bajo.
   Stock actual: 15 unidades
   Umbral mínimo: 20 unidades
   Se recomienda reabastecer pronto.
   ```

---

## 📋 Opción 2: Desde la API (Con cURL)

### Paso 1: Obtener tu token
En la consola del navegador (F12 → Console):
```javascript
const token = document.cookie.split('access_token=')[1]?.split(';')[0];
console.log(token);
```

### Paso 2: Configurar umbral (reemplaza TU_TOKEN)
```bash
curl -X POST http://localhost:8000/umbrales-stock/ \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "producto_id": 4,
    "umbral_minimo": 20,
    "umbral_critico": 5,
    "notificar_al_llegar": true,
    "activo": true
  }'
```

### Paso 3: Ejecutar monitoreo
```bash
curl -X POST http://localhost:8000/umbrales-stock/ejecutar-monitoreo \
  -H "Authorization: Bearer TU_TOKEN"
```

Deberías ver algo como:
```json
{
  "productos_revisados": 1,
  "notificaciones_creadas": 1,
  "productos_stock_bajo": 1,
  "productos_stock_critico": 0
}
```

### Paso 4: Verificar notificación en la API
```bash
curl -X GET "http://localhost:8000/notificaciones/?solo_no_leidas=true" \
  -H "Authorization: Bearer TU_TOKEN"
```

---

## 🎨 ¿Qué tipos de notificaciones existen?

| Tipo | Emoji | Cuándo se genera | Destinatario |
|------|-------|------------------|--------------|
| **stock_bajo** | 📊 | Stock <= umbral_minimo | Managers |
| **stock_critico** | ⚠️ | Stock <= umbral_critico | Admins |
| **venta_creada** | ✅ | Nueva venta registrada | Vendedor |
| **venta_autorizada** | ✅ | Venta autorizada | Vendedor |
| **pedido_recibido** | 🛒 | Nuevo pedido online | Managers |

---

## 🔄 Pruebas Adicionales

### Probar notificación de stock CRÍTICO
1. Configura un producto con poco stock (ej: TELEFONO A13 con 15 unidades)
2. Establece:
   - Umbral mínimo: 20
   - Umbral crítico: 18 ← **El stock está por debajo**
3. Ejecuta monitoreo
4. Como eres admin, recibirás una notificación **⚠️ Stock CRÍTICO**

### Probar notificación de ventas
1. Crea una venta desde `/panel/ventas`
2. Recibirás notificación: **"✅ Nueva Venta Registrada"**
3. Si la venta requiere validación:
   - Los managers recibirán: **"📋 Venta Pendiente de Autorización"**
4. Cuando se autorice:
   - El vendedor recibirá: **"✅ Venta Autorizada"**

---

## ⚡ Sistema Anti-Spam

El sistema **NO enviará más de 1 notificación por producto cada 60 minutos**, para evitar spam.

Si ejecutas el monitoreo varias veces seguidas, solo creará la notificación la primera vez.

Para probar de nuevo:
1. Elimina la notificación existente
2. Espera 60 minutos, O
3. Actualiza el campo `ultima_notificacion` en la BD a NULL

---

## 🐛 Troubleshooting

### No aparece la notificación en la campanita
- ✅ Espera 30 segundos (polling automático)
- ✅ O haz clic en la campanita para forzar actualización
- ✅ Verifica que el monitoreo se ejecutó correctamente
- ✅ Revisa la consola del navegador por errores

### El monitoreo no crea notificaciones
- ✅ Verifica que el stock esté efectivamente por debajo del umbral
- ✅ Verifica que `activo: true` en el umbral
- ✅ Revisa que no se haya enviado una notificación en los últimos 60 minutos

### No veo el badge rojo en la campanita
- ✅ La notificación debe ser para tu rol (admin/manager)
- ✅ Recarga la página con Ctrl+Shift+R
- ✅ Verifica que la notificación esté marcada como `leida: false`

---

## 📊 Verificar en Base de Datos

```bash
# Ver notificaciones creadas
docker compose exec db mysql -uecommerce -p45218450 ecommerce_db -e "SELECT id, tipo, titulo, usuario_id, rol, leida FROM notificaciones ORDER BY id DESC LIMIT 5;"

# Ver umbrales configurados
docker compose exec db mysql -uecommerce -p45218450 ecommerce_db -e "SELECT * FROM producto_umbrales_stock;"
```

---

## 🎉 ¡Listo!

Ahora tienes un sistema completo de notificaciones funcionando. El sistema monitoreará automáticamente el stock y te alertará cuando sea necesario reabastecer productos.

### Próximos pasos opcionales:
- [ ] Configurar umbrales para todos tus productos
- [ ] Programar monitoreo automático con cron job
- [ ] Configurar notificaciones por email (futura mejora)
- [ ] Agregar WebSocket para notificaciones en tiempo real (futura mejora)
