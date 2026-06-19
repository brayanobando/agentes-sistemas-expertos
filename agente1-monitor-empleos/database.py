import psycopg2
import psycopg2.extras
from psycopg2.pool import SimpleConnectionPool
from datetime import datetime
from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

# Pool de conexiones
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

# ── Insertar oferta evitando duplicados ─────────────────────────────────────
def insertar_oferta(oferta: dict) -> bool:
    """Inserta una oferta nueva. Retorna True si fue insertada, False si ya existía."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Verificar duplicado por URL
            cur.execute("SELECT id FROM ofertas_empleo WHERE url_oferta = %s", (oferta.get("url_oferta"),))
            if cur.fetchone():
                # Actualizar fecha de scraping y marcar activa
                cur.execute(
                    "UPDATE ofertas_empleo SET fecha_scraped = NOW(), activa = TRUE WHERE url_oferta = %s",
                    (oferta.get("url_oferta"),)
                )
                conn.commit()
                return False

            embedding = oferta.get("embedding")
            cur.execute("""
                INSERT INTO ofertas_empleo
                    (titulo, empresa, ubicacion, modalidad, tipo_contrato,
                     tecnologias, descripcion, salario_min, salario_max,
                     moneda, url_oferta, fuente, fecha_publicacion, embedding)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                oferta.get("titulo", "Sin título")[:300],
                oferta.get("empresa", "Desconocida")[:200],
                oferta.get("ubicacion", "Remoto")[:200],
                oferta.get("modalidad", "remoto")[:50],
                oferta.get("tipo_contrato", "full-time")[:100],
                oferta.get("tecnologias", []),
                oferta.get("descripcion", ""),
                oferta.get("salario_min"),
                oferta.get("salario_max"),
                oferta.get("moneda", "USD")[:10],
                oferta.get("url_oferta", "")[:500],
                oferta.get("fuente", "")[:100],
                oferta.get("fecha_publicacion") or datetime.now(),
                str(embedding.tolist()) if embedding is not None else None,
            ))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] insertar_oferta: {e}")
        return False
    finally:
        release_connection(conn)

# ── Búsqueda semántica con pgvector ─────────────────────────────────────────
def buscar_semantico(embedding, top_k: int = 10) -> list:
    """Busca las ofertas más similares usando cosine similarity."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT id, titulo, empresa, ubicacion, modalidad, tecnologias,
                       salario_min, salario_max, moneda, url_oferta, fuente,
                       fecha_publicacion,
                       1 - (embedding <=> %s::vector) AS similitud
                FROM ofertas_empleo
                WHERE activa = TRUE AND embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, (str(embedding.tolist()), str(embedding.tolist()), top_k))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] buscar_semantico: {e}")
        return []
    finally:
        release_connection(conn)

# ── Obtener ofertas recientes ────────────────────────────────────────────────
def obtener_ofertas(limite: int = 50, offset: int = 0, fuente: str = None,
                    modalidad: str = None, tecnologia: str = None) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            filtros = ["activa = TRUE"]
            params  = []
            if fuente:
                filtros.append("fuente = %s"); params.append(fuente)
            if modalidad:
                filtros.append("modalidad = %s"); params.append(modalidad)
            if tecnologia:
                filtros.append("%s = ANY(tecnologias)"); params.append(tecnologia)

            where = " AND ".join(filtros)
            params += [limite, offset]
            cur.execute(f"""
                SELECT id, titulo, empresa, ubicacion, modalidad, tecnologias,
                       salario_min, salario_max, moneda, url_oferta, fuente,
                       fecha_publicacion, fecha_scraped
                FROM ofertas_empleo
                WHERE {where}
                ORDER BY fecha_scraped DESC
                LIMIT %s OFFSET %s
            """, params)
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_ofertas: {e}")
        return []
    finally:
        release_connection(conn)

# ── Estadísticas ─────────────────────────────────────────────────────────────
def obtener_estadisticas() -> dict:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS total FROM ofertas_empleo WHERE activa = TRUE")
            total = cur.fetchone()["total"]

            cur.execute("""
                SELECT fuente, COUNT(*) AS cantidad
                FROM ofertas_empleo WHERE activa = TRUE
                GROUP BY fuente ORDER BY cantidad DESC
            """)
            por_fuente = [dict(r) for r in cur.fetchall()]

            cur.execute("""
                SELECT unnest(tecnologias) AS tech, COUNT(*) AS cantidad
                FROM ofertas_empleo WHERE activa = TRUE
                GROUP BY tech ORDER BY cantidad DESC LIMIT 10
            """)
            top_techs = [dict(r) for r in cur.fetchall()]

            cur.execute("""
                SELECT fecha_ejecucion, fuente, ofertas_nuevas, estado
                FROM historial_scraping
                ORDER BY fecha_ejecucion DESC LIMIT 5
            """)
            historial = [dict(r) for r in cur.fetchall()]

            return {
                "total": total,
                "por_fuente": por_fuente,
                "top_tecnologias": top_techs,
                "historial_reciente": historial,
            }
    except Exception as e:
        print(f"[DB ERROR] obtener_estadisticas: {e}")
        return {"total": 0, "por_fuente": [], "top_tecnologias": [], "historial_reciente": []}
    finally:
        release_connection(conn)

# ── Registrar ejecución de scraping ─────────────────────────────────────────
def registrar_scraping(fuente: str, encontradas: int, nuevas: int,
                       estado: str = "exitoso", mensaje: str = ""):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO historial_scraping
                    (fuente, ofertas_encontradas, ofertas_nuevas, estado, mensaje)
                VALUES (%s, %s, %s, %s, %s)
            """, (fuente, encontradas, nuevas, estado, mensaje))
            conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] registrar_scraping: {e}")
    finally:
        release_connection(conn)
