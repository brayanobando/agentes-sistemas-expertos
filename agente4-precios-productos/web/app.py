from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import threading

from database import (
    obtener_productos, buscar_semantico, obtener_estadisticas,
    obtener_historial_precio, obtener_categorias
)
from embeddings import generar_embedding_query
from agent_scraper import estado_agente, ejecutar_scraping_completo

BASE_DIR   = Path(__file__).parent
app        = FastAPI(title="Rastreador de Precios de Productos")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates  = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _ser(productos: list) -> list:
    result = []
    for p in productos:
        item = dict(p)
        for campo in ("ultima_actualizacion",):
            if item.get(campo) and hasattr(item[campo], "strftime"):
                item[campo] = item[campo].strftime("%d/%m/%Y %H:%M")
        for campo in ("precio_actual", "precio_original", "precio_anterior"):
            if item.get(campo) is not None:
                item[campo] = float(item[campo])
        result.append(item)
    return result


@app.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    pagina:      int = Query(1, ge=1),
    tienda:      str = Query(None),
    categoria:   str = Query(None),
    solo_ofertas: str = Query(None),
):
    por_pagina  = 24
    offset      = (pagina - 1) * por_pagina
    productos   = _ser(obtener_productos(por_pagina, offset, tienda, categoria,
                                         solo_ofertas == "1"))
    stats       = obtener_estadisticas()
    categorias  = obtener_categorias()

    return templates.TemplateResponse("index.html", {
        "request":     request,
        "productos":   productos,
        "stats":       stats,
        "categorias":  categorias,
        "pagina":      pagina,
        "tienda":      tienda or "",
        "categoria":   categoria or "",
        "solo_ofertas": solo_ofertas or "",
        "estado":      estado_agente,
    })


@app.get("/buscar", response_class=HTMLResponse)
async def buscar(request: Request, q: str = Query(..., min_length=2)):
    emb      = generar_embedding_query(q)
    results  = _ser(buscar_semantico(emb, top_k=24))
    categorias = obtener_categorias()
    return templates.TemplateResponse("busqueda.html", {
        "request":    request,
        "query":      q,
        "resultados": results,
        "categorias": categorias,
    })


@app.get("/api/historial/{producto_id}")
async def api_historial(producto_id: int):
    historial = obtener_historial_precio(producto_id)
    result = []
    for h in historial:
        item = dict(h)
        if item.get("fecha_registro") and hasattr(item["fecha_registro"], "isoformat"):
            item["fecha_registro"] = item["fecha_registro"].isoformat()
        for c in ("precio", "precio_original"):
            if item.get(c) is not None:
                item[c] = float(item[c])
        result.append(item)
    return JSONResponse(result)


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
