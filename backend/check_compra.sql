-- Script SQL para verificar la última compra y sus movimientos en kardex
-- Ejecuta este script desde MySQL/MariaDB client

USE ecommerce_db;

SELECT '========================================' AS '';
SELECT 'ÚLTIMA COMPRA' AS '';
SELECT '========================================' AS '';

SELECT
    id AS 'ID',
    numero_compra AS 'Número',
    estado AS 'Estado',
    CASE WHEN procesado_inventario THEN 'SÍ' ELSE 'NO' END AS 'Procesado Inventario',
    CASE WHEN procesado_caja THEN 'SÍ' ELSE 'NO' END AS 'Procesado Caja',
    CONCAT('Q', FORMAT(total, 2)) AS 'Total',
    sucursal_id AS 'Sucursal',
    created_at AS 'Fecha Creación'
FROM compras
ORDER BY created_at DESC
LIMIT 1;

SET @ultimo_id = (SELECT id FROM compras ORDER BY created_at DESC LIMIT 1);
SET @ultimo_numero = (SELECT numero_compra FROM compras ORDER BY created_at DESC LIMIT 1);

SELECT '========================================' AS '';
SELECT 'DETALLES DE LA COMPRA' AS '';
SELECT '========================================' AS '';

SELECT
    dc.id AS 'Detalle ID',
    dc.producto_id AS 'Producto ID',
    p.nombre AS 'Producto',
    dc.cantidad AS 'Cantidad',
    CONCAT('Q', FORMAT(dc.costo_unitario, 2)) AS 'Costo Unitario',
    CONCAT('Q', FORMAT(dc.subtotal_item, 2)) AS 'Subtotal'
FROM detalle_compras dc
JOIN productos p ON p.id = dc.producto_id
WHERE dc.compra_id = @ultimo_id;

SELECT '========================================' AS '';
SELECT 'MOVIMIENTOS EN KARDEX (movimientos_inventario)' AS '';
SELECT '========================================' AS '';

SELECT
    id AS 'Movimiento ID',
    producto_id AS 'Producto ID',
    fecha AS 'Fecha',
    tipo AS 'Tipo',
    cantidad_in AS 'Entrada',
    cantidad_out AS 'Salida',
    CONCAT('Q', FORMAT(costo_unitario, 2)) AS 'Costo Unit.',
    saldo_anterior AS 'Saldo Ant.',
    saldo_nuevo AS 'Saldo Nuevo',
    bodega_destino_id AS 'Bodega Dest.'
FROM movimientos_inventario
WHERE doc_tipo = 'COMPRA' AND doc_ref = @ultimo_numero;

-- Verificar si hay movimientos
SET @count_kardex = (
    SELECT COUNT(*)
    FROM movimientos_inventario
    WHERE doc_tipo = 'COMPRA' AND doc_ref = @ultimo_numero
);

SELECT '========================================' AS '';
SELECT 'DIAGNÓSTICO' AS '';
SELECT '========================================' AS '';

SELECT
    CASE
        WHEN @count_kardex > 0 THEN '✓ HAY MOVIMIENTOS EN KARDEX'
        WHEN (SELECT procesado_inventario FROM compras WHERE id = @ultimo_id) = 0
            THEN '✗ NO HAY MOVIMIENTOS - La compra NO está procesada (procesado_inventario = FALSE)'
        ELSE '✗ NO HAY MOVIMIENTOS - La compra está procesada pero falta crear los movimientos'
    END AS 'Estado';

-- Mostrar solución si no hay movimientos
SELECT
    CASE
        WHEN @count_kardex = 0 AND (SELECT procesado_inventario FROM compras WHERE id = @ultimo_id) = 0
            THEN CONCAT('SOLUCIÓN: Al validar la compra, marca la opción "Procesar Inventario" O ejecuta: python3 reprocesar_compras_kardex.py --compra-id ', @ultimo_id)
        WHEN @count_kardex = 0
            THEN CONCAT('SOLUCIÓN: Ejecuta: python3 reprocesar_compras_kardex.py --compra-id ', @ultimo_id)
        ELSE 'Todo está correcto'
    END AS 'Recomendación';
