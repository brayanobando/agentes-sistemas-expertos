-- Habilitar pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Tabla principal de papers académicos
CREATE TABLE IF NOT EXISTS papers (
    id                SERIAL PRIMARY KEY,
    titulo            VARCHAR(500) NOT NULL,
    autores           TEXT[],
    resumen           TEXT,
    anio              INTEGER,
    doi               VARCHAR(200),
    url               VARCHAR(500),
    url_pdf           VARCHAR(500),
    fuente            VARCHAR(100),        -- ArXiv, SemanticScholar, OpenAlex
    tema              VARCHAR(200),        -- tema de búsqueda que lo encontró
    categorias        TEXT[],
    citas             INTEGER DEFAULT 0,
    journal           VARCHAR(300),
    fecha_publicacion DATE,
    fecha_scraped     TIMESTAMP DEFAULT NOW(),
    embedding         vector(384)
);

-- Tabla de temas de búsqueda configurables
CREATE TABLE IF NOT EXISTS temas_busqueda (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(200) NOT NULL,
    query       VARCHAR(300) NOT NULL,     -- término de búsqueda real
    activo      BOOLEAN DEFAULT TRUE,
    fecha_alta  TIMESTAMP DEFAULT NOW()
);

-- Tabla de historial de scraping
CREATE TABLE IF NOT EXISTS historial_scraping (
    id               SERIAL PRIMARY KEY,
    fuente           VARCHAR(100),
    tema             VARCHAR(200),
    fecha_ejecucion  TIMESTAMP DEFAULT NOW(),
    papers_encontrados INTEGER DEFAULT 0,
    papers_nuevos      INTEGER DEFAULT 0,
    estado           VARCHAR(50) DEFAULT 'exitoso',
    mensaje          TEXT
);

-- Índice vectorial para búsqueda semántica
CREATE INDEX IF NOT EXISTS idx_papers_embedding
    ON papers USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Índices de búsqueda
CREATE INDEX IF NOT EXISTS idx_papers_tema  ON papers(tema);
CREATE INDEX IF NOT EXISTS idx_papers_anio  ON papers(anio DESC);
CREATE INDEX IF NOT EXISTS idx_papers_fuente ON papers(fuente);
CREATE INDEX IF NOT EXISTS idx_papers_doi   ON papers(doi);

-- Temas iniciales predefinidos
INSERT INTO temas_busqueda (nombre, query) VALUES
    ('Inteligencia Artificial',  'artificial intelligence machine learning'),
    ('Sistemas Expertos',        'expert systems knowledge representation'),
    ('Ciencia de Datos',         'data science big data analytics')
ON CONFLICT DO NOTHING;

-- Vista de papers recientes con info clave
CREATE OR REPLACE VIEW v_papers_recientes AS
SELECT
    id, titulo, autores, anio, doi, url, url_pdf,
    fuente, tema, categorias, citas, journal,
    LEFT(resumen, 300) AS resumen_corto,
    fecha_scraped
FROM papers
ORDER BY fecha_scraped DESC;
