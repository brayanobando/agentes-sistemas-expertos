"""
Operaciones de BD para usuarios, perfiles, estudios y experiencia laboral.
"""
import psycopg2
import psycopg2.extras
from database import get_connection, release_connection

# ══════════════════════════════════════════════════════════════════════════════
#  USUARIOS
# ══════════════════════════════════════════════════════════════════════════════

def crear_usuario(nombre: str, apellido: str, email: str,
                  password_hash: str = None, google_id: str = None,
                  foto_url: str = None) -> int | None:
    """Crea un usuario nuevo. Retorna su ID o None si el email ya existe."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO usuarios (nombre, apellido, email, password_hash, google_id, foto_url)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (nombre, apellido, email, password_hash, google_id, foto_url))
            uid = cur.fetchone()[0]
            # Crear perfil vacío automáticamente
            cur.execute("INSERT INTO perfil_personal (usuario_id) VALUES (%s)", (uid,))
            conn.commit()
            return uid
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return None
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] crear_usuario: {e}")
        return None
    finally:
        release_connection(conn)

def obtener_usuario_por_email(email: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM usuarios WHERE email = %s AND activo = TRUE", (email,))
            row = cur.fetchone()
            return dict(row) if row else None
    except Exception as e:
        print(f"[DB ERROR] obtener_usuario_por_email: {e}")
        return None
    finally:
        release_connection(conn)

def obtener_usuario_por_id(uid: int) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM usuarios WHERE id = %s AND activo = TRUE", (uid,))
            row = cur.fetchone()
            return dict(row) if row else None
    except Exception as e:
        print(f"[DB ERROR] obtener_usuario_por_id: {e}")
        return None
    finally:
        release_connection(conn)

def obtener_o_crear_usuario_google(google_id: str, email: str,
                                   nombre: str, apellido: str,
                                   foto_url: str) -> int | None:
    """Busca usuario por google_id o email. Si no existe, lo crea."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM usuarios WHERE google_id = %s OR email = %s",
                        (google_id, email))
            row = cur.fetchone()
            if row:
                uid = row[0]
                cur.execute("""
                    UPDATE usuarios SET google_id=%s, foto_url=%s
                    WHERE id=%s
                """, (google_id, foto_url, uid))
                conn.commit()
                return uid
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] obtener_o_crear_usuario_google: {e}")
        return None
    finally:
        release_connection(conn)

    return crear_usuario(nombre, apellido, email,
                         google_id=google_id, foto_url=foto_url)

# ══════════════════════════════════════════════════════════════════════════════
#  PERFIL PERSONAL
# ══════════════════════════════════════════════════════════════════════════════

def obtener_perfil(usuario_id: int) -> dict:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT p.*, u.nombre, u.apellido, u.email, u.foto_url
                FROM perfil_personal p
                JOIN usuarios u ON u.id = p.usuario_id
                WHERE p.usuario_id = %s
            """, (usuario_id,))
            row = cur.fetchone()
            return dict(row) if row else {}
    except Exception as e:
        print(f"[DB ERROR] obtener_perfil: {e}")
        return {}
    finally:
        release_connection(conn)

def actualizar_perfil(usuario_id: int, datos: dict) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE perfil_personal SET
                    telefono=%s, ubicacion=%s, ciudad=%s, pais=%s,
                    linkedin=%s, github=%s, portfolio=%s, sobre_mi=%s,
                    disponibilidad=%s, modalidad_preferida=%s,
                    salario_esperado_min=%s, salario_esperado_max=%s,
                    moneda=%s, habilidades=%s, idiomas=%s,
                    ultima_actualizacion=NOW()
                WHERE usuario_id=%s
            """, (
                datos.get("telefono"), datos.get("ubicacion"),
                datos.get("ciudad"), datos.get("pais", "Colombia"),
                datos.get("linkedin"), datos.get("github"),
                datos.get("portfolio"), datos.get("sobre_mi"),
                datos.get("disponibilidad"), datos.get("modalidad_preferida"),
                datos.get("salario_esperado_min"), datos.get("salario_esperado_max"),
                datos.get("moneda", "USD"),
                datos.get("habilidades", []), datos.get("idiomas", []),
                usuario_id,
            ))
            # También actualizar nombre/apellido en tabla usuarios
            cur.execute("""
                UPDATE usuarios SET nombre=%s, apellido=%s WHERE id=%s
            """, (datos.get("nombre"), datos.get("apellido"), usuario_id))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] actualizar_perfil: {e}")
        return False
    finally:
        release_connection(conn)

