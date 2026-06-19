from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import threading

from database import (
    obtener_repos, buscar_semantico, obtener_estadisticas, obtener_lenguajes
)
from embeddings import generar_embedding_query
from agent_github import estado_agente, ejecutar_scraping_completo
from config import LENGUAJE_COLORES

BASE_DIR  = Path(__file__).parent
app       = FastAPI(title="Tendencias GitHub — Agente 5")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _ser(repos: list) -> list:
    result = []
    for r in repos:
        item = dict(r)
        for campo in ("fecha_creacion_repo", "fecha_actualizacion", "fecha_scraped"):
            if item.get(campo) and hasattr(item[campo], "strftime"):
                item[campo] = item[campo].strftime("%Y-%m-%d")
        result.append(item)
    return result


@app.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    pagina:   int = Query(1, ge=1),
    lenguaje: str = Query(None),
    fuente:   str = Query(None),
    orden:    str = Query("estrellas"),
):
    por_pagina = 30
    offset     = (por_pagina) * (pagina - 1)
    repos      = _ser(obtener_repos(por_pagina, offset, lenguaje, fuente, orden))
    stats      = obtener_estadisticas()
    lenguajes  = obtener_lenguajes()

    return templates.TemplateResponse("index.html", {
        "request":   request,
        "repos":     repos,
        "stats":     stats,
        "lenguajes": lenguajes,
        "colores":   LENGUAJE_COLORES,
        "pagina":    pagina,
        "lenguaje":  lenguaje or "",
        "fuente":    fuente or "",
        "orden":     orden,
        "estado":    estado_agente,
    })


@app.get("/buscar", response_class=HTMLResponse)
async def buscar(request: Request, q: str = Query(..., min_length=2)):
    emb      = generar_embedding_query(q)
    results  = _ser(buscar_semantico(emb, top_k=30))
    lenguajes = obtener_lenguajes()
    return templates.TemplateResponse("busqueda.html", {
        "request":    request,
        "query":      q,
        "resultados": results,
        "lenguajes":  lenguajes,
        "colores":    LENGUAJE_COLORES,
    })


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
    threading.Thread(target=ejecutar_scraping_completo, daemon=True).start()
    return JSONResponse({"mensaje": "Scraping iniciado"})
