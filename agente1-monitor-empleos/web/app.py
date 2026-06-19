from fastapi import FastAPI, Request, Query, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import threading

from database import obtener_ofertas, buscar_semantico, obtener_estadisticas
from embeddings import generar_embedding_query, generar_embedding
from agent_scraper import estado_agente, ejecutar_scraping_completo
from auth import (
    hashear_password, verificar_password,
    crear_session_token, get_usuario_actual,
    google_configurado, google_auth_url, google_exchange_code,
    COOKIE_NAME
)
from database_usuarios import (
    crear_usuario, obtener_usuario_por_email, obtener_usuario_por_id,
    obtener_o_crear_usuario_google,
    obtener_perfil, actualizar_perfil, actualizar_embedding_perfil,
    obtener_estudios, agregar_estudio, eliminar_estudio,
    obtener_experiencia, agregar_experiencia, eliminar_experiencia,
    recomendar_ofertas,
)

BASE_DIR = Path(__file__).parent

app = FastAPI(title="Monitor de Empleos Tech")

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# ── Helpers ─────────────────────────────────────────────────────────────────
def _serializar(ofertas: list) -> list:
    """Convierte fechas a string para JSON/templates."""
    resultado = []
    for o in ofertas:
        item = dict(o)
        for campo in ("fecha_publicacion", "fecha_scraped"):
            if item.get(campo) and hasattr(item[campo], "strftime"):
                item[campo] = item[campo].strftime("%Y-%m-%d")
        if item.get("similitud"):
            item["similitud"] = round(float(item["similitud"]) * 100, 1)
        resultado.append(item)
    return resultado

def _actualizar_embedding_usuario(usuario_id: int):
    """Genera y guarda el embedding del perfil combinando estudios + experiencia."""
    try:
        perfil   = obtener_perfil(usuario_id)
        estudios = obtener_estudios(usuario_id)
        exp      = obtener_experiencia(usuario_id)

        partes = []
        if perfil.get("sobre_mi"):
            partes.append(perfil["sobre_mi"])
        if perfil.get("habilidades"):
            partes.append("Habilidades: " + ", ".join(perfil["habilidades"]))
        if perfil.get("idiomas"):
            partes.append("Idiomas: " + ", ".join(perfil["idiomas"]))
        for est in estudios:
            texto = f"{est.get('nivel','')} en {est.get('titulo','')} {est.get('area','')} {est.get('institucion','')}"
            partes.append(texto.strip())
        for e in exp:
            techs = ", ".join(e.get("tecnologias") or [])
            texto = f"{e.get('cargo','')} en {e.get('empresa','')} {e.get('descripcion','')} {techs}"
            partes.append(texto.strip())

        if partes:
            texto_completo = ". ".join(p for p in partes if p)
            emb = generar_embedding("", "", texto_completo)
            actualizar_embedding_perfil(usuario_id, emb)
    except Exception as ex:
        print(f"[WARN] No se pudo actualizar embedding del perfil: {ex}")

# ── Páginas HTML ─────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    pagina: int = Query(1, ge=1),
    fuente: str = Query(None),
    modalidad: str = Query(None),
    tecnologia: str = Query(None),
):
    por_pagina = 20
    offset     = (pagina - 1) * por_pagina
    ofertas    = _serializar(obtener_ofertas(por_pagina, offset, fuente, modalidad, tecnologia))
    stats      = obtener_estadisticas()
    uid        = get_usuario_actual(request)
    usuario    = obtener_usuario_por_id(uid) if uid else None

    return templates.TemplateResponse("index.html", {
        "request":    request,
        "ofertas":    ofertas,
        "stats":      stats,
        "pagina":     pagina,
        "fuente":     fuente or "",
        "modalidad":  modalidad or "",
        "tecnologia": tecnologia or "",
        "estado":     estado_agente,
        "usuario":    usuario,
    })

@app.get("/buscar", response_class=HTMLResponse)
async def buscar(request: Request, q: str = Query(..., min_length=2)):
    embedding  = generar_embedding_query(q)
    resultados = _serializar(buscar_semantico(embedding, top_k=20))
    uid        = get_usuario_actual(request)
    usuario    = obtener_usuario_por_id(uid) if uid else None
    return templates.TemplateResponse("busqueda.html", {
        "request":    request,
        "query":      q,
        "resultados": resultados,
        "usuario":    usuario,
    })

