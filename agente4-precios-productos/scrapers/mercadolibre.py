"""
Scraper MercadoLibre Colombia — API oficial con sesión y cookies reales.
"""
import requests
import time
import json

API_URL  = "https://api.mercadolibre.com/sites/MCO/search"
HOME_URL = "https://www.mercadolibre.com.co"

HEADERS_WEB = {
    "User-Agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36",
    "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-CO,es;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection":      "keep-alive",
}

HEADERS_API = {
    "User-Agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36",
    "Accept":          "application/json, text/plain, */*",
    "Accept-Language": "es-CO,es;q=0.9",
    "Referer":         "https://listado.mercadolibre.com.co/",
    "Origin":          "https://listado.mercadolibre.com.co",
}

_session = None

def _get_session() -> requests.Session:
    global _session
    if _session is None:
        _session = requests.Session()
        try:
            _session.get(HOME_URL, headers=HEADERS_WEB, timeout=10)
            time.sleep(0.5)
        except Exception:
            pass
    return _session

def scrape(query: str, categoria: str, max_items: int = 50) -> list:
    productos = []
    session   = _get_session()
    offset    = 0
    limit     = min(50, max_items)

    while len(productos) < max_items:
        try:
            resp = session.get(
                API_URL,
                headers=HEADERS_API,
                params={
                    "q":      query,
                    "limit":  limit,
                    "offset": offset,
                },
                timeout=15,
            )
            if resp.status_code == 403:
                # Renovar sesión y reintentar una vez
                _session = None
                session  = _get_session()
                time.sleep(2)
                resp = session.get(
                    API_URL,
                    headers=HEADERS_API,
                    params={"q": query, "limit": limit, "offset": offset},
                    timeout=15,
                )
            resp.raise_for_status()
            data  = resp.json()
            items = data.get("results", [])
            if not items:
                break

            for item in items:
                precio    = float(item.get("price") or 0)
                precio_og = float(item.get("original_price") or precio)
                if precio <= 0:
                    continue
                if precio_og < precio:
                    precio_og = precio
                descuento = round((1 - precio / precio_og) * 100) if precio_og > precio else 0

                thumbnail = item.get("thumbnail", "")
                if thumbnail:
                    thumbnail = thumbnail.replace("I.jpg", "O.jpg")  # imagen más grande

                productos.append({
                    "nombre":          item.get("title", "")[:600],
                    "descripcion":     f"{item.get('title','')} {categoria}",
                    "categoria":       categoria,
                    "tienda":          "MercadoLibre",
                    "url":             item.get("permalink", ""),
                    "imagen_url":      thumbnail,
                    "condicion":       item.get("condition", "nuevo"),
                    "precio":          precio,
                    "precio_original": precio_og,
                    "descuento_pct":   descuento,
                })

            offset += limit
            if len(items) < limit:
                break
            time.sleep(0.8)

        except Exception as e:
            print(f"[MercadoLibre ERROR] query='{query}': {e}")
            break

    print(f"[MercadoLibre] {len(productos)} productos para '{query}'")
    return productos
