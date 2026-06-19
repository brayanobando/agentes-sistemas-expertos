-- Habilitar la extensión pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Tabla principal de ofertas de empleo
CREATE TABLE IF NOT EXISTS ofertas_empleo (
    id SERIAL PRIMARY KEY,
    titulo VARCHAR(300) NOT NULL,
    empresa VARCHAR(200),
    ubicacion VARCHAR(200),
    modalidad VARCHAR(50),         -- remoto, presencial, híbrido
    tipo_contrato VARCHAR(100),    -- full-time, part-time, freelance
    tecnologias TEXT[],            -- array de tecnologías requeridas
    descripcion TEXT,
    salario_min INTEGER,
    salario_max INTEGER,
    moneda VARCHAR(10) DEFAULT 'USD',
    url_oferta VARCHAR(500),
    fuente VARCHAR(100),           -- RemoteOK, WeWorkRemotely, etc.
    fecha_publicacion TIMESTAMP,
    fecha_scraped TIMESTAMP DEFAULT NOW(),
    activa BOOLEAN DEFAULT TRUE,
    embedding vector(384)          -- vector semántico del título+descripción
);

-- Tabla de búsquedas guardadas del usuario
CREATE TABLE IF NOT EXISTS busquedas_guardadas (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(200),
    query_texto TEXT,
    embedding vector(384),
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

-- Tabla de historial de scraping
CREATE TABLE IF NOT EXISTS historial_scraping (
    id SERIAL PRIMARY KEY,
    fuente VARCHAR(100),
    fecha_ejecucion TIMESTAMP DEFAULT NOW(),
    ofertas_encontradas INTEGER DEFAULT 0,
    ofertas_nuevas INTEGER DEFAULT 0,
    estado VARCHAR(50) DEFAULT 'exitoso',
    mensaje TEXT
);

-- Índice para búsqueda vectorial (cosine similarity)
CREATE INDEX IF NOT EXISTS idx_ofertas_embedding
    ON ofertas_empleo USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Índice para búsquedas por tecnología
CREATE INDEX IF NOT EXISTS idx_tecnologias ON ofertas_empleo USING GIN(tecnologias);

-- Índice por fecha de publicación
CREATE INDEX IF NOT EXISTS idx_fecha_pub ON ofertas_empleo(fecha_publicacion DESC);

-- Índice por fuente
CREATE INDEX IF NOT EXISTS idx_fuente ON ofertas_empleo(fuente);

-- Vista resumida para la web
CREATE OR REPLACE VIEW v_ofertas_recientes AS
SELECT
    id,
    titulo,
    empresa,
    ubicacion,
    modalidad,
    tecnologias,
    salario_min,
    salario_max,
    moneda,
    url_oferta,
    fuente,
    fecha_publicacion,
    fecha_scraped
FROM ofertas_empleo
WHERE activa = TRUE
ORDER BY fecha_scraped DESC;
