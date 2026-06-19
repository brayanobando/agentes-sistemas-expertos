-- ══════════════════════════════════════════════════════════
--  MIGRACIÓN: Nuevos lenguajes Agente 5
--  Ejecutar en DBeaver → github_db (puerto 5441)
--  Seleccionar todo (Ctrl+A) y ejecutar (Alt+X)
-- ══════════════════════════════════════════════════════════

INSERT INTO lenguajes_rastreo (lenguaje) VALUES
    ('Ruby'),
    ('C#'),
    ('Dart'),
    ('Shell'),
    ('Scala'),
    ('R'),
    ('Vue'),
    ('Elixir'),
    ('Lua'),
    ('Zig')
ON CONFLICT (lenguaje) DO NOTHING;

-- Verificar todos los lenguajes activos:
SELECT id, lenguaje, activo FROM lenguajes_rastreo ORDER BY id;
