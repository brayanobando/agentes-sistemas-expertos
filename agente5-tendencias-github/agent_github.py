"""
Agente 5 — Orquestador de scraping de tendencias GitHub.
"""
import time
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from apscheduler.schedulers.background import BackgroundScheduler

from config import INTERVALO_HORAS
from database import (
    obtener_lenguajes, insertar_o_actualizar_repo,
    registrar_scraping
)
from embeddings import generar_embedding
from scrapers import github_search, github_trending, github_topics
from scrapers.github_topics import TOPICS_DEFAULT

estado_agente = {
    "en_ejecucion":     False,
    "ultima_ejecucion": None,
    "total_repos":      0,
    "ciclos":           0,
}


def _procesar_lista(repos: list) -> tuple[int, int]:
    nuevos, actualizados = 0, 0
    for r in repos:
        if not r.get("nombre_completo"):
            continue
        try:
            emb = generar_embedding(
                r.get("nombre", ""),
                r.get("descripcion", ""),
                r.get("lenguaje", "") or "",
                r.get("topics", []),
            )
            _, es_nuevo = insertar_o_actualizar_repo(r, emb)
            if es_nuevo:
                nuevos += 1
            else:
                actualizados += 1
        except Exception as e:
            print(f"[Agente] Error procesando repo {r.get('nombre_completo')}: {e}")
    return nuevos, actualizados


def ejecutar_scraping_completo():
    if estado_agente["en_ejecucion"]:
        print("[Agente] Scraping en curso, se omite.")
        return

    estado_agente["en_ejecucion"] = True
    inicio = time.time()
    print(f"\n{'='*55}")
    print(f"[Agente] GitHub — Iniciando scraping {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*55}")

    lenguajes = obtener_lenguajes()
    total_nuevos = total_act = 0

    tareas = []
    # 1. Search API por cada lenguaje activo en BD
    for lang in lenguajes:
        tareas.append(("search", lang))
    # 2. Trending global (diario, semanal, mensual)
    tareas.append(("trending_daily",   None))
    tareas.append(("trending_weekly",  None))
    tareas.append(("trending_monthly", None))
    # 3. Trending por lenguajes populares
    for lang in ["python", "javascript", "typescript", "go", "rust"]:
        tareas.append(("trending_lang_daily", lang))
    # 4. Todos los topics
    for topic in TOPICS_DEFAULT:
        tareas.append(("topic", topic))

    def _ejecutar_tarea(tipo, param):
        if tipo == "search":
            return github_search.scrape_por_lenguaje(param, max_items=80)
        elif tipo == "trending_daily":
            return github_trending.scrape_trending("", "daily")
        elif tipo == "trending_weekly":
            return github_trending.scrape_trending("", "weekly")
        elif tipo == "trending_monthly":
            return github_trending.scrape_trending("", "monthly")
        elif tipo == "trending_lang_daily":
            return github_trending.scrape_trending(param, "daily")
        elif tipo == "topic":
            return github_topics.scrape_por_topic(param, max_items=50)
        return []

    with ThreadPoolExecutor(max_workers=8) as ex:
        futuros = {ex.submit(_ejecutar_tarea, t, p): (t, p) for t, p in tareas}
        for futuro in as_completed(futuros):
            tipo, param = futuros[futuro]
            try:
                repos = futuro.result()
                n, a  = _procesar_lista(repos)
                total_nuevos += n
                total_act    += a
            except Exception as e:
                print(f"[Agente] Error tarea {tipo}/{param}: {e}")

    duracion = int(time.time() - inicio)
    registrar_scraping(total_nuevos, total_act, "github", duracion)

    estado_agente["en_ejecucion"]    = False
    estado_agente["ultima_ejecucion"] = datetime.now().isoformat()
    estado_agente["ciclos"]          += 1
    estado_agente["total_repos"]     += total_nuevos

    print(f"[Agente] ✅ Completo — {total_nuevos} nuevos, {total_act} actualizados ({duracion}s)")


_scheduler = None

def iniciar_agente():
    global _scheduler
    print(f"[Agente] Iniciando con intervalo de {INTERVALO_HORAS}h")
    t = threading.Thread(target=ejecutar_scraping_completo, daemon=True)
    t.start()
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(ejecutar_scraping_completo, "interval",
                       hours=INTERVALO_HORAS, id="scraping_github")
    _scheduler.start()
