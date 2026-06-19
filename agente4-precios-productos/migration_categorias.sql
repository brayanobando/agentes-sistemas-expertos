-- ══════════════════════════════════════════════════════════
--  MIGRACIÓN: Nuevas categorías Agente 4
--  Ejecutar en DBeaver → precios_db
--  Seleccionar todo (Ctrl+A) y ejecutar (Alt+X)
-- ══════════════════════════════════════════════════════════

INSERT INTO categorias_busqueda (nombre, query) VALUES
    ('Monitores',                  'monitor gaming 24 pulgadas'),
    ('Smartwatches',               'smartwatch reloj inteligente'),
    ('Cámaras y Fotografía',       'camara fotografica digital'),
    ('Impresoras',                 'impresora multifuncional'),
    ('Parlantes Bluetooth',        'parlante bluetooth portatil'),
    ('Electrodomésticos Cocina',   'licuadora microondas freidora'),
    ('Neveras y Refrigeradores',   'nevera refrigerador combi'),
    ('Lavadoras',                  'lavadora ropa carga frontal')
ON CONFLICT DO NOTHING;

-- Verificar todas las categorías activas:
SELECT id, nombre, query, activa FROM categorias_busqueda ORDER BY id;
