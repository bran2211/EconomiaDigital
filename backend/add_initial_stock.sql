-- Script para agregar stock inicial a los productos existentes
-- Esto resuelve el problema de que todos los productos aparecen como "agotados"

-- Agregar stock para cada producto en ambas sucursales
-- Sucursal 1 (Matriz): 50 unidades
-- Sucursal 2 (Norte): 30 unidades

INSERT INTO producto_stock (producto_id, branch_id, cantidad, created_at, updated_at)
SELECT
    p.id as producto_id,
    1 as branch_id,
    50 as cantidad,
    NOW() as created_at,
    NOW() as updated_at
FROM productos p
WHERE p.is_status = 1
  AND NOT EXISTS (
    SELECT 1 FROM producto_stock ps
    WHERE ps.producto_id = p.id AND ps.branch_id = 1
  );

INSERT INTO producto_stock (producto_id, branch_id, cantidad, created_at, updated_at)
SELECT
    p.id as producto_id,
    2 as branch_id,
    30 as cantidad,
    NOW() as created_at,
    NOW() as updated_at
FROM productos p
WHERE p.is_status = 1
  AND NOT EXISTS (
    SELECT 1 FROM producto_stock ps
    WHERE ps.producto_id = p.id AND ps.branch_id = 2
  );

-- Verificar resultados
SELECT
    p.id,
    p.nombre,
    p.is_status,
    COALESCE(SUM(ps.cantidad), 0) as stock_total
FROM productos p
LEFT JOIN producto_stock ps ON p.id = ps.producto_id
WHERE p.is_status = 1
GROUP BY p.id, p.nombre, p.is_status
ORDER BY p.id;
