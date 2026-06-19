"""
Módulo de autenticación — email/password + Google OAuth.
Sesiones con cookies firmadas usando itsdangerous.
"""
import os
import bcrypt
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from fastapi import Request, HTTPException
from dotenv import load_dotenv

load_dotenv()

# ── Configuración ────────────────────────────────────────────────────────────
SECRET_KEY      = os.getenv("SECRET_KEY", "empleos-secret-key-2024-cambiar-en-produccion")
COOKIE_NAME     = "empleos_session"
SESSION_EXPIRE  = 60 * 60 * 24 * 7   # 7 días en segundos

GOOGLE_CLIENT_ID     = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI  = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")

# ── Hashing de contraseñas (bcrypt directo, sin passlib) ─────────────────────
def hashear_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verificar_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False

# ── Sesiones con cookie firmada ──────────────────────────────────────────────
_serializer = URLSafeTimedSerializer(SECRET_KEY)

def crear_session_token(usuario_id: int) -> str:
    return _serializer.dumps({"uid": usuario_id})

def leer_session_token(token: str) -> int | None:
    """Retorna el usuario_id si el token es válido, None si no."""
    try:
        data = _serializer.loads(token, max_age=SESSION_EXPIRE)
        return data.get("uid")
    except (BadSignature, SignatureExpired):
        return None

def get_usuario_actual(request: Request) -> int | None:
    """Lee la cookie de sesión y retorna el usuario_id o None."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    return leer_session_token(token)

def requerir_login(request: Request) -> int:
    """Igual que get_usuario_actual pero lanza 401 si no está logueado."""
    uid = get_usuario_actual(request)
    if not uid:
        raise HTTPException(status_code=401, detail="Debes iniciar sesión")
    return uid

# ── Google OAuth helpers ─────────────────────────────────────────────────────
GOOGLE_AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USER_URL  = "https://www.googleapis.com/oauth2/v3/userinfo"

def google_configurado() -> bool:
    return bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)

def google_auth_url() -> str:
    import urllib.parse
    params = {
        "client_id":     GOOGLE_CLIENT_ID,
        "redirect_uri":  GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope":         "openid email profile",
        "access_type":   "offline",
    }
    return f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}"

async def google_exchange_code(code: str) -> dict | None:
    """Intercambia el código de Google por los datos del usuario."""
    import httpx
    try:
        async with httpx.AsyncClient() as client:
            # Obtener token
            token_resp = await client.post(GOOGLE_TOKEN_URL, data={
                "code":          code,
                "client_id":     GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri":  GOOGLE_REDIRECT_URI,
                "grant_type":    "authorization_code",
            })
            token_data = token_resp.json()
            access_token = token_data.get("access_token")
            if not access_token:
                return None

            # Obtener perfil del usuario
            user_resp = await client.get(
                GOOGLE_USER_URL,
                headers={"Authorization": f"Bearer {access_token}"}
            )
            return user_resp.json()
    except Exception as e:
        print(f"[Google OAuth ERROR] {e}")
        return None
