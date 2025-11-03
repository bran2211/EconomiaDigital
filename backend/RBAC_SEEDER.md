# 🎭 Seeder RBAC - Roles y Permisos

Este documento explica cómo usar el seeder unificado de roles y permisos del sistema.

## 📋 Contenido

El seeder `seed_rbac.py` inicializa el sistema RBAC (Role-Based Access Control) con:

### Permisos (68 en total)

Organizados por categorías:

- **Administración** (16 permisos): admin.access, configuracion.*, sucursales.*, users.*, roles.*, permissions.*
- **Ventas** (21 permisos): ventas.*, devoluciones.*, clientes.*, cajas.*
- **Compras** (10 permisos): compras.*, proveedores.*
- **Inventario** (5 permisos): productos.*, inventario.manage
- **Reportes** (4 permisos): reportes.ventas, reportes.inventario, reportes.clientes, reportes.financieros

### Roles (5 en total)

1. **ADMIN** - Administrador
   - Acceso completo al sistema
   - Todos los permisos (*)

2. **GERENTE** - Gerente
   - Gestión operativa completa
   - Aprobar/validar operaciones
   - Sin acceso a gestión de usuarios

3. **VENDEDOR** - Vendedor
   - Operaciones básicas de ventas
   - Crear ventas y gestionar clientes
   - Solo lectura en productos

4. **COMPRADOR** - Comprador
   - Operaciones básicas de compras
   - Crear compras y gestionar proveedores
   - Solo lectura en productos

5. **ALMACENISTA** - Almacenista
   - Gestión completa de inventario
   - Control de stock y movimientos
   - Ver operaciones de compras y ventas

## 🚀 Uso

### Opción 1: Con Makefile (RECOMENDADO)

```bash
# Ejecutar solo el seeder de roles y permisos
make seed-rbac

# Ejecutar todos los seeders (incluye RBAC)
make seed
```

### Opción 2: Directamente con Python

```bash
# Usando Poetry
poetry run python seed_rbac.py

# O directamente si tienes el entorno activado
python seed_rbac.py
```

### Opción 3: Scripts individuales (legacy)

Si prefieres ejecutar los seeders por separado:

```bash
# 1. Primero los permisos
poetry run python seed_permissions.py

# 2. Luego los roles
poetry run python create_all_roles.py
```

## 🔄 Comportamiento

El seeder es **idempotente**, lo que significa que:

- ✅ Si un permiso ya existe, lo actualiza con la información más reciente
- ✅ Si un rol ya existe, actualiza su información y permisos
- ✅ No crea duplicados
- ✅ Puede ejecutarse múltiples veces sin problema

## 📊 Salida esperada

```
======================================================================
🌱 SEEDER RBAC - Sistema de Roles y Permisos CompraFácil
======================================================================

======================================================================
📊 PASO 1: SEEDING DE PERMISOS
======================================================================
Total de permisos a insertar: 68

✅ Permisos creados: 68
🔄 Permisos actualizados: 0
📊 Total: 68

======================================================================
🎭 PASO 2: SEEDING DE ROLES
======================================================================

✓ Se encontraron 68 permisos en la base de datos

📋 Procesando rol: ADMIN
   Nombre: Administrador
   Descripción: Acceso completo al sistema...
   ✅ Rol creado (ID: 1)
   → Asignando TODOS los permisos (wildcard)
   ✅ Se asignaron 68 permisos nuevos
   📊 Total de permisos: 68

[... continúa para cada rol ...]

======================================================================
✅ PROCESO COMPLETADO EXITOSAMENTE
======================================================================

📋 Resumen:
   • 68 permisos en el sistema
   • 5 roles configurados

🎉 El sistema RBAC ha sido inicializado correctamente
```

## 🔧 Resetear Base de Datos con RBAC

Para resetear completamente la base de datos incluyendo RBAC:

```bash
# Opción más limpia (RECOMENDADO)
make fresh

# O el reset completo
make reset
```

Estos comandos automáticamente ejecutarán el seeder RBAC.

## ⚠️ Notas Importantes

1. **Orden de ejecución**: El seeder RBAC debe ejecutarse **ANTES** del seeder de usuarios, ya que los usuarios necesitan roles existentes.

2. **Permisos del rol ADMIN**: El rol ADMIN recibe automáticamente **TODOS** los permisos existentes en la base de datos, incluyendo cualquier permiso personalizado que agregues en el futuro.

3. **Modificar permisos**:
   - Para agregar nuevos permisos, edita la lista `PERMISSIONS` en `seed_rbac.py`
   - Para modificar roles, edita el diccionario `ROLES_CONFIG`
   - Luego ejecuta `make seed-rbac` nuevamente

4. **Permisos personalizados**: Si agregas permisos personalizados manualmente en la base de datos, el rol ADMIN los obtendrá automáticamente.

## 📝 Estructura de Permisos

Los permisos siguen el formato: `{resource}.{action}`

Ejemplos:
- `ventas.create` - Crear ventas
- `productos.read` - Ver productos
- `users.delete` - Eliminar usuarios
- `admin.access` - Acceso al panel de administración

## 🔍 Verificar Permisos de un Usuario

Para verificar qué permisos tiene un usuario:

```bash
poetry run python check_user_role_permissions.py
```

## 📚 Archivos Relacionados

- `seed_rbac.py` - **Script principal unificado** (USAR ESTE)
- `seed_permissions.py` - Script legacy solo permisos
- `create_all_roles.py` - Script legacy solo roles
- `Makefile` - Comandos automatizados
- `check_user_role_permissions.py` - Verificar permisos de usuarios
- `assign_role_to_user.py` - Asignar roles a usuarios

## 🤝 Contribuir

Si necesitas agregar nuevos permisos o roles:

1. Edita `seed_rbac.py`
2. Agrega los permisos a la lista `PERMISSIONS`
3. Agrega/modifica roles en `ROLES_CONFIG`
4. Ejecuta `make seed-rbac`
5. Verifica con `check_user_role_permissions.py`

---

**Última actualización**: 2025-10-24
**Autor**: Sistema CompraFácil
