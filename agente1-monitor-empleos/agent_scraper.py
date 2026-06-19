"""
Agente autónomo de scraping.
Ejecuta los 3 scrapers en paralelo, genera embeddings y guarda en PostgreSQL.
APScheduler lo repite cada INTERVALO_HORAS horas.
"""
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from apscheduler.schedulers.background import BackgroundScheduler

from config import INTERVALO_HORAS
from database import insertar_oferta, registrar_scraping
from embeddings import generar_embedding
from scrapers import remoteok, weworkremotely, jobicy, remotive, arbeitnow, himalayas, findwork, getonboard, vacantesdigitales

# Estado compartido accesible desde la web
estado_agente = {
    "ultima_ejecucion": None,
    "proxima_ejecucion": None,
    "en_ejecucion":     False,
    "total_insertadas": 0,
}
_lock = threading.Lock()

# ── Ejecución de un scraper individual ──────────────────────────────────────
def _procesar_fuente(modulo, nombre: str) -> tuple[int, int]:
    """Llama al scraper, genera embeddings e inserta en BD. Retorna (encontradas, nuevas)."""
    try:
        ofertas = modulo.scrape()
    except Exception as e:
        print(f"[{nombre}] Error en scrape(): {e}")
        registrar_scraping(nombre, 0, 0, "error", str(e))
        return 0, 0

    nuevas = 0
    for oferta in ofertas:
        try:
            embedding = generar_embedding(
                oferta.get("titulo", ""),
                oferta.get("empresa", ""),
                oferta.get("descripcion", ""),
            )
            oferta["embedding"] = embedding
            if insertar_oferta(oferta):
                nuevas += 1
        except Exception as e:
            print(f"[{nombre}] Error procesando oferta: {e}")

    registrar_scraping(nombre, len(ofertas), nuevas)
    print(f"[{nombre}] {nuevas} nuevas de {len(ofertas)} encontradas")
    return len(ofertas), nuevas

# ── Ciclo principal del agente ───────────────────────────────────────────────
def ejecutar_scraping_completo():
    with _lock:
        if estado_agente["en_ejecucion"]:
            print("[Agente] Ya hay un scraping en curso, saltando...")
            return
        estado_agente["en_ejecucion"] = True

    print(f"\n{'='*55}")
    print(f"[Agente] Iniciando scraping — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*55}")

    fuentes = [
        (remoteok,       "RemoteOK"),
        (weworkremotely, "WeWorkRemotely"),
        (jobicy,         "Jobicy"),
        (remotive,       "Remotive"),
        (arbeitnow,      "Arbeitnow"),
        (himalayas,      "Himalayas"),
        (findwork,           "FindWork"),
        (getonboard,         "GetOnBoard"),
        (vacantesdigitales,  "VacantesDigitales"),
    ]

    total_encontradas = 0
    total_nuevas = 0

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(_procesar_fuente, mod, nombre): nombre
            for mod, nombre in fuentes
        }
        for future in as_completed(futures):
            encontradas, nuevas = future.result()
            total_encontradas += encontradas
            total_nuevas      += nuevas

    with _lock:
        estado_agente["en_ejecucion"]     = False
        estado_agente["ultima_ejecucion"] = datetime.now().isoformat()
        estado_agente["total_insertadas"] += total_nuevas

    print(f"\n[Agente] ✅ Scraping completo — {total_nuevas} nuevas de {total_encontradas} encontradas")
    print(f"{'='*55}\n")

# ── Scheduler ───────────────────────────────────────────────────────────────
_scheduler = BackgroundScheduler()

def iniciar_agente():
    """Inicia el agente: primera ejecución inmediata + scheduler cada N horas."""
    print(f"[Agente] Iniciando con intervalo de {INTERVALO_HORAS}h")

    # Primera ejecución en un hilo separado para no bloquear el arranque
    hilo = threading.Thread(target=ejecutar_scraping_completo, daemon=True)
    hilo.start()

    # Programar ejecuciones periódicas
    _scheduler.add_job(
        ejecutar_scraping_completo,
        trigger="interval",
        hours=INTERVALO_HORAS,
        id="scraping_periodico",
        replace_existing=True,
    )
    _scheduler.start()

    # Registrar próxima ejecución
    job = _scheduler.get_job("scraping_periodico")
    if job and job.next_run_time:
        estado_agente["proxima_ejecucion"] = job.next_run_time.isoformat()

def detener_agente():
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        print("[Agente] Scheduler detenido.")
