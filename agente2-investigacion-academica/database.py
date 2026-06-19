import psycopg2
import psycopg2.extras
from psycopg2.pool import SimpleConnectionPool
from datetime import datetime
from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

_pool = None

def get_pool():
    global _pool
    if _pool is None:
        _pool = SimpleConnectionPool(
            minconn=1, maxconn=10,
            host=DB_HOST, port=DB_PORT,
            dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
        )
    return _pool

def get_connection():
    return get_pool().getconn()

def release_connection(conn):
    get_pool().putconn(conn)

# ── Insertar paper evitando duplicados ───────────────────────────────────────
def insertar_paper(paper: dict) -> bool:
    """Inserta un paper nuevo. Retorna True si fue insertado, False si ya existía."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Deduplicar por DOI o URL
            doi = paper.get("doi")
            url = paper.get("url", "")
            if doi:
                cur.execute("SELECT id FROM papers WHERE doi = %s", (doi,))
            else:
                cur.execute("SELECT id FROM papers WHERE url = %s", (url,))

            if cur.fetchone():
                cur.execute(
                    "UPDATE papers SET fecha_scraped = NOW() WHERE doi = %s OR url = %s",
                    (doi, url)
                )
                conn.commit()
                return False

            embedding = paper.get("embedding")
            cur.execute("""
                INSERT INTO papers
                    (titulo, autores, resumen, anio, doi, url, url_pdf,
                     fuente, tema, categorias, citas, journal,
                     fecha_publicacion, embedding)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                paper.get("titulo", "Sin título")[:500],
                paper.get("autores", []),
                paper.get("resumen", ""),
                paper.get("anio"),
                paper.get("doi", "")[:200] if paper.get("doi") else None,
                url[:500],
                paper.get("url_pdf", "")[:500],
                paper.get("fuente", "")[:100],
                paper.get("tema", "")[:200],
                paper.get("categorias", []),
                paper.get("citas", 0) or 0,
                paper.get("journal", "")[:300],
                paper.get("fecha_publicacion"),
                str(embedding.tolist()) if embedding is not None else None,
            ))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] insertar_paper: {e}")
        return False
    finally:
        release_connection(conn)

# ── Búsqueda semántica ────────────────────────────────────────────────────────
def buscar_semantico(embedding, top_k: int = 15) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT id, titulo, autores, anio, doi, url, url_pdf,
                       fuente, tema, categorias, citas, journal,
                       LEFT(resumen, 400) AS resumen_corto,
                       1 - (embedding <=> %s::vector) AS similitud
                FROM papers
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, (str(embedding.tolist()), str(embedding.tolist()), top_k))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] buscar_semantico: {e}")
        return []
    finally:
        release_connection(conn)

# ── Obtener papers con filtros ────────────────────────────────────────────────
def obtener_papers(limite: int = 20, offset: int = 0,
                   tema: str = None, fuente: str = None,
                   anio: int = None, q: str = None) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            filtros = ["1=1"]
            params  = []
            if tema:
                filtros.append("tema = %s"); params.append(tema)
            if fuente:
                filtros.append("fuente = %s"); params.append(fuente)
            if anio:
                filtros.append("anio = %s"); params.append(anio)
            if q:
                filtros.append("(titulo ILIKE %s OR resumen ILIKE %s)")
                params += [f"%{q}%", f"%{q}%"]

            where = " AND ".join(filtros)
            params += [limite, offset]
            cur.execute(f"""
                SELECT id, titulo, autores, anio, doi, url, url_pdf,
                       fuente, tema, categorias, citas, journal,
                       LEFT(resumen, 350) AS resumen_corto,
                       fecha_scraped
                FROM papers
                WHERE {where}
                ORDER BY fecha_scraped DESC, citas DESC
                LIMIT %s OFFSET %s
            """, params)
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_papers: {e}")
        return []
    finally:
        release_connection(conn)

# ── Estadísticas ──────────────────────────────────────────────────────────────
def obtener_estadisticas() -> dict:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS total FROM papers")
            total = cur.fetchone()["total"]

            cur.execute("SELECT fuente, COUNT(*) AS n FROM papers GROUP BY fuente ORDER BY n DESC")
            por_fuente = [dict(r) for r in cur.fetchall()]

            cur.execute("SELECT tema, COUNT(*) AS n FROM papers GROUP BY tema ORDER BY n DESC")
            por_tema = [dict(r) for r in cur.fetchall()]

            cur.execute("SELECT anio, COUNT(*) AS n FROM papers WHERE anio IS NOT NULL GROUP BY anio ORDER BY anio DESC LIMIT 10")
            por_anio = [dict(r) for r in cur.fetchall()]

            cur.execute("""
                SELECT fecha_ejecucion, fuente, tema, papers_nuevos, estado
                FROM historial_scraping ORDER BY fecha_ejecucion DESC LIMIT 6
            """)
            historial = [dict(r) for r in cur.fetchall()]

            return {
                "total": total,
                "por_fuente": por_fuente,
                "por_tema": por_tema,
                "por_anio": por_anio,
                "historial": historial,
            }
    except Exception as e:
        print(f"[DB ERROR] obtener_estadisticas: {e}")
        return {"total": 0, "por_fuente": [], "por_tema": [], "por_anio": [], "historial": []}
    finally:
        release_connection(conn)

# ── Temas de búsqueda ─────────────────────────────────────────────────────────
def obtener_temas() -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM temas_busqueda WHERE activo = TRUE ORDER BY id")
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_temas: {e}")
        return []
    finally:
        release_connection(conn)

def agregar_tema(nombre: str, query: str) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO temas_busqueda (nombre, query) VALUES (%s, %s)",
                (nombre[:200], query[:300])
            )
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] agregar_tema: {e}")
        return False
    finally:
        release_connection(conn)

# ── Historial ─────────────────────────────────────────────────────────────────
def registrar_scraping(fuente: str, tema: str, encontrados: int,
                       nuevos: int, estado: str = "exitoso", mensaje: str = ""):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO historial_scraping
                    (fuente, tema, papers_encontrados, papers_nuevos, estado, mensaje)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (fuente, tema, encontrados, nuevos, estado, mensaje))
            conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] registrar_scraping: {e}")
    finally:
        release_connection(conn)