# ══════════════════════════════════════════════════════════════════════════════
#  AUTH — Registro / Login / Logout / Google OAuth
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/auth/registro", response_class=HTMLResponse)
async def registro_get(request: Request):
    uid = get_usuario_actual(request)
    if uid:
        return RedirectResponse("/perfil", status_code=302)
    return templates.TemplateResponse("registro.html", {
        "request": request,
        "google_disponible": google_configurado(),
        "error": None,
    })

@app.post("/auth/registro", response_class=HTMLResponse)
async def registro_post(
    request: Request,
    nombre:    str = Form(...),
    apellido:  str = Form(...),
    email:     str = Form(...),
    password:  str = Form(...),
    password2: str = Form(...),
):
    if password != password2:
        return templates.TemplateResponse("registro.html", {
            "request": request,
            "google_disponible": google_configurado(),
            "error": "Las contraseñas no coinciden.",
        })
    if len(password) < 6:
        return templates.TemplateResponse("registro.html", {
            "request": request,
            "google_disponible": google_configurado(),
            "error": "La contraseña debe tener al menos 6 caracteres.",
        })

    uid = crear_usuario(nombre, apellido, email.lower().strip(), hashear_password(password))
    if uid is None:
        return templates.TemplateResponse("registro.html", {
            "request": request,
            "google_disponible": google_configurado(),
            "error": "Ese correo ya está registrado.",
        })

    token = crear_session_token(uid)
    resp  = RedirectResponse("/perfil?tab=datos", status_code=302)
    resp.set_cookie(COOKIE_NAME, token, max_age=60*60*24*7, httponly=True, samesite="lax")
    return resp

@app.get("/auth/login", response_class=HTMLResponse)
async def login_get(request: Request, mensaje: str = Query(None)):
    uid = get_usuario_actual(request)
    if uid:
        return RedirectResponse("/", status_code=302)
    return templates.TemplateResponse("login.html", {
        "request": request,
        "google_disponible": google_configurado(),
        "error": None,
        "mensaje": mensaje,
    })

@app.post("/auth/login", response_class=HTMLResponse)
async def login_post(
    request: Request,
    email:    str = Form(...),
    password: str = Form(...),
):
    usuario = obtener_usuario_por_email(email.lower().strip())
    if not usuario or not usuario.get("password_hash"):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "google_disponible": google_configurado(),
            "error": "Email o contraseña incorrectos.",
            "mensaje": None,
        })
    if not verificar_password(password, usuario["password_hash"]):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "google_disponible": google_configurado(),
            "error": "Email o contraseña incorrectos.",
            "mensaje": None,
        })

    token = crear_session_token(usuario["id"])
    resp  = RedirectResponse("/", status_code=302)
    resp.set_cookie(COOKIE_NAME, token, max_age=60*60*24*7, httponly=True, samesite="lax")
    return resp

@app.get("/auth/logout")
async def logout():
    resp = RedirectResponse("/auth/login?mensaje=Sesión+cerrada+correctamente", status_code=302)
    resp.delete_cookie(COOKIE_NAME)
    return resp

# ── Google OAuth ─────────────────────────────────────────────────────────────
@app.get("/auth/google")
async def google_login():
    if not google_configurado():
        return RedirectResponse("/auth/login", status_code=302)
    return RedirectResponse(google_auth_url(), status_code=302)

@app.get("/auth/google/callback")
async def google_callback(request: Request, code: str = Query(None), error: str = Query(None)):
    if error or not code:
        return RedirectResponse("/auth/login?mensaje=Error+con+Google", status_code=302)

    info = await google_exchange_code(code)
    if not info or not info.get("email"):
        return RedirectResponse("/auth/login?mensaje=No+se+pudo+obtener+datos+de+Google", status_code=302)

    nombre   = info.get("given_name", "")
    apellido = info.get("family_name", "")
    uid = obtener_o_crear_usuario_google(
        google_id=info["sub"],
        email=info["email"],
        nombre=nombre,
        apellido=apellido,
        foto_url=info.get("picture", ""),
    )
    if not uid:
        return RedirectResponse("/auth/login?mensaje=Error+al+crear+cuenta", status_code=302)

    token = crear_session_token(uid)
    resp  = RedirectResponse("/", status_code=302)
    resp.set_cookie(COOKIE_NAME, token, max_age=60*60*24*7, httponly=True, samesite="lax")
    return resp

