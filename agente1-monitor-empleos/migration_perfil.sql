-- ══════════════════════════════════════════════════════════
--  MIGRACIÓN: Sistema de Usuarios y Perfiles
--  Ejecutar en empleos_db (DBeaver o psql)
-- ══════════════════════════════════════════════════════════

-- Tabla de cuentas de usuario
CREATE TABLE IF NOT EXISTS usuarios (
    id             SERIAL PRIMARY KEY,
    nombre         VARCHAR(200),
    apellido       VARCHAR(200),
    email          VARCHAR(200) UNIQUE NOT NULL,
    username       VARCHAR(100) UNIQUE,
    password_hash  VARCHAR(300),          -- NULL si usa Google
    google_id      VARCHAR(200) UNIQUE,   -- ID de Google OAuth
    foto_url       VARCHAR(500),
    activo         BOOLEAN DEFAULT TRUE,
    fecha_registro TIMESTAMP DEFAULT NOW()
);

-- Perfil personal extendido
CREATE TABLE IF NOT EXISTS perfil_personal (
    id                   SERIAL PRIMARY KEY,
    usuario_id           INTEGER UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE,
    telefono             VARCHAR(50),
    ubicacion            VARCHAR(300),
    ciudad               VARCHAR(100),
    pais                 VARCHAR(100) DEFAULT 'Colombia',
    linkedin             VARCHAR(300),
    github               VARCHAR(300),
    portfolio            VARCHAR(300),
    sobre_mi             TEXT,
    disponibilidad       VARCHAR(100) DEFAULT 'Inmediata',
    modalidad_preferida  VARCHAR(50)  DEFAULT 'remoto',
    salario_esperado_min INTEGER,
    salario_esperado_max INTEGER,
    moneda               VARCHAR(10)  DEFAULT 'USD',
    habilidades          TEXT[],              -- skills adicionales libres
    idiomas              TEXT[],
    embedding            vector(384),         -- vector del perfil para matching
    ultima_actualizacion TIMESTAMP DEFAULT NOW()
);

-- Estudios / Formación académica
CREATE TABLE IF NOT EXISTS estudios (
    id          SERIAL PRIMARY KEY,
    usuario_id  INTEGER REFERENCES usuarios(id) ON DELETE CASCADE,
    titulo      VARCHAR(300) NOT NULL,       -- "Ingeniería en Sistemas"
    institucion VARCHAR(300),
    area        VARCHAR(200),               -- "Ciencias de la Computación"
    nivel       VARCHAR(100),               -- bachiller/técnico/tecnólogo/pregrado/especialización/maestría/doctorado
    anio_inicio INTEGER,
    anio_fin    INTEGER,
    en_curso    BOOLEAN DEFAULT FALSE,
    descripcion TEXT,
    fecha_alta  TIMESTAMP DEFAULT NOW()
);

-- Experiencia laboral
CREATE TABLE IF NOT EXISTS experiencia_laboral (
    id             SERIAL PRIMARY KEY,
    usuario_id     INTEGER REFERENCES usuarios(id) ON DELETE CASCADE,
    cargo          VARCHAR(300) NOT NULL,
    empresa        VARCHAR(300),
    descripcion    TEXT,
    tecnologias    TEXT[],
    mes_inicio     INTEGER,
    anio_inicio    INTEGER,
    mes_fin        INTEGER,
    anio_fin       INTEGER,
    trabajo_actual BOOLEAN DEFAULT FALSE,
    modalidad      VARCHAR(50) DEFAULT 'presencial',
    fecha_alta     TIMESTAMP DEFAULT NOW()
);

-- Índice vectorial para matching de perfiles con ofertas
CREATE INDEX IF NOT EXISTS idx_perfil_embedding
    ON perfil_personal USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 50);

-- Índices de búsqueda
CREATE INDEX IF NOT EXISTS idx_usuarios_email    ON usuarios(email);
CREATE INDEX IF NOT EXISTS idx_estudios_usuario  ON estudios(usuario_id);
CREATE INDEX IF NOT EXISTS idx_exp_usuario       ON experiencia_laboral(usuario_id);
