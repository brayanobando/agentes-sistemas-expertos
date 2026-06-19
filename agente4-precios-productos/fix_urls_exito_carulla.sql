-- ══════════════════════════════════════════════════════════
--  FIX: Corregir URLs de Éxito y Carulla
--  Ejecutar en DBeaver → precios_db (puerto 5440)
--  Ctrl+A → Alt+X
-- ══════════════════════════════════════════════════════════

-- Ver una muestra de URLs actuales de Éxito y Carulla
SELECT tienda, url FROM productos
WHERE tienda IN ('Éxito', 'Carulla')
LIMIT 10;

-- Borrar productos de Éxito y Carulla para que se vuelvan a scrapear
-- con las URLs correctas en el próximo ciclo
DELETE FROM historial_precios
WHERE producto_id IN (
    SELECT id FROM productos WHERE tienda IN ('Éxito', 'Carulla')
);

DELETE FROM productos WHERE tienda IN ('Éxito', 'Carulla');

-- Verificar
SELECT tienda, COUNT(*) FROM productos GROUP BY tienda ORDER BY tienda;