# ══════════════════════════════════════════════════════════════════════════════
#  PERFIL
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/perfil", response_class=HTMLResponse)
async def perfil_get(request: Request, tab: str = Query("datos")):
    uid = get_usuario_actual(request)
    if not uid:
        return RedirectResponse("/auth/login", status_code=302)
    perfil     = obtener_perfil(uid)
    estudios   = obtener_estudios(uid)
    experiencia = obtener_experiencia(uid)
    return templates.TemplateResponse("perfil.html", {
        "request":    request,
        "perfil":     perfil,
        "estudios":   estudios,
        "experiencia": experiencia,
        "tab":        tab,
        "exito":      None,
        "error":      None,
    })

@app.post("/perfil/actualizar", response_class=HTMLResponse)
async def perfil_actualizar(
    request: Request,
    nombre:              str  = Form(""),
    apellido:            str  = Form(""),
    telefono:            str  = Form(""),
    ciudad:              str  = Form(""),
    pais:                str  = Form("Colombia"),
    ubicacion:           str  = Form(""),
    linkedin:            str  = Form(""),
    github:              str  = Form(""),
    portfolio:           str  = Form(""),
    sobre_mi:            str  = Form(""),
    disponibilidad:      str  = Form("Inmediata"),
    modalidad_preferida: str  = Form("remoto"),
    salario_esperado_min: str = Form(""),
    salario_esperado_max: str = Form(""),
    moneda:              str  = Form("USD"),
    habilidades:         str  = Form(""),
    idiomas:             str  = Form(""),
):
    uid = get_usuario_actual(request)
    if not uid:
        return RedirectResponse("/auth/login", status_code=302)

    datos = {
        "nombre": nombre.strip(),
        "apellido": apellido.strip(),
        "telefono": telefono.strip() or None,
        "ciudad": ciudad.strip() or None,
        "pais": pais.strip() or "Colombia",
        "ubicacion": ubicacion.strip() or None,
        "linkedin": linkedin.strip() or None,
        "github": github.strip() or None,
        "portfolio": portfolio.strip() or None,
        "sobre_mi": sobre_mi.strip() or None,
        "disponibilidad": disponibilidad,
        "modalidad_preferida": modalidad_preferida,
        "salario_esperado_min": int(salario_esperado_min) if salario_esperado_min.strip() else None,
        "salario_esperado_max": int(salario_esperado_max) if salario_esperado_max.strip() else None,
        "moneda": moneda,
        "habilidades": [h.strip() for h in habilidades.split(",") if h.strip()],
        "idiomas":     [i.strip() for i in idiomas.split(",")     if i.strip()],
    }

    ok = actualizar_perfil(uid, datos)
    # Regenerar embedding en hilo aparte
    if ok:
        threading.Thread(target=_actualizar_embedding_usuario, args=(uid,), daemon=True).start()

    perfil      = obtener_perfil(uid)
    estudios    = obtener_estudios(uid)
    experiencia = obtener_experiencia(uid)

    return templates.TemplateResponse("perfil.html", {
        "request":    request,
        "perfil":     perfil,
        "estudios":   estudios,
        "experiencia": experiencia,
        "tab":        "datos",
        "exito":      "Perfil actualizado correctamente." if ok else None,
        "error":      None if ok else "Error al guardar los cambios.",
    })

# ── Estudios ─────────────────────────────────────────────────────────────────
@app.post("/perfil/estudios/agregar", response_class=HTMLResponse)
async def estudios_agregar(
    request: Request,
    titulo:      str = Form(...),
    institucion: str = Form(""),
    area:        str = Form(""),
    nivel:       str = Form(""),
    anio_inicio: str = Form(""),
    anio_fin:    str = Form(""),
    en_curso:    str = Form(""),
    descripcion: str = Form(""),
):
    uid = get_usuario_actual(request)
    if not uid:
        return RedirectResponse("/auth/login", status_code=302)

    datos = {
        "titulo":      titulo.strip(),
        "institucion": institucion.strip() or None,
        "area":        area.strip() or None,
        "nivel":       nivel or None,
        "anio_inicio": int(anio_inicio) if anio_inicio.strip() else None,
        "anio_fin":    int(anio_fin) if anio_fin.strip() else None,
        "en_curso":    (en_curso == "true"),
        "descripcion": descripcion.strip() or None,
    }
    agregar_estudio(uid, datos)
    threading.Thread(target=_actualizar_embedding_usuario, args=(uid,), daemon=True).start()
    return RedirectResponse("/perfil?tab=estudios", status_code=302)

@app.post("/perfil/estudios/eliminar/{estudio_id}")
async def estudios_eliminar(request: Request, estudio_id: int):
    uid = get_usuario_actual(request)
    if not uid:
        return RedirectResponse("/auth/login", status_code=302)
    eliminar_estudio(estudio_id, uid)
    threading.Thread(target=_actualizar_embedding_usuario, args=(uid,), daemon=True).start()
    return RedirectResponse("/perfil?tab=estudios", status_code=302)

