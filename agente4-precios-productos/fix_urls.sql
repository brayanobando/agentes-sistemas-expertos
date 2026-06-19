-- ══════════════════════════════════════════════════════════
--  FIX: Corregir URLs malformadas en la BD
--  Ejecutar en DBeaver → precios_db (puerto 5440)
--  Ctrl+A → Alt+X
-- ══════════════════════════════════════════════════════════

-- 1. Eliminar URLs con doble barra (//)
UPDATE productos
SET url = regexp_replace(url, '([^:])//+', '\1/', 'g')
WHERE url LIKE '%//%' AND url NOT LIKE 'http://%' AND url NOT LIKE 'https://%';

-- 2. Eliminar URLs con /p/p al final
UPDATE productos
SET url = regexp_replace(url, '/p/p$', '/p')
WHERE url LIKE '%/p/p';

-- 3. Eliminar URLs con /p/p/ al final
UPDATE productos
SET url = regexp_replace(url, '/p/p/', '/p')
WHERE url LIKE '%/p/p/';

-- Verificar cuántos productos quedaron con URL válida
SELECT
    tienda,
    COUNT(*) AS total,
    COUNT(CASE WHEN url LIKE 'https://%' THEN 1 END) AS con_https
FROM productos
GROUP BY tienda
ORDER BY total DESC;
