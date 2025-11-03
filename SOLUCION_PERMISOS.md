# Solución al Error 403 en Actualización de Configuración

## 🔍 Diagnóstico

El error 403 ocurre porque tu usuario **NO tiene los permisos necesarios** en la base de datos.

El endpoint `PATCH /configuraciones/` requiere uno de estos permisos:
- `configuracion.update`
- `admin.access`

## ✅ Solución 1: Asignar Permisos (RECOMENDADO)

### Paso 1: Acceder a la Base de Datos

Necesitas ejecutar el script SQL `fix_permissions.sql` que creé en tu base de datos de producción.

#### Opciones para ejecutar el script:

**Opción A: phpMyAdmin / Adminer**
1. Accede a tu panel de base de datos (phpMyAdmin, Adminer, etc.)
2. Selecciona la base de datos `ecommerce_db`
3. Ve a la pestaña "SQL"
4. Copia y pega el contenido de `fix_permissions.sql`
5. Haz clic en "Ejecutar"

**Opción B: Línea de comandos (si tienes acceso SSH)**
```bash
mysql -u ecommerce -p ecommerce_db < fix_permissions.sql
```

**Opción C: Cliente MySQL (MySQL Workbench, DBeaver, etc.)**
1. Conecta a tu base de datos de producción
2. Abre el archivo `fix_permissions.sql`
3. Ejecuta el script

### Paso 2: Verificar

Después de ejecutar el script, ejecuta esta consulta para verificar:

```sql
SELECT
    u.id,
    u.username,
    u.email,
    u.role,
    r.name as role_name,
    p.name as permission_name
FROM users u
LEFT JOIN roles r ON u.role_id = r.id
LEFT JOIN role_permissions rp ON r.id = rp.role_id
LEFT JOIN permissions p ON rp.permission_id = p.id
WHERE u.id = 1;
```

Deberías ver que tienes los permisos `configuracion.update` y `admin.access`.

### Paso 3: Probar

1. **NO necesitas hacer logout/login** (el sistema verifica permisos en tiempo real)
2. Ve al módulo de Configuración
3. Modifica algo y guarda
4. ¡Debería funcionar! ✅

---

## 🔧 Solución 2: Remover Autenticación Temporalmente (NO RECOMENDADO PARA PRODUCCIÓN)

Si no puedes acceder a la base de datos, puedes **temporalmente** remover la autenticación del endpoint.

⚠️ **ADVERTENCIA**: Esto hará que CUALQUIER persona pueda modificar la configuración. Solo úsalo como última opción y remuévelo después.

### Modificación en el Backend:

Edita: `backend/app/presentation/api/configuraciones.py`

**ANTES:**
```python
@router.patch("/", response_model=ConfiguracionOut)
@require_permission("configuracion.update", "admin.access")
async def update_configuracion(
    data: ConfiguracionUpdate,
    current_user: User = Depends(get_current_user),
    use_cases: ConfiguracionUseCases = Depends(get_configuracion_use_cases)
):
```

**DESPUÉS (TEMPORAL):**
```python
@router.patch("/", response_model=ConfiguracionOut)
# @require_permission("configuracion.update", "admin.access")  # TEMPORALMENTE COMENTADO
async def update_configuracion(
    data: ConfiguracionUpdate,
    # current_user: User = Depends(get_current_user),  # TEMPORALMENTE COMENTADO
    use_cases: ConfiguracionUseCases = Depends(get_configuracion_use_cases)
):
```

Luego:
1. Haz commit y push de los cambios
2. Despliega el backend
3. Prueba la funcionalidad
4. **IMPORTANTE**: Después de asignar los permisos correctamente, REVIERTE este cambio

---

## 📊 ¿Por Qué Pasó Esto?

Tu usuario tiene `role = "admin"` pero **NO tiene `role_id`** asignado, o el rol no tiene los permisos configurados.

El sistema de permisos funciona así:
```
Usuario → role_id → Rol → role_permissions → Permisos
```

Si falta algún eslabón, no tienes permisos.

El script SQL que creé:
1. ✅ Crea el rol "Admin" si no existe
2. ✅ Asigna el `role_id` al usuario
3. ✅ Crea los permisos necesarios
4. ✅ Asocia los permisos al rol

---

## 🆘 ¿Necesitas Ayuda?

Si no sabes cómo acceder a tu base de datos de producción:
1. Contacta a tu proveedor de hosting
2. Busca en tu panel de control herramientas como "phpMyAdmin", "Adminer", o "Database Manager"
3. Si usas cPanel/Plesk, busca el ícono de MySQL

---

## ✅ Checklist

- [ ] Ejecuté el script `fix_permissions.sql` en la base de datos de producción
- [ ] Verifiqué que los permisos se asignaron correctamente
- [ ] Probé guardar la configuración
- [ ] ¡Funciona! 🎉

Si después de esto sigue sin funcionar, comparte:
1. El resultado de la consulta de verificación (Paso 2)
2. Los nuevos logs de error en el navegador
