-- ══════════════════════════════════════════════════════════
--  AGENTE 5 — Tendencias GitHub
-- ══════════════════════════════════════════════════════════
CREATE EXTENSION IF NOT EXISTS vector;

-- Repositorios encontrados
CREATE TABLE IF NOT EXISTS repositorios (
    id                  SERIAL PRIMARY KEY,
    nombre              VARCHAR(300) NOT NULL,
    propietario         VARCHAR(200),
    nombre_completo     VARCHAR(500) UNIQUE NOT NULL,
    descripcion         TEXT,
    lenguaje            VARCHAR(100),
    topics              TEXT[],
    url                 VARCHAR(500),
    url_clone           VARCHAR(500),
    estrellas           INTEGER   DEFAULT 0,
    forks               INTEGER   DEFAULT 0,
    watchers            INTEGER   DEFAULT 0,
    issues_abiertos     INTEGER   DEFAULT 0,
    licencia            VARCHAR(100),
    es_fork             BOOLEAN   DEFAULT FALSE,
    fuente              VARCHAR(50),   -- 'search_api' | 'trending'
    embedding           vector(384),
    fecha_creacion_repo TIMESTAMP,
    fecha_actualizacion TIMESTAMP,
    fecha_scraped       TIMESTAMP DEFAULT NOW()
);

-- Historial de estrellas (snapshot por ciclo)
CREATE TABLE IF NOT EXISTS historial_estrellas (
    id            SERIAL PRIMARY KEY,
    repo_id       INTEGER REFERENCES repositorios(id) ON DELETE CASCADE,
    estrellas     INTEGER,
    forks         INTEGER,
    fecha_registro TIMESTAMP DEFAULT NOW()
);

-- Lenguajes / temas configurables a rastrear
CREATE TABLE IF NOT EXISTS lenguajes_rastreo (
    id       SERIAL PRIMARY KEY,
    lenguaje VARCHAR(100) NOT NULL UNIQUE,
    activo   BOOLEAN DEFAULT TRUE
);

-- Historial de ejecuciones
CREATE TABLE IF NOT EXISTS historial_scraping (
    id              SERIAL PRIMARY KEY,
    fecha_ejecucion TIMESTAMP DEFAULT NOW(),
    repos_nuevos    INTEGER   DEFAULT 0,
    repos_actualizados INTEGER DEFAULT 0,
    fuente          VARCHAR(100),
    duracion_seg    INTEGER,
    estado          VARCHAR(50) DEFAULT 'ok'
);

-- Índices
CREATE INDEX IF NOT EXISTS idx_repos_embedding  ON repositorios USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);
CREATE INDEX IF NOT EXISTS idx_repos_lenguaje   ON repositorios(lenguaje);
CREATE INDEX IF NOT EXISTS idx_repos_estrellas  ON repositorios(estrellas DESC);
CREATE INDEX IF NOT EXISTS idx_repos_fuente     ON repositorios(fuente);
CREATE INDEX IF NOT EXISTS idx_hist_repo        ON historial_estrellas(repo_id);

-- Lenguajes por defecto
INSERT INTO lenguajes_rastreo (lenguaje) VALUES
    ('Python'), ('JavaScript'), ('TypeScript'), ('Go'), ('Rust'),
    ('Java'), ('C++'), ('Kotlin'), ('Swift'), ('PHP')
ON CONFLICT DO NOTHING;
