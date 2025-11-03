-- =====================================================
-- SCRIPT DE DIAGNÓSTICO DE STOCK
-- =====================================================
-- Este script ayuda a identificar inconsistencias en el stock

-- 1. VERIFICAR STOCK GENERAL DE TODOS LOS PRODUCTOS
-- Compara el saldo en la tabla productos vs la suma de producto_stock
SELECT
    p.id,
    p.codigo,
    p.nombre,
    p.saldo as stock_tabla_productos,
    COALESCE((SELECT SUM(ps.cantidad) FROM producto_stock ps WHERE ps.producto_id = p.id), 0) as suma_producto_stock,
    p.saldo - COALESCE((SELECT SUM(ps.cantidad) FROM producto_stock ps WHERE ps.producto_id = p.id), 0) as diferencia,
    CASE
        WHEN p.saldo = COALESCE((SELECT SUM(ps.cantidad) FROM producto_stock ps WHERE ps.producto_id = p.id), 0)
        THEN '✓ OK'
        ELSE '✗ INCONSISTENCIA'
    END as estado
FROM productos p
WHERE p.saldo > 0 OR EXISTS (SELECT 1 FROM producto_stock ps WHERE ps.producto_id = p.id)
ORDER BY diferencia DESC;

-- 2. VER DETALLE POR SUCURSAL DE PRODUCTOS CON INCONSISTENCIAS
SELECT
    p.id as producto_id,
    p.nombre as producto,
    b.id as sucursal_id,
    b.name as sucursal,
    ps.cantidad as stock_sucursal,
    ps.created_at as fecha_creacion,
    ps.updated_at as fecha_actualizacion
FROM producto_stock ps
INNER JOIN productos p ON p.id = ps.producto_id
LEFT JOIN branches b ON b.id = ps.branch_id
WHERE p.id IN (
    -- Productos con diferencias
    SELECT p2.id
    FROM productos p2
    WHERE p2.saldo != COALESCE((SELECT SUM(ps2.cantidad) FROM producto_stock ps2 WHERE ps2.producto_id = p2.id), 0)
)
ORDER BY p.id, b.id;

-- 3. VERIFICAR SI HAY REGISTROS DUPLICADOS EN PRODUCTO_STOCK
-- (mismo producto en la misma sucursal más de una vez)
SELECT
    producto_id,
    branch_id,
    COUNT(*) as registros,
    GROUP_CONCAT(id) as ids,
    SUM(cantidad) as cantidad_total
FROM producto_stock
GROUP BY producto_id, branch_id
HAVING COUNT(*) > 1
ORDER BY COUNT(*) DESC;

-- 4. VER ÚLTIMOS MOVIMIENTOS DE STOCK DE PRODUCTOS CON PROBLEMAS
SELECT
    ms.id,
    ms.producto_id,
    p.nombre as producto,
    ms.branch_id,
    b.name as sucursal,
    ms.tipo_movimiento,
    ms.cantidad,
    ms.cantidad_anterior,
    ms.cantidad_nueva,
    ms.referencia,
    ms.created_at
FROM movimientos_stock ms
INNER JOIN productos p ON p.id = ms.producto_id
LEFT JOIN branches b ON b.id = ms.branch_id
WHERE ms.producto_id IN (
    -- Productos con diferencias
    SELECT p2.id
    FROM productos p2
    WHERE p2.saldo != COALESCE((SELECT SUM(ps2.cantidad) FROM producto_stock ps2 WHERE ps2.producto_id = p2.id), 0)
)
ORDER BY ms.producto_id, ms.created_at DESC;

-- 5. VER MOVIMIENTOS DE INVENTARIO (KARDEX) DE PRODUCTOS CON PROBLEMAS
SELECT
    mi.id,
    mi.producto_id,
    p.nombre as producto,
    mi.fecha,
    mi.tipo,
    mi.doc_tipo,
    mi.doc_ref,
    mi.cantidad_in,
    mi.cantidad_out,
    mi.costo_unitario,
    mi.saldo_anterior,
    mi.saldo_nuevo,
    mi.bodega_destino_id,
    mi.created_at
