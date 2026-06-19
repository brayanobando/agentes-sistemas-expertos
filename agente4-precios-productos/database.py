"""
Operaciones de base de datos para el Agente 4 — Rastreador de Precios.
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

# ── Productos ────────────────────────────────────────────────────────────────

def insertar_o_actualizar_producto(nombre: str, descripcion: str, categoria: str,
                                    tienda: str, url: str, imagen_url: str,
                                    condicion: str, precio: float,
                                    precio_original: float, descuento_pct: int,
                                    embedding) -> tuple[int, bool]:
    """
    Inserta el producto si no existe (por URL).
    Siempre registra el precio actual en historial_precios.
    Retorna (producto_id, es_nuevo).
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Buscar si ya existe
            cur.execute("SELECT id FROM productos WHERE url = %s", (url,))
            row = cur.fetchone()

            if row:
                producto_id = row[0]
                es_nuevo = False
                # Actualizar embedding si no tiene
                cur.execute("""
                    UPDATE productos SET embedding = COALESCE(embedding, %s)
                    WHERE id = %s AND embedding IS NULL
                """, (str(embedding.tolist()), producto_id))
            else:
                emb_str = str(embedding.tolist()) if embedding is not None else None
                cur.execute("""
                    INSERT INTO productos (nombre, descripcion, categoria, tienda,
                                          url, imagen_url, condicion, embedding)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                    RETURNING id
                """, (nombre[:600], descripcion, categoria, tienda,
                      url, imagen_url, condicion, emb_str))
                producto_id = cur.fetchone()[0]
                es_nuevo = True

            # Registrar precio siempre
            cur.execute("""
                INSERT INTO historial_precios
                    (producto_id, precio, precio_original, descuento_pct, disponible)
                VALUES (%s, %s, %s, %s, TRUE)
            """, (producto_id, precio, precio_original, descuento_pct))

            conn.commit()
            return producto_id, es_nuevo

    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] insertar_o_actualizar_producto: {e}")
        return None, False
    finally:
        release_connection(conn)


def obtener_productos(limite=24, offset=0, tienda=None, categoria=None,
                      solo_ofertas=False) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            condiciones = []
            params = []

            if tienda:
                condiciones.append("p.tienda = %s")
                params.append(tienda)
            if categoria:
                condiciones.append("p.categoria = %s")
                params.append(categoria)
            if solo_ofertas:
                condiciones.append("h.descuento_pct > 0")

            where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""

            cur.execute(f"""
                SELECT
                    p.id, p.nombre, p.categoria, p.tienda, p.url,
                    p.imagen_url, p.condicion,
                    h.precio AS precio_actual,
                    h.precio_original,
                    h.descuento_pct,
                    h.fecha_registro AS ultima_actualizacion,
                    h2.precio AS precio_anterior
                FROM productos p
                LEFT JOIN LATERAL (
                    SELECT precio, precio_original, descuento_pct, fecha_registro
                    FROM historial_precios WHERE producto_id = p.id
                    ORDER BY fecha_registro DESC LIMIT 1
                ) h ON TRUE
                LEFT JOIN LATERAL (
                    SELECT precio FROM historial_precios WHERE producto_id = p.id
                    ORDER BY fecha_registro DESC LIMIT 1 OFFSET 1
                ) h2 ON TRUE
                {where}
                ORDER BY h.fecha_registro DESC NULLS LAST
                LIMIT %s OFFSET %s
            """, params + [limite, offset])
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_productos: {e}")
        return []
    finally:
        release_connection(conn)


def buscar_semantico(embedding, top_k=20) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            emb_str = str(embedding.tolist())
            cur.execute("""
                SELECT
                    p.id, p.nombre, p.categoria, p.tienda, p.url,
                    p.imagen_url, p.condicion,
                    h.precio AS precio_actual,
                    h.precio_original,
                    h.descuento_pct,
                    h.fecha_registro AS ultima_actualizacion,
                    ROUND((1 - (p.embedding <=> %s::vector))::numeric * 100, 1) AS similitud
                FROM productos p
                LEFT JOIN LATERAL (
                    SELECT precio, precio_original, descuento_pct, fecha_registro
                    FROM historial_precios WHERE producto_id = p.id
                    ORDER BY fecha_registro DESC LIMIT 1
                ) h ON TRUE
                WHERE p.embedding IS NOT NULL
                ORDER BY p.embedding <=> %s::vector
                LIMIT %s
            """, (emb_str, emb_str, top_k))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] buscar_semantico: {e}")
        return []
    finally:
        release_connection(conn)


def obtener_historial_precio(producto_id: int, limite=30) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT precio, precio_original, descuento_pct, fecha_registro
                FROM historial_precios
                WHERE producto_id = %s
                ORDER BY fecha_registro DESC
                LIMIT %s
            """, (producto_id, limite))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_historial_precio: {e}")
        return []
    finally:
        release_connection(conn)


def obtener_estadisticas() -> dict:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS total FROM productos")
            total = cur.fetchone()["total"]

            cur.execute("""
                SELECT tienda, COUNT(*) AS cantidad
                FROM productos GROUP BY tienda ORDER BY cantidad DESC
            """)
            por_tienda = [dict(r) for r in cur.fetchall()]

            cur.execute("""
                SELECT categoria, COUNT(*) AS cantidad
                FROM productos GROUP BY categoria ORDER BY cantidad DESC
            """)
            por_categoria = [dict(r) for r in cur.fetchall()]

            cur.execute("""
                SELECT COUNT(*) AS ofertas
                FROM (
                    SELECT DISTINCT ON (producto_id) producto_id, descuento_pct
                    FROM historial_precios
                    ORDER BY producto_id, fecha_registro DESC
                ) t WHERE descuento_pct > 0
            """)
            con_descuento = cur.fetchone()["ofertas"]

            cur.execute("""
                SELECT fecha_ejecucion, productos_nuevos, precios_actualizados,
                       fuente, duracion_seg, estado
                FROM historial_scraping
                ORDER BY fecha_ejecucion DESC LIMIT 10
            """)
            historial = [dict(r) for r in cur.fetchall()]

            return {
                "total_productos":  total,
                "con_descuento":    con_descuento,
                "por_tienda":       por_tienda,
                "por_categoria":    por_categoria,
                "historial_reciente": historial,
            }
    except Exception as e:
        print(f"[DB ERROR] obtener_estadisticas: {e}")
        return {}
    finally:
        release_connection(conn)


def obtener_categorias() -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM categorias_busqueda WHERE activa = TRUE ORDER BY nombre")
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_categorias: {e}")
        return []
    finally:
        release_connection(conn)


def registrar_scraping(productos_nuevos: int, precios_actualizados: int,
                        fuente: str, duracion_seg: int, estado: str = "ok"):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO historial_scraping
                    (productos_nuevos, precios_actualizados, fuente, duracion_seg, estado)
                VALUES (%s, %s, %s, %s, %s)
            """, (productos_nuevos, precios_actualizados, fuente, duracion_seg, estado))
            conn.commit()
    except Exception as e:
        conn.rollback()
    finally:
        release_connection(conn)
