-- Script para configurar permisos de devoluciones
-- Ejecutar este script para asegurar que los permisos existen y están asignados al rol ADMIN

-- 1. Crear permisos de devoluciones si no existen
INSERT IGNORE INTO permissions (name, description, module) VALUES
('devoluciones.read', 'Ver devoluciones', 'devoluciones'),
('devoluciones.create', 'Crear devoluciones', 'devoluciones'),
('devoluciones.update', 'Actualizar devoluciones', 'devoluciones'),
('devoluciones.delete', 'Eliminar devoluciones', 'devoluciones'),
('devoluciones.validate', 'Validar devoluciones', 'devoluciones'),
('devoluciones.authorize', 'Autorizar devoluciones', 'devoluciones'),
('devoluciones.approve', 'Aprobar devoluciones', 'devoluciones');

-- 2. Asignar todos los permisos de devoluciones al rol ADMIN
INSERT IGNORE INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
CROSS JOIN permissions p
WHERE r.name = 'ADMIN'
  AND p.name LIKE 'devoluciones.%';

-- 3. Verificar permisos creados
SELECT 'Permisos de devoluciones creados:' as resultado;
SELECT id, name, description FROM permissions WHERE name LIKE 'devoluciones.%' ORDER BY name;

-- 4. Verificar asignación al rol ADMIN
SELECT 'Permisos de devoluciones asignados al rol ADMIN:' as resultado;
SELECT p.name, p.description
FROM permissions p
INNER JOIN role_permissions rp ON p.id = rp.permission_id
INNER JOIN roles r ON rp.role_id = r.id
WHERE r.name = 'ADMIN' AND p.name LIKE 'devoluciones.%'
ORDER BY p.name;