FROM movimientos_inventario mi
INNER JOIN productos p ON p.id = mi.producto_id
WHERE mi.producto_id IN (
    -- Productos con diferencias
    SELECT p2.id
    FROM productos p2
    WHERE p2.saldo != COALESCE((SELECT SUM(ps2.cantidad) FROM producto_stock ps2 WHERE ps2.producto_id = p2.id), 0)
)
ORDER BY mi.producto_id, mi.created_at DESC;

-- 6. VERIFICAR COMPRAS Y SU PROCESAMIENTO DE INVENTARIO
SELECT
    c.id,
    c.numero_compra,
    c.estado,
    c.procesado_inventario,
    c.fecha_compra,
    dc.producto_id,
    p.nombre as producto,
    dc.cantidad,
    dc.costo_unitario,
    c.created_at
FROM compras c
INNER JOIN detalle_compras dc ON dc.compra_id = c.id
INNER JOIN productos p ON p.id = dc.producto_id
WHERE c.estado IN ('validado', 'autorizado', 'recibido', 'cerrado')
  AND dc.producto_id IN (
    -- Productos con diferencias
    SELECT p2.id
    FROM productos p2
    WHERE p2.saldo != COALESCE((SELECT SUM(ps2.cantidad) FROM producto_stock ps2 WHERE ps2.producto_id = p2.id), 0)
  )
ORDER BY c.created_at DESC;

-- 7. CONTAR TOTAL DE INCONSISTENCIAS
SELECT
    COUNT(*) as productos_con_inconsistencias,
    SUM(ABS(diferencia)) as total_unidades_diferencia
FROM (
    SELECT
        p.id,
        p.saldo - COALESCE((SELECT SUM(ps.cantidad) FROM producto_stock ps WHERE ps.producto_id = p.id), 0) as diferencia
    FROM productos p
    WHERE p.saldo != COALESCE((SELECT SUM(ps.cantidad) FROM producto_stock ps WHERE ps.producto_id = p.id), 0)
) as inconsistencias;

-- 8. VER UN PRODUCTO ESPECÍFICO (cambiar el ID según necesites)
-- Ejemplo: producto con ID 4 (el que mencionaste)
SELECT '=== INFORMACIÓN PRODUCTO ID 4 ===' as seccion;

SELECT
    p.id,
    p.codigo,
    p.nombre,
    p.saldo as stock_en_productos,
    (SELECT SUM(ps.cantidad) FROM producto_stock ps WHERE ps.producto_id = 4) as suma_producto_stock,
    (SELECT COUNT(*) FROM producto_stock ps WHERE ps.producto_id = 4) as num_registros_sucursales
FROM productos p
WHERE p.id = 4;

SELECT '=== STOCK POR SUCURSAL ===' as seccion;
SELECT
    ps.id,
    ps.producto_id,
    ps.branch_id,
    b.name as sucursal,
    ps.cantidad,
    ps.created_at,
    ps.updated_at
FROM producto_stock ps
LEFT JOIN branches b ON b.id = ps.branch_id
WHERE ps.producto_id = 4;

SELECT '=== ÚLTIMOS 10 MOVIMIENTOS DE STOCK ===' as seccion;
SELECT
    ms.id,
    ms.tipo_movimiento,
    ms.cantidad,
    ms.cantidad_anterior,
    ms.cantidad_nueva,
    ms.referencia,
    ms.motivo,
    ms.created_at
FROM movimientos_stock ms
WHERE ms.producto_id = 4
ORDER BY ms.created_at DESC
LIMIT 10;

SELECT '=== ÚLTIMOS 10 MOVIMIENTOS DE INVENTARIO (KARDEX) ===' as seccion;
SELECT
    mi.id,
    mi.tipo,
    mi.doc_tipo,
    mi.doc_ref,
    mi.cantidad_in,
    mi.cantidad_out,
    mi.costo_unitario,
    mi.saldo_anterior,
    mi.saldo_nuevo,
    mi.created_at
FROM movimientos_inventario mi
WHERE mi.producto_id = 4
ORDER BY mi.created_at DESC
LIMIT 10;

SELECT '=== COMPRAS DEL PRODUCTO ===' as seccion;
SELECT
    c.id,
    c.numero_compra,
    c.estado,
    c.procesado_inventario,
    dc.cantidad,
    dc.costo_unitario,
    c.fecha_compra,
    c.created_at
FROM compras c
INNER JOIN detalle_compras dc ON dc.compra_id = c.id
WHERE dc.producto_id = 4
ORDER BY c.created_at DESC;
