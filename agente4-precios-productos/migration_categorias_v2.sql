-- ══════════════════════════════════════════════════════════
--  MIGRACIÓN v2: Reemplazar todas las categorías
--  Ejecutar en DBeaver → precios_db (puerto 5440)
--  Seleccionar todo (Ctrl+A) → ejecutar (Alt+X)
-- ══════════════════════════════════════════════════════════

-- 1. Borrar todas las categorías anteriores
DELETE FROM categorias_busqueda;

-- 2. Insertar las nuevas con queries cortos y simples
INSERT INTO categorias_busqueda (nombre, query) VALUES
    -- Computadores
    ('Laptops y Computadores', 'laptop'),
    ('Laptops y Computadores', 'portatil'),
    ('Laptops y Computadores', 'computador'),
    -- Celulares y tablets
    ('Celulares',              'celular'),
    ('Celulares',              'smartphone'),
    ('Tablets',                'tablet'),
    ('Tablets',                'ipad'),
    -- Audio
    ('Audífonos',              'audifonos'),
    ('Audífonos',              'auriculares'),
    ('Parlantes',              'parlante'),
    ('Parlantes',              'bocina'),
    -- Pantallas
    ('Televisores',            'televisor'),
    ('Televisores',            'pantalla'),
    ('Monitores',              'monitor'),
    -- Consolas y videojuegos
    ('Consolas',               'playstation'),
    ('Consolas',               'xbox'),
    ('Consolas',               'nintendo'),
    ('Videojuegos',            'videojuego'),
    -- Accesorios tech
    ('Teclados y Mouse',       'teclado'),
    ('Teclados y Mouse',       'mouse'),
    ('Smartwatches',           'smartwatch'),
    ('Cámaras',                'camara'),
    ('Impresoras',             'impresora'),
    -- Electrodomésticos grandes
    ('Neveras',                'nevera'),
    ('Lavadoras',              'lavadora'),
    ('Aires Acondicionados',   'aire acondicionado'),
    -- Electrodomésticos pequeños
    ('Electrodomésticos',      'licuadora'),
    ('Electrodomésticos',      'microondas'),
    ('Electrodomésticos',      'freidora'),
    ('Electrodomésticos',      'cafetera');

-- 3. Verificar el resultado
SELECT id, nombre, query FROM categorias_busqueda ORDER BY nombre, query;