def actualizar_embedding_perfil(usuario_id: int, embedding) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE perfil_personal SET embedding=%s WHERE usuario_id=%s
            """, (str(embedding.tolist()), usuario_id))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] actualizar_embedding_perfil: {e}")
        return False
    finally:
        release_connection(conn)

# ══════════════════════════════════════════════════════════════════════════════
#  ESTUDIOS
# ══════════════════════════════════════════════════════════════════════════════

def obtener_estudios(usuario_id: int) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT * FROM estudios WHERE usuario_id=%s
                ORDER BY anio_fin DESC NULLS FIRST, anio_inicio DESC
            """, (usuario_id,))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_estudios: {e}")
        return []
    finally:
        release_connection(conn)

def agregar_estudio(usuario_id: int, datos: dict) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO estudios
                    (usuario_id, titulo, institucion, area, nivel,
                     anio_inicio, anio_fin, en_curso, descripcion)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                usuario_id,
                datos.get("titulo"), datos.get("institucion"),
                datos.get("area"), datos.get("nivel"),
                datos.get("anio_inicio"), datos.get("anio_fin"),
                datos.get("en_curso", False), datos.get("descripcion"),
            ))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] agregar_estudio: {e}")
        return False
    finally:
        release_connection(conn)

def eliminar_estudio(estudio_id: int, usuario_id: int) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM estudios WHERE id=%s AND usuario_id=%s",
                        (estudio_id, usuario_id))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        return False
    finally:
        release_connection(conn)

# ══════════════════════════════════════════════════════════════════════════════
#  EXPERIENCIA LABORAL
# ══════════════════════════════════════════════════════════════════════════════

def obtener_experiencia(usuario_id: int) -> list:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT * FROM experiencia_laboral WHERE usuario_id=%s
                ORDER BY trabajo_actual DESC, anio_fin DESC NULLS FIRST, anio_inicio DESC
            """, (usuario_id,))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] obtener_experiencia: {e}")
        return []
    finally:
        release_connection(conn)

def agregar_experiencia(usuario_id: int, datos: dict) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            techs = datos.get("tecnologias", [])
            if isinstance(techs, str):
                techs = [t.strip() for t in techs.split(",") if t.strip()]
            cur.execute("""
                INSERT INTO experiencia_laboral
                    (usuario_id, cargo, empresa, descripcion, tecnologias,
                     mes_inicio, anio_inicio, mes_fin, anio_fin,
                     trabajo_actual, modalidad)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                usuario_id,
                datos.get("cargo"), datos.get("empresa"),
                datos.get("descripcion"), techs,
                datos.get("mes_inicio"), datos.get("anio_inicio"),
                datos.get("mes_fin"), datos.get("anio_fin"),
                datos.get("trabajo_actual", False), datos.get("modalidad", "presencial"),
            ))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] agregar_experiencia: {e}")
        return False
    finally:
        release_connection(conn)

def eliminar_experiencia(exp_id: int, usuario_id: int) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM experiencia_laboral WHERE id=%s AND usuario_id=%s",
                        (exp_id, usuario_id))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        return False
    finally:
        release_connection(conn)

# ══════════════════════════════════════════════════════════════════════════════
#  RECOMENDACIONES
# ══════════════════════════════════════════════════════════════════════════════

def recomendar_ofertas(usuario_id: int, top_k: int = 20) -> list:
    """Busca ofertas compatibles con el perfil del usuario usando pgvector."""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            # Obtener embedding del perfil
            cur.execute("""
                SELECT embedding FROM perfil_personal
                WHERE usuario_id=%s AND embedding IS NOT NULL
            """, (usuario_id,))
            row = cur.fetchone()
            if not row or not row["embedding"]:
                return []

            emb = row["embedding"]
            cur.execute("""
                SELECT id, titulo, empresa, ubicacion, modalidad,
                       tecnologias, salario_min, salario_max, moneda,
                       url_oferta, fuente, fecha_publicacion,
                       ROUND((1 - (embedding <=> %s::vector))::numeric * 100, 1) AS compatibilidad
                FROM ofertas_empleo
                WHERE activa = TRUE AND embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, (emb, emb, top_k))
            return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        print(f"[DB ERROR] recomendar_ofertas: {e}")
        return []
    finally:
        release_connection(conn)
