# 🧪 Guía para Probar el Sistema de Notificaciones

## 📋 Estado Actual

✅ **Sistema instalado y funcionando**
⚠️ **Sin notificaciones**: Es normal, el sistema está vacío (recién instalado)

Para ver notificaciones, necesitas:
1. **Crear notificaciones manualmente** (prueba rápida), O
2. **Configurar umbrales de stock** y ejecutar el monitoreo automático

---

## 🚀 Opción 1: Crear Notificación de Prueba (Manual)

**Requisito**: Debes ser usuario **admin**

### Paso 1: Obtener tu Token de Autenticación

1. Abre la consola del navegador (`F12` → Console)
2. Ejecuta este código:
   ```javascript
   const token = document.cookie
     .split('; ')
     .find(row => row.startsWith('access_token='))
     ?.split('=')[1];
   console.log('Tu token:', token);
   ```
3. Copia el token que aparece

### Paso 2: Crear Notificación Manual

Abre una terminal y ejecuta (reemplaza `TU_TOKEN_AQUI` con el token copiado):

```bash
# Notificación para ti (usuario específico)
curl -X POST http://localhost:8000/notificaciones/ \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -H "Content-Type: application/json" \
  -d '{
    "tipo": "info",
    "titulo": "¡Bienvenido al Sistema de Notificaciones!",
    "mensaje": "Esta es una notificación de prueba. El sistema funciona correctamente.",
    "usuario_id": null,
    "rol": "admin"
  }'
```

**O para crear una notificación urgente:**

```bash
curl -X POST http://localhost:8000/notificaciones/ \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -H "Content-Type: application/json" \
  -d '{
    "tipo": "warning",
    "titulo": "⚠️ Notificación de Prueba",
    "mensaje": "Esta es una alerta de prueba para verificar que todo funciona.",
    "usuario_id": null,
    "rol": "admin"
  }'
```

### Paso 3: Ver la Notificación

1. **Espera máximo 30 segundos** (el sistema actualiza cada 30s)
2. **O haz clic en la campanita** 🔔 para forzar actualización
3. Deberías ver:
   - Badge rojo con "1" (o más)
   - Al abrir el dropdown: la notificación que creaste

---

## 🎯 Opción 2: Notificaciones Automáticas de Stock

### Paso 1: Verificar Productos en tu BD

Primero, verifica qué productos tienes. En la consola del navegador:

```javascript
// Ver tus productos
fetch('http://localhost:8000/productos/?limit=10', {
  headers: {
    'Authorization': `Bearer ${document.cookie.split('access_token=')[1]?.split(';')[0]}`
  }
})
.then(r => r.json())
.then(data => {
  console.table(data.productos.map(p => ({
    id: p.id,
    nombre: p.nombre,
    stock: p.stock_actual
  })));
});
```

Anota el `id` de un producto que quieras monitorear.

### Paso 2: Configurar Umbral de Stock

Reemplaza `PRODUCTO_ID` con el ID del producto y `TU_TOKEN` con tu token:

```bash
# Ejemplo: Alertar cuando stock <= 10 (bajo) o <= 2 (crítico)
curl -X POST http://localhost:8000/umbrales-stock/ \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "producto_id": PRODUCTO_ID,
    "umbral_minimo": 10,
    "umbral_critico": 2,
    "notificar_al_llegar": true,
    "activo": true
  }'
```

**Ejemplo con valores reales:**
```bash
curl -X POST http://localhost:8000/umbrales-stock/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhb..." \
  -H "Content-Type: application/json" \
  -d '{
    "producto_id": 1,
    "umbral_minimo": 10,
    "umbral_critico": 2,
    "notificar_al_llegar": true,
    "activo": true
  }'
```

### Paso 3: Ejecutar Monitoreo Manual

```bash
curl -X POST http://localhost:8000/umbrales-stock/ejecutar-monitoreo \
  -H "Authorization: Bearer TU_TOKEN"
```

Esto revisará todos los productos con umbrales configurados y creará notificaciones si el stock está bajo.

### Paso 4: Ver Resultados

El monitoreo devolverá algo como:

```json
{
  "productos_revisados": 1,
  "notificaciones_creadas": 1,
  "productos_stock_bajo": 1,
  "productos_stock_critico": 0
}
```

Si `notificaciones_creadas > 0`, deberías ver la notificación en tu campanita.

---

## 🔔 Tipos de Notificaciones que Genera el Sistema

