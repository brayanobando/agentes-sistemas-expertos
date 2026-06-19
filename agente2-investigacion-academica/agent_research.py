"""
Agente autónomo de investigación académica.
Para cada tema activo, consulta ArXiv, Semantic Scholar y OpenAlex en paralelo.
APScheduler repite el ciclo cada INTERVALO_HORAS horas.
"""
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from apscheduler.schedulers.background import BackgroundScheduler

from config import INTERVALO_HORAS
from database import insertar_paper, registrar_scraping, obtener_temas
from embeddings import generar_embedding
from scrapers import (arxiv, semantic_scholar, openalex,
                      crossref, europepmc, zenodo, doaj, scielo, googlescholar, redalyc)

estado_agente = {
    "ultima_ejecucion": None,
    "proxima_ejecucion": None,
    "en_ejecucion":     False,
    "total_insertados": 0,
    "temas_procesados": [],
}
_lock = threading.Lock()

# ── Procesar una fuente para un tema ────────────────────────────────────────
def _procesar(modulo, nombre: str, query: str, tema: str) -> tuple:
    try:
        papers = modulo.scrape(query, tema)
    except Exception as e:
        print(f"[{nombre}] Error en scrape(): {e}")
        registrar_scraping(nombre, tema, 0, 0, "error", str(e))
        return 0, 0

    nuevos = 0
    for paper in papers:
        try:
            emb = generar_embedding(
                paper.get("titulo", ""),
                paper.get("resumen", ""),
            )
            paper["embedding"] = emb
            if insertar_paper(paper):
                nuevos += 1
        except Exception as e:
            print(f"[{nombre}] Error procesando paper: {e}")

    registrar_scraping(nombre, tema, len(papers), nuevos)
    return len(papers), nuevos

# ── Ciclo principal ──────────────────────────────────────────────────────────
def ejecutar_ciclo_completo():
    with _lock:
        if estado_agente["en_ejecucion"]:
            print("[Agente] Ciclo en curso, saltando...")
            return
        estado_agente["en_ejecucion"] = True

    print(f"\n{'='*55}")
    print(f"[Agente] Iniciando ciclo — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    temas = obtener_temas()
    if not temas:
        print("[Agente] No hay temas activos en la BD.")
        estado_agente["en_ejecucion"] = False
        return

    print(f"[Agente] Procesando {len(temas)} temas con 3 fuentes c/u")
    print(f"{'='*55}")

    total_enc   = 0
    total_nv    = 0
    temas_proc  = []

    # Lanzar todas las combinaciones tema×fuente en paralelo
    tareas = []
    for t in temas:
        tareas += [
            (arxiv,            "ArXiv",           t["query"], t["nombre"]),
            (semantic_scholar, "SemanticScholar",  t["query"], t["nombre"]),
            (openalex,         "OpenAlex",         t["query"], t["nombre"]),
            (crossref,         "CrossRef",         t["query"], t["nombre"]),
            (europepmc,        "EuropePMC",        t["query"], t["nombre"]),
            (zenodo,           "Zenodo",           t["query"], t["nombre"]),
            (doaj,             "DOAJ",             t["query"], t["nombre"]),
            (scielo,           "SciELO",           t["query"], t["nombre"]),
            (googlescholar,    "GoogleScholar",    t["query"], t["nombre"]),
            (redalyc,          "Redalyc",          t["query"], t["nombre"]),
        ]

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {
            executor.submit(_procesar, mod, nombre, query, tema): (nombre, tema)
            for mod, nombre, query, tema in tareas
        }
        for future in as_completed(futures):
            enc, nv = future.result()
            total_enc += enc
            total_nv  += nv

    temas_proc = [t["nombre"] for t in temas]

    with _lock:
        estado_agente["en_ejecucion"]     = False
        estado_agente["ultima_ejecucion"] = datetime.now().isoformat()
        estado_agente["total_insertados"] += total_nv
        estado_agente["temas_procesados"]  = temas_proc

    print(f"\n[Agente] ✅ Ciclo completo — {total_nv} nuevos de {total_enc} encontrados")
    print(f"{'='*55}\n")

# ── Scheduler ────────────────────────────────────────────────────────────────
_scheduler = BackgroundScheduler()

def iniciar_agente():
    print(f"[Agente] Iniciando con intervalo de {INTERVALO_HORAS}h")

    hilo = threading.Thread(target=ejecutar_ciclo_completo, daemon=True)
    hilo.start()

    _scheduler.add_job(
        ejecutar_ciclo_completo,
        trigger="interval",
        hours=INTERVALO_HORAS,
        id="ciclo_academico",
        replace_existing=True,
    )
    _scheduler.start()

    job = _scheduler.get_job("ciclo_academico")
    if job and job.next_run_time:
        estado_agente["proxima_ejecucion"] = job.next_run_time.isoformat()

def detener_agente():
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        print("[Agente] Scheduler detenido.")
