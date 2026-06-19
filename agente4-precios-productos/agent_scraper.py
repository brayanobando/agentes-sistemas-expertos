"""
Agente 4 — Orquestador de scraping de precios.
Todas las tiendas usan VTEX (mismo API, máxima compatibilidad).
"""
import time
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from apscheduler.schedulers.background import BackgroundScheduler

from config import INTERVALO_HORAS
from database import (
    obtener_categorias, insertar_o_actualizar_producto,
    registrar_scraping
)
from embeddings import generar_embedding
from scrapers.vtex import scrape_vtex

estado_agente = {
    "en_ejecucion":     False,
    "ultima_ejecucion": None,
    "total_productos":  0,
    "ciclos":           0,
}

# ── Tiendas VTEX activas ──────────────────────────────────────────────────────
# Todas usan la misma API pública de VTEX. Para agregar una tienda nueva
# solo añade una línea: ("dominio.com", "NombreTienda")
TIENDAS_VTEX = [
    # ✅ Confirmadas funcionando
    ("www.exito.com",           "Éxito"),
    ("www.carulla.com",         "Carulla"),
    ("www.olimpica.com",        "Olímpica"),
    ("www.panamericana.com.co", "Panamericana"),
    # Nuevas tiendas VTEX Colombia
    ("www.easy.com.co",         "Easy"),
    ("www.colsubsidio.com",     "Colsubsidio"),
    ("www.locatel.com.co",      "Locatel"),
]


def ejecutar_scraping_completo():
    if estado_agente["en_ejecucion"]:
        print("[Agente] Scraping ya en ejecución, se omite.")
        return

    estado_agente["en_ejecucion"] = True
    inicio = time.time()
    print(f"\n{'='*55}")
    print(f"[Agente] Iniciando scraping — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*55}")

    categorias = obtener_categorias()
    if not categorias:
        print("[Agente] Sin categorías activas.")
        estado_agente["en_ejecucion"] = False
        return

    # Crear todas las combinaciones tienda × categoría
    tareas = [
        (dominio, nombre, cat["query"], cat["nombre"])
        for dominio, nombre in TIENDAS_VTEX
        for cat in categorias
    ]

    total_nuevos = total_actualizados = 0

    def _scrape(dominio, nombre_tienda, query, categoria):
        try:
            return scrape_vtex(query, categoria, dominio, nombre_tienda, max_items=48)
        except Exception as e:
            print(f"[Agente] Error {nombre_tienda}/{categoria}: {e}")
            return []

    with ThreadPoolExecutor(max_workers=10) as ex:
        futuros = {
            ex.submit(_scrape, d, n, q, c): (n, c)
            for d, n, q, c in tareas
        }
        for futuro in as_completed(futuros):
            nombre_tienda, categoria = futuros[futuro]
            try:
                productos = futuro.result()
            except Exception as e:
                print(f"[Agente] {nombre_tienda}/{categoria} falló: {e}")
                continue

            for p in productos:
                if not p.get("url") or not p.get("nombre"):
                    continue
                try:
                    emb = generar_embedding(
                        p["nombre"], p["categoria"], p.get("descripcion", "")
                    )
                    _, es_nuevo = insertar_o_actualizar_producto(
                        nombre          = p["nombre"],
                        descripcion     = p.get("descripcion", ""),
                        categoria       = p["categoria"],
                        tienda          = p["tienda"],
                        url             = p["url"],
                        imagen_url      = p.get("imagen_url", ""),
                        condicion       = p.get("condicion", "nuevo"),
                        precio          = p["precio"],
                        precio_original = p.get("precio_original", p["precio"]),
                        descuento_pct   = p.get("descuento_pct", 0),
                        embedding       = emb,
                    )
                    if es_nuevo:
                        total_nuevos += 1
                    else:
                        total_actualizados += 1
                except Exception as e:
                    print(f"[Agente] Error guardando producto: {e}")

    duracion = int(time.time() - inicio)
    registrar_scraping(total_nuevos, total_actualizados, "vtex", duracion)

    estado_agente["en_ejecucion"]     = False
    estado_agente["ultima_ejecucion"] = datetime.now().isoformat()
    estado_agente["ciclos"]          += 1
    estado_agente["total_productos"] += total_nuevos

    print(f"[Agente] ✅ Completo — {total_nuevos} nuevos, {total_actualizados} actualizados ({duracion}s)")


_scheduler = None

def iniciar_agente():
    global _scheduler
    print(f"[Agente] Iniciando con {len(TIENDAS_VTEX)} tiendas VTEX · intervalo {INTERVALO_HORAS}h")
    t = threading.Thread(target=ejecutar_scraping_completo, daemon=True)
    t.start()
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        ejecutar_scraping_completo,
        trigger="interval",
        hours=INTERVALO_HORAS,
        id="scraping_precios",
    )
    _scheduler.start()
