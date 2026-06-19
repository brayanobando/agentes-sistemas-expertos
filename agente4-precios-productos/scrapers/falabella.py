"""
Scraper Falabella Colombia — extrae __NEXT_DATA__ JSON embebido en la página de búsqueda.
Más robusto que la API interna que bloquea con 403.
"""
import requests
import json
import time
from bs4 import BeautifulSoup

BASE = "https://www.falabella.com.co"

HEADERS = {
    "User-Agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36",
    "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-CO,es;q=0.9,en;q=0.8",
    "Referer":         "https://www.falabella.com.co/",
}

def _extraer_precio(prod: dict) -> tuple[float, float]:
    """Extrae precio actual y precio original de la estructura de Falabella."""
    precio = precio_og = 0.0
    # prices puede ser lista o dict
    prices = prod.get("prices") or prod.get("price") or []
    if isinstance(prices, list):
        for p in prices:
            tipo  = p.get("type", "")
            valor = 0.0
            # El valor puede estar en distintos niveles
            raw = p.get("originalPrice") or p.get("price") or p.get("value") or 0
            try:
                valor = float(str(raw).replace(",", "").replace("$", "").strip() or 0)
            except Exception:
                pass
            if tipo in ("offerPrice", "cmrPrice") and valor > 0 and precio == 0:
                precio = valor
            if tipo == "normalPrice" and valor > 0:
                precio_og = valor
        if precio == 0 and precio_og > 0:
            precio = precio_og
    elif isinstance(prices, (int, float)):
        precio = precio_og = float(prices)
    if precio_og < precio:
        precio_og = precio
    return precio, precio_og

def scrape(query: str, categoria: str, max_items: int = 40) -> list:
    productos = []
    session   = requests.Session()
    try:
        # Visita inicial para cookies
        session.get(BASE, headers=HEADERS, timeout=10)
        time.sleep(0.6)
    except Exception:
        pass

    page = 1
    while len(productos) < max_items:
        try:
            url  = f"{BASE}/falabella-co/search"
            resp = session.get(
                url,
                headers=HEADERS,
                params={"Ntt": query, "page": page},
                timeout=15,
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")

            # ── Método 1: __NEXT_DATA__ (Next.js) ──────────────────────────
            next_script = soup.find("script", id="__NEXT_DATA__")
            if next_script and next_script.string:
                try:
                    data      = json.loads(next_script.string)
                    # Navegar la estructura hasta los productos
                    page_props = data.get("props", {}).get("pageProps", {})
                    results    = (page_props.get("results") or
                                  page_props.get("searchResults") or
                                  page_props.get("products") or [])
                    # A veces están más adentro
                    if not results:
                        search = page_props.get("search", {}) or {}
                        results = search.get("results") or search.get("products") or []
                    if not results:
                        catalog = page_props.get("catalog", {}) or {}
                        results = catalog.get("results") or []

                    for prod in results[:max_items]:
                        nombre = (prod.get("displayName") or prod.get("name") or
                                  prod.get("title") or "")[:600]
                        if not nombre:
                            continue
                        slug     = prod.get("url") or prod.get("pdpUrl") or prod.get("slug") or ""
                        url_prod = slug if slug.startswith("http") else f"{BASE}{slug}"
                        if not url_prod or url_prod == BASE:
                            continue
                        precio, precio_og = _extraer_precio(prod)
                        if precio <= 0:
                            continue
                        descuento = round((1 - precio / precio_og) * 100) if precio_og > precio else 0
                        imgs = prod.get("medias") or prod.get("images") or prod.get("media") or []
                        imagen = ""
                        if isinstance(imgs, list) and imgs:
                            img0  = imgs[0]
                            imagen = img0.get("url") or img0.get("src") or str(img0) if isinstance(img0, dict) else str(img0)
                        productos.append({
                            "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                            "categoria": categoria, "tienda": "Falabella",
                            "url": url_prod, "imagen_url": imagen, "condicion": "nuevo",
                            "precio": precio, "precio_original": precio_og, "descuento_pct": descuento,
                        })
                    if results:
                        page += 1
                        time.sleep(0.8)
                        continue
                except Exception:
                    pass

            # ── Método 2: JSON-LD ───────────────────────────────────────────
            for sc in soup.find_all("script", type="application/ld+json"):
                try:
                    obj = json.loads(sc.string or "")
                    items = []
                    if isinstance(obj, dict):
                        if obj.get("@type") == "ItemList":
                            items = [e.get("item", {}) for e in obj.get("itemListElement", [])]
                        elif obj.get("@type") == "Product":
                            items = [obj]
                    for item in items:
                        nombre = item.get("name", "")[:600]
                        if not nombre:
                            continue
                        url_prod = item.get("url", "")
                        offer    = item.get("offers", {})
                        precio   = float(offer.get("price", 0) if isinstance(offer, dict) else 0)
                        if precio <= 0:
                            continue
                        imgs   = item.get("image", [])
                        imagen = (imgs[0] if isinstance(imgs, list) and imgs else imgs) or ""
                        productos.append({
                            "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                            "categoria": categoria, "tienda": "Falabella",
                            "url": url_prod, "imagen_url": str(imagen), "condicion": "nuevo",
                            "precio": precio, "precio_original": precio, "descuento_pct": 0,
                        })
                except Exception:
                    continue
            break  # Salir si ningún método encontró resultados estructurados

        except Exception as e:
            print(f"[Falabella ERROR] query='{query}': {e}")
            break

    print(f"[Falabella] {len(productos)} productos para '{query}'")
    return productos
