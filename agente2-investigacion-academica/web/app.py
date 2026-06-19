from fastapi import FastAPI, Request, Query, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import threading

from database import (obtener_papers, buscar_semantico, obtener_estadisticas,
                      obtener_temas, agregar_tema)
from embeddings import generar_embedding_query
from agent_research import estado_agente, ejecutar_ciclo_completo

BASE_DIR  = Path(__file__).parent
app       = FastAPI(title="Asistente de Investigación Académica")

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# ── Serializar fechas ────────────────────────────────────────────────────────
def _serial(items: list) -> list:
    result = []
    for o in items:
        item = dict(o)
        for k in ("fecha_publicacion", "fecha_scraped", "fecha_ejecucion"):
            if item.get(k) and hasattr(item[k], "isoformat"):
                item[k] = str(item[k])[:10]
        if item.get("similitud"):
            item["similitud"] = round(float(item["similitud"]) * 100, 1)
        result.append(item)
    return result

# ── Páginas ──────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    pagina:   int = Query(1, ge=1),
    tema:     str = Query(None),
    fuente:   str = Query(None),
    anio:     int = Query(None),
):
    por_pagina = 20
    offset     = (pagina - 1) * por_pagina
    papers     = _serial(obtener_papers(por_pagina, offset, tema, fuente, anio))
    stats      = obtener_estadisticas()
    temas      = obtener_temas()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "papers":  papers,
        "stats":   stats,
        "temas":   temas,
        "pagina":  pagina,
        "tema":    tema or "",
        "fuente":  fuente or "",
        "anio":    anio or "",
        "estado":  estado_agente,
    })

@app.get("/buscar", response_class=HTMLResponse)
async def buscar(request: Request, q: str = Query(..., min_length=2)):
    embedding  = generar_embedding_query(q)
    resultados = _serial(buscar_semantico(embedding, top_k=20))
    return templates.TemplateResponse("busqueda.html", {
        "request":    request,
        "query":      q,
        "resultados": resultados,
    })

# ── API JSON ─────────────────────────────────────────────────────────────────
@app.get("/api/papers")
async def api_papers(limite: int = 50, offset: int = 0):
    return JSONResponse(_serial(obtener_papers(limite, offset)))

@app.get("/api/estadisticas")
async def api_estadisticas():
    stats = obtener_estadisticas()
    for h in stats.get("historial", []):
        if h.get("fecha_ejecucion") and hasattr(h["fecha_ejecucion"], "isoformat"):
            h["fecha_ejecucion"] = h["fecha_ejecucion"].isoformat()
    return JSONResponse(stats)

@app.get("/api/estado")
async def api_estado():
    return JSONResponse(estado_agente)

@app.post("/api/ciclo/forzar")
async def forzar_ciclo():
    hilo = threading.Thread(target=ejecutar_ciclo_completo, daemon=True)
    hilo.start()
    return JSONResponse({"mensaje": "Ciclo de investigación iniciado"})

@app.post("/api/temas/agregar")
async def api_agregar_tema(nombre: str = Form(...), query: str = Form(...)):
    ok = agregar_tema(nombre, query)
    return RedirectResponse(url="/", status_code=303) if ok else JSONResponse({"error": "No se pudo agregar"}, status_code=400)
