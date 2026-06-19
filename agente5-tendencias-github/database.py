"""
Operaciones de base de datos — Agente 5 Tendencias GitHub.
"""
import psycopg2
import psycopg2.extras
from psycopg2 import pool
from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

_pool = None

def init_pool():
    global _pool
    if _pool is None:
        _pool = pool.ThreadedConnectionPool(
            minconn=2, maxconn=10,
            host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
            user=DB_USER, password=DB_PASSWORD
        )

def get_connection():
    init_pool()
    return _pool.getconn()

def release_connection(conn):
    _pool.putconn(conn)


def insertar_o_actualizar_repo(data: dict, embedding) -> tuple[int, bool]:
    """Inserta repo nuevo o actualiza estrellas si ya existe. Retorna (id, es_nuevo)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            nombre_completo = data.get("nombre_completo", "")
            cur.execute("SELECT id, estrellas FROM repositorios WHERE nombre_completo = %s",
                        (nombre_completo,))
            row = cur.fetchone()

            if row:
                repo_id = row[0]
                es_nuevo = False
                cur.execute("""
                    UPDATE repositorios SET
                        estrellas=%s, forks=%s, watchers=%s,
                        issues_abiertos=%s, fecha_actualizacion=%s,
                        embedding=COALESCE(embedding, %s)
                    WHERE id=%s
                """, (data.get("estrellas", 0), data.get("forks", 0),
                      data.get("watchers", 0), data.get("issues_abiertos", 0),
                      data.get("fecha_actualizacion"),
                      str(embedding.tolist()) if embedding is not None else None,
                      repo_id))
            else:
                emb_str = str(embedding.tolist()) if embedding is not None else None
                cur.execute("""
                    INSERT INTO repositorios
                        (nombre, propietario, nombre_completo, descripcion,
                         lenguaje, topics, url, url_clone,
                         estrellas, forks, watchers, issues_abiertos,
                         licencia, es_fork, fuente, embedding,
                         fecha_creacion_repo, fecha_actualizacion)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    RETURNING id
                """, (
                    data.get("nombre", "")[:300],
                    data.get("propietario", ""),
                    nombre_completo[:500],
                    data.get("descripcion"),
                    data.get("lenguaje"),
                    data.get("topics", []),
                    data.get("url"),
                    data.get("url_clone"),
                    data.get("estrellas", 0),
                    data.get("forks", 0),
                    data.get("watchers", 0),
                    data.get("issues_abiertos", 0),
                    data.get("licencia"),
                    data.get("es_fork", False),
                    data.get("fuente", "search_api"),
                    emb_str,
                    data.get("fecha_creacion_repo"),
                    data.get("fecha_actualizacion"),
                ))
                repo_id = cur.fetchone()[0]
                es_nuevo = True

            # Guardar snapshot de estrellas
            cur.execute("""
                INSERT INTO historial_estrellas (repo_id, estrellas, forks)
                VALUES (%s, %s, %s)
            """, (repo_id, data.get("estrellas", 0), data.get("forks", 0)))

            conn.commit()
            return repo_id, es_nuevo

    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] insertar_o_actualizar_repo: {e}")
        return None, False
    finally:
        release_connection(conn)


def obtener_repos(limite=30, offset=0, lenguaje=None, fuente=None,
                  orden="estrellas") -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            conds, params = [], []
            if lenguaje:
                conds.append("lenguaje = %s")
                params.append(lenguaje)
            if fuente:
                conds.append("fuente = %s")
                params.append(fuente)
            where = ("WHERE " + " AND ".join(conds)) if conds else ""
            order = "estrellas DESC" if orden == "estrellas" else "fecha_scraped DESC"
            cur.execute(f"""
                SELECT id, nombre, propietario, nombre_completo, descripcion,
                       lenguaje, topics, url, estrellas, forks, watchers,
                       licencia, es_fork, fuente, fecha_creacion_repo,
                       fecha_actualizacion, fecha_scraped
                FROM repositorios
                {where}
                ORDER BY {order}
                LIMIT %s OFFSET %s
            """, params + [limite, offset])
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_repos: {e}")
        return []
    finally:
        release_connection(conn)


def buscar_semantico(embedding, top_k=20) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            emb_str = str(embedding.tolist())
            cur.execute("""
                SELECT id, nombre, propietario, nombre_completo, descripcion,
                       lenguaje, topics, url, estrellas, forks, fuente,
                       fecha_scraped,
                       ROUND((1 - (embedding <=> %s::vector))::numeric * 100, 1) AS similitud
                FROM repositorios
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, (emb_str, emb_str, top_k))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] buscar_semantico: {e}")
        return []
    finally:
        release_connection(conn)


def obtener_estadisticas() -> dict:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS total FROM repositorios")
            total = cur.fetchone()["total"]

            cur.execute("""
                SELECT lenguaje, COUNT(*) AS cantidad, SUM(estrellas) AS total_estrellas
                FROM repositorios WHERE lenguaje IS NOT NULL
                GROUP BY lenguaje ORDER BY total_estrellas DESC NULLS LAST LIMIT 12
            """)
            por_lenguaje = [dict(r) for r in cur.fetchall()]

            cur.execute("SELECT SUM(estrellas) AS total FROM repositorios")
            total_estrellas = cur.fetchone()["total"] or 0

            cur.execute("""
                SELECT fecha_ejecucion, repos_nuevos, repos_actualizados,
                       fuente, duracion_seg, estado
                FROM historial_scraping
                ORDER BY fecha_ejecucion DESC LIMIT 8
            """)
            historial = [dict(r) for r in cur.fetchall()]

            return {
                "total_repos":     total,
                "total_estrellas": int(total_estrellas),
                "por_lenguaje":    por_lenguaje,
                "historial_reciente": historial,
            }
    except Exception as e:
        print(f"[DB ERROR] obtener_estadisticas: {e}")
        return {}
    finally:
        release_connection(conn)


def obtener_lenguajes() -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT lenguaje FROM lenguajes_rastreo WHERE activo=TRUE ORDER BY lenguaje")
            return [r["lenguaje"] for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_lenguajes: {e}")
        return []
    finally:
        release_connection(conn)


def registrar_scraping(nuevos, actualizados, fuente, duracion, estado="ok"):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO historial_scraping
                    (repos_nuevos, repos_actualizados, fuente, duracion_seg, estado)
                VALUES (%s,%s,%s,%s,%s)
            """, (nuevos, actualizados, fuente, duracion, estado))
            conn.commit()
    except Exception:
        conn.rollback()
    finally:
        release_connection(conn)
