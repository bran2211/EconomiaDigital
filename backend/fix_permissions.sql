-- Script para asignar permisos de configuración al usuario admin
-- Ejecutar este script en la base de datos de producción

-- ============================================
-- PASO 1: Verificar el usuario y su rol
-- ============================================
SELECT
    u.id,
    u.username,
    u.email,
    u.role,
    u.role_id,
    r.name as role_name
FROM users u
LEFT JOIN roles r ON u.role_id = r.id
WHERE u.id = 1;

-- ============================================
-- PASO 2: Verificar si el rol existe
-- ============================================
SELECT * FROM roles;

-- ============================================
-- PASO 3: Crear el rol "Admin" si no existe
-- ============================================
INSERT INTO roles (name, description, permissions, created_at, updated_at)
SELECT 'Admin', 'Administrador del sistema con acceso completo', '{"admin": true}', NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM roles WHERE name = 'Admin'
);

-- ============================================
-- PASO 4: Asignar el role_id al usuario
-- ============================================
UPDATE users
SET role_id = (SELECT id FROM roles WHERE name = 'Admin' LIMIT 1),
    role = 'admin'
WHERE id = 1 AND role_id IS NULL;

-- ============================================
-- PASO 5: Crear permisos si no existen
-- ============================================

-- Permiso: configuracion.update
INSERT INTO permissions (name, display_name, description, resource, action, is_active, category, created_at, updated_at)
SELECT 'configuracion.update', 'Actualizar Configuración', 'Permite actualizar la configuración del sistema', 'configuracion', 'update', 1, 'administracion', NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM permissions WHERE name = 'configuracion.update'
);

-- Permiso: admin.access
INSERT INTO permissions (name, display_name, description, resource, action, is_active, category, created_at, updated_at)
SELECT 'admin.access', 'Acceso de Administrador', 'Acceso completo al panel de administración', 'admin', 'access', 1, 'administracion', NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM permissions WHERE name = 'admin.access'
);

-- ============================================
-- PASO 6: Asignar permisos al rol Admin
-- ============================================

-- Asignar configuracion.update
INSERT INTO role_permissions (role_id, permission_id, created_at)
SELECT
    (SELECT id FROM roles WHERE name = 'Admin' LIMIT 1),
    (SELECT id FROM permissions WHERE name = 'configuracion.update' LIMIT 1),
    NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM role_permissions rp
    WHERE rp.role_id = (SELECT id FROM roles WHERE name = 'Admin' LIMIT 1)
    AND rp.permission_id = (SELECT id FROM permissions WHERE name = 'configuracion.update' LIMIT 1)
);

-- Asignar admin.access
INSERT INTO role_permissions (role_id, permission_id, created_at)
SELECT
    (SELECT id FROM roles WHERE name = 'Admin' LIMIT 1),
    (SELECT id FROM permissions WHERE name = 'admin.access' LIMIT 1),
    NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM role_permissions rp
    WHERE rp.role_id = (SELECT id FROM roles WHERE name = 'Admin' LIMIT 1)
    AND rp.permission_id = (SELECT id FROM permissions WHERE name = 'admin.access' LIMIT 1)
);

-- ============================================
-- PASO 7: Verificar que los permisos se asignaron correctamente
-- ============================================
SELECT
    u.id,
    u.username,
    u.email,
    u.role,
    r.name as role_name,
    p.name as permission_name,
    p.display_name as permission_display
FROM users u
LEFT JOIN roles r ON u.role_id = r.id
LEFT JOIN role_permissions rp ON r.id = rp.role_id
LEFT JOIN permissions p ON rp.permission_id = p.id
WHERE u.id = 1;

-- ============================================
-- RESULTADO ESPERADO:
-- ============================================
-- El usuario debería tener:
-- - role_id asignado al rol "Admin"
-- - Permisos: configuracion.update y admin.access