# ── Experiencia laboral ───────────────────────────────────────────────────────
@app.post("/perfil/experiencia/agregar", response_class=HTMLResponse)
async def experiencia_agregar(
    request: Request,
    cargo:          str = Form(...),
    empresa:        str = Form(""),
    modalidad:      str = Form("presencial"),
    mes_inicio:     str = Form(""),
    anio_inicio:    str = Form(""),
    mes_fin:        str = Form(""),
    anio_fin:       str = Form(""),
    trabajo_actual: str = Form(""),
    tecnologias:    str = Form(""),
    descripcion:    str = Form(""),
):
    uid = get_usuario_actual(request)
    if not uid:
        return RedirectResponse("/auth/login", status_code=302)

    datos = {
        "cargo":          cargo.strip(),
        "empresa":        empresa.strip() or None,
        "modalidad":      modalidad,
        "mes_inicio":     int(mes_inicio) if mes_inicio.strip() else None,
        "anio_inicio":    int(anio_inicio) if anio_inicio.strip() else None,
        "mes_fin":        int(mes_fin) if mes_fin.strip() else None,
        "anio_fin":       int(anio_fin) if anio_fin.strip() else None,
        "trabajo_actual": (trabajo_actual == "true"),
        "tecnologias":    tecnologias,
        "descripcion":    descripcion.strip() or None,
    }
    agregar_experiencia(uid, datos)
    threading.Thread(target=_actualizar_embedding_usuario, args=(uid,), daemon=True).start()
    return RedirectResponse("/perfil?tab=experiencia", status_code=302)

@app.post("/perfil/experiencia/eliminar/{exp_id}")
async def experiencia_eliminar(request: Request, exp_id: int):
    uid = get_usuario_actual(request)
    if not uid:
        return RedirectResponse("/auth/login", status_code=302)
    eliminar_experiencia(exp_id, uid)
    threading.Thread(target=_actualizar_embedding_usuario, args=(uid,), daemon=True).start()
    return RedirectResponse("/perfil?tab=experiencia", status_code=302)

# ══════════════════════════════════════════════════════════════════════════════
#  MIS OFERTAS (Recomendaciones personalizadas)
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/mis-ofertas", response_class=HTMLResponse)
async def mis_ofertas(request: Request):
    uid = get_usuario_actual(request)
    if not uid:
        return RedirectResponse("/auth/login", status_code=302)

    usuario = obtener_usuario_por_id(uid)
    perfil  = obtener_perfil(uid)
    perfil_vectorizado = bool(perfil.get("embedding"))

    if perfil_vectorizado:
        ofertas_raw = recomendar_ofertas(uid, top_k=20)
        # serializar fechas
        ofertas = []
        for o in ofertas_raw:
            item = dict(o)
            for campo in ("fecha_publicacion", "fecha_scraped"):
                if item.get(campo) and hasattr(item[campo], "strftime"):
                    item[campo] = item[campo]
            if "compatibilidad" in item:
                item["compatibilidad"] = float(item["compatibilidad"])
            ofertas.append(item)
    else:
        ofertas = []

    return templates.TemplateResponse("mis_ofertas.html", {
        "request":            request,
        "usuario":            usuario,
        "perfil":             perfil,
        "ofertas":            ofertas,
        "perfil_vectorizado": perfil_vectorizado,
    })

# ── API JSON ─────────────────────────────────────────────────────────────────
@app.get("/api/ofertas")
async def api_ofertas(limite: int = 50, offset: int = 0):
    return JSONResponse(_serializar(obtener_ofertas(limite, offset)))

@app.get("/api/estadisticas")
async def api_estadisticas():
    stats = obtener_estadisticas()
    for h in stats.get("historial_reciente", []):
        if h.get("fecha_ejecucion") and hasattr(h["fecha_ejecucion"], "isoformat"):
            h["fecha_ejecucion"] = h["fecha_ejecucion"].isoformat()
    return JSONResponse(stats)

@app.get("/api/estado")
async def api_estado():
    return JSONResponse(estado_agente)

@app.post("/api/scraping/forzar")
async def forzar_scraping():
    hilo = threading.Thread(target=ejecutar_scraping_completo, daemon=True)
    hilo.start()
    return JSONResponse({"mensaje": "Scraping iniciado manualmente"})