| Tipo | Cuándo se Genera | A Quién |
|------|------------------|---------|
| **stock_bajo** 📊 | Cuando stock <= umbral_minimo | Managers |
| **stock_critico** ⚠️ | Cuando stock <= umbral_critico | Admins |

### Ejemplo de Notificación Automática

Si tienes un producto "Laptop HP" con:
- Stock actual: **3 unidades**
- Umbral mínimo: **10**
- Umbral crítico: **2**

Al ejecutar el monitoreo, se crea:

```
🔔 Título: "📊 Stock Bajo: Laptop HP"
📝 Mensaje: "El producto 'Laptop HP' tiene stock bajo.
            Stock actual: 3 unidades
            Umbral mínimo: 10 unidades
            Se recomienda reabastecer pronto."
👥 Destinatario: Todos los usuarios con rol "manager"
```

---

## 🧪 Ejemplo Completo - Prueba Rápida

### Script Todo en Uno

Copia este script en la terminal (cambia `TU_TOKEN` por tu token):

```bash
TOKEN="TU_TOKEN_AQUI"

echo "1. Creando notificación de prueba..."
curl -X POST http://localhost:8000/notificaciones/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tipo": "success",
    "titulo": "✅ Sistema de Notificaciones Activo",
    "mensaje": "¡El sistema está funcionando perfectamente! Puedes recibir notificaciones en tiempo real.",
    "usuario_id": null,
    "rol": "admin"
  }'

echo -e "\n\n2. Esperando 2 segundos..."
sleep 2

echo "3. Verificando notificaciones no leídas..."
curl -X GET "http://localhost:8000/notificaciones/count" \
  -H "Authorization: Bearer $TOKEN"

echo -e "\n\nAhora haz clic en la campanita 🔔 para ver tu notificación!"
```

---

## 📊 Monitoreo Automático (Opcional - Futuro)

Para que el sistema revise el stock automáticamente cada cierto tiempo, puedes configurar un **cron job** o **scheduler**.

### Opción 1: Cron Job en Linux/Mac

Edita el crontab:
```bash
crontab -e
```

Agrega esta línea para ejecutar cada hora:
```cron
0 * * * * curl -X POST http://localhost:8000/umbrales-stock/ejecutar-monitoreo -H "Authorization: Bearer TU_TOKEN_ADMIN"
```

### Opción 2: Task Scheduler en Windows

1. Abre "Programador de Tareas"
2. Crear tarea básica
3. Acción: "Iniciar un programa"
4. Programa: `curl`
5. Argumentos: `-X POST http://localhost:8000/umbrales-stock/ejecutar-monitoreo -H "Authorization: Bearer TU_TOKEN"`
6. Repetir cada: 1 hora

---

## ✅ Checklist de Prueba

- [ ] Sistema funcionando (campanita visible, sin errores en consola)
- [ ] Token de autenticación obtenido
- [ ] Notificación manual creada exitosamente
- [ ] Notificación visible en el dropdown
- [ ] Badge muestra el número correcto
- [ ] Puedes marcar como leída
- [ ] Puedes eliminar notificación
- [ ] (Opcional) Umbral de stock configurado
- [ ] (Opcional) Monitoreo ejecutado y notificación generada

---

## 🆘 Troubleshooting

### "No puedo crear notificaciones"
- ✅ Verifica que eres **admin** (solo admins pueden crear manualmente)
- ✅ Verifica que el token no haya expirado (si es muy viejo, cierra sesión y vuelve a iniciar)

### "El monitoreo no crea notificaciones"
- ✅ Verifica que el producto tenga stock <= umbral configurado
- ✅ Verifica que `activo: true` en el umbral
- ✅ Espera 60 minutos entre notificaciones del mismo producto (cooldown anti-spam)

### "La notificación no aparece"
- ✅ Espera 30 segundos (polling automático)
- ✅ O haz clic en la campanita para forzar actualización
- ✅ Verifica la consola del navegador por errores

---

## 📝 Notas Importantes

1. **Cooldown**: El sistema no enviará más de 1 notificación por producto cada 60 minutos (evita spam)
2. **Roles**:
   - Stock bajo → Managers
   - Stock crítico → Admins
3. **Polling**: El badge se actualiza automáticamente cada 30 segundos
4. **Persistencia**: Las notificaciones se guardan en la BD (sobreviven reinicios)

¡Listo! Ahora tienes todo lo necesario para probar el sistema de notificaciones. 🎉
