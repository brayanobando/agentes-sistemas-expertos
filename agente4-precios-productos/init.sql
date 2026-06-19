-- ══════════════════════════════════════════════════════════
--  AGENTE 4 — Rastreador de Precios de Productos
-- ══════════════════════════════════════════════════════════
CREATE EXTENSION IF NOT EXISTS vector;

-- Productos únicos (deduplicados por URL)
CREATE TABLE IF NOT EXISTS productos (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(600) NOT NULL,
    descripcion     TEXT,
    categoria       VARCHAR(200),
    tienda          VARCHAR(100),
    url             VARCHAR(1000) UNIQUE NOT NULL,
    imagen_url      VARCHAR(1000),
    condicion       VARCHAR(50)  DEFAULT 'nuevo',
    embedding       vector(384),
    fecha_alta      TIMESTAMP    DEFAULT NOW()
);

-- Historial de precios (un registro por ciclo de scraping)
CREATE TABLE IF NOT EXISTS historial_precios (
    id               SERIAL PRIMARY KEY,
    producto_id      INTEGER REFERENCES productos(id) ON DELETE CASCADE,
    precio           NUMERIC(14,2),
    precio_original  NUMERIC(14,2),
    descuento_pct    INTEGER,
    disponible       BOOLEAN      DEFAULT TRUE,
    fecha_registro   TIMESTAMP    DEFAULT NOW()
);

-- Categorías/búsquedas configurables
CREATE TABLE IF NOT EXISTS categorias_busqueda (
    id       SERIAL PRIMARY KEY,
    nombre   VARCHAR(200) NOT NULL,
    query    VARCHAR(300) NOT NULL,
    activa   BOOLEAN DEFAULT TRUE
);

-- Historial de ejecuciones del agente
CREATE TABLE IF NOT EXISTS historial_scraping (
    id              SERIAL PRIMARY KEY,
    fecha_ejecucion TIMESTAMP DEFAULT NOW(),
    productos_nuevos INTEGER   DEFAULT 0,
    precios_actualizados INTEGER DEFAULT 0,
    fuente          VARCHAR(100),
    duracion_seg    INTEGER,
    estado          VARCHAR(50) DEFAULT 'ok'
);

-- Índices
CREATE INDEX IF NOT EXISTS idx_productos_embedding  ON productos USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);
CREATE INDEX IF NOT EXISTS idx_historial_producto   ON historial_precios(producto_id);
CREATE INDEX IF NOT EXISTS idx_historial_fecha      ON historial_precios(fecha_registro DESC);
CREATE INDEX IF NOT EXISTS idx_productos_tienda     ON productos(tienda);
CREATE INDEX IF NOT EXISTS idx_productos_categoria  ON productos(categoria);

-- Vista útil: precio actual de cada producto (último registro)
CREATE OR REPLACE VIEW v_productos_precio_actual AS
SELECT
    p.id,
    p.nombre,
    p.categoria,
    p.tienda,
    p.url,
    p.imagen_url,
    p.condicion,
    p.embedding,
    h.precio           AS precio_actual,
    h.precio_original,
    h.descuento_pct,
    h.disponible,
    h.fecha_registro   AS ultima_actualizacion,
    -- Precio anterior para detectar cambios
    LAG(h.precio) OVER (PARTITION BY p.id ORDER BY h.fecha_registro) AS precio_anterior
FROM productos p
LEFT JOIN LATERAL (
    SELECT * FROM historial_precios
    WHERE producto_id = p.id
    ORDER BY fecha_registro DESC
    LIMIT 1
) h ON TRUE;

-- Categorías de búsqueda por defecto
INSERT INTO categorias_busqueda (nombre, query) VALUES
    ('Laptops y Computadores', 'laptop gaming'),
    ('Celulares',              'celular samsung'),
    ('Tablets',                'tablet android'),
    ('Audífonos',              'audifonos bluetooth'),
    ('Televisores',            'televisor smart tv'),
    ('Consolas',               'playstation xbox nintendo')
ON CONFLICT DO NOTHING;
