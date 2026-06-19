"""
Scraper Ktronix Colombia — tienda especializada en tecnología.
Usa la API VTEX con parámetro ft= (fulltext search).
"""
import requests
import time
import json
from bs4 import BeautifulSoup

BASE = "https://www.ktronix.com"

HEADERS = {
    "User-Agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36",
    "Accept":          "application/json",
    "Accept-Language": "es-CO,es;q=0.9",
    "Referer":         "https://www.ktronix.com/",
}

def scrape(query: str, categoria: str, max_items: int = 30) -> list:
    productos = []

    # ── Método 1: VTEX API con ft= ───────────────────────────────────────────
    try:
        resp = requests.get(
            f"{BASE}/api/catalog_system/pub/products/search",
            headers=HEADERS,
            params={
                "ft":    query,
                "_from": 0,
                "_to":   min(max_items - 1, 47),
                "O":     "OrderByScoreDESC",
            },
            timeout=15,
        )
        resp.raise_for_status()
        items = resp.json()

        if isinstance(items, list) and items:
            for item in items[:max_items]:
                try:
                    nombre = item.get("productName", "")[:600]
                    if not nombre:
                        continue
                    link     = item.get("link") or item.get("linkText", "")
                    url_prod = f"{BASE}/{link}/p" if link and not link.startswith("http") else link
                    if not url_prod:
                        continue
                    precio = precio_og = 0.0
                    for sku in item.get("items", []):
                        for seller in sku.get("sellers", []):
                            co = seller.get("commertialOffer", {})
                            p  = float(co.get("Price", 0) or 0)
                            po = float(co.get("ListPrice", 0) or 0)
                            if p > 0:
                                precio    = p
                                precio_og = po if po >= p else p
                                break
                        if precio > 0:
                            break
                    if precio <= 0:
                        continue
                    descuento = round((1 - precio / precio_og) * 100) if precio_og > precio else 0
                    imgs   = item.get("items", [{}])[0].get("images", [])
                    imagen = imgs[0].get("imageUrl", "") if imgs else ""
                    productos.append({
                        "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                        "categoria": categoria, "tienda": "Ktronix",
                        "url": url_prod, "imagen_url": imagen, "condicion": "nuevo",
                        "precio": precio, "precio_original": precio_og, "descuento_pct": descuento,
                    })
                except Exception:
                    continue

            if productos:
                print(f"[Ktronix] {len(productos)} productos para '{query}' (VTEX ft)")
                return productos

    except Exception:
        pass

    # ── Método 2: VTEX API path-based ────────────────────────────────────────
    try:
        resp = requests.get(
            f"{BASE}/api/catalog_system/pub/products/search/{requests.utils.quote(query)}",
            headers=HEADERS,
            params={"_from": 0, "_to": min(max_items - 1, 47)},
            timeout=15,
        )
        resp.raise_for_status()
        items = resp.json()
        if isinstance(items, list):
            for item in items[:max_items]:
                nombre = item.get("productName", "")[:600]
                if not nombre:
                    continue
                link     = item.get("link") or item.get("linkText", "")
                url_prod = f"{BASE}/{link}/p" if link and not link.startswith("http") else link
                precio = precio_og = 0.0
                for sku in item.get("items", []):
                    for seller in sku.get("sellers", []):
                        co = seller.get("commertialOffer", {})
                        p  = float(co.get("Price", 0) or 0)
                        po = float(co.get("ListPrice", 0) or 0)
                        if p > 0:
                            precio = p
                            precio_og = po if po >= p else p
                            break
                    if precio > 0:
                        break
                if precio <= 0:
                    continue
                descuento = round((1 - precio / precio_og) * 100) if precio_og > precio else 0
                imgs   = item.get("items", [{}])[0].get("images", [])
                imagen = imgs[0].get("imageUrl", "") if imgs else ""
                productos.append({
                    "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                    "categoria": categoria, "tienda": "Ktronix",
                    "url": url_prod, "imagen_url": imagen, "condicion": "nuevo",
                    "precio": precio, "precio_original": precio_og, "descuento_pct": descuento,
                })
    except Exception as e:
        print(f"[Ktronix ERROR] query='{query}': {e}")

    # ── Método 3: scraping web con JSON-LD ───────────────────────────────────
    if not productos:
        try:
            resp = requests.get(
                f"{BASE}/",
                headers={**HEADERS, "Accept": "text/html"},
                params={"q": query},
                timeout=15,
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")
            for sc in soup.find_all("script", type="application/ld+json"):
                try:
                    obj = json.loads(sc.string or "")
                    items = []
                    if isinstance(obj, dict) and obj.get("@type") == "ItemList":
                        items = [e.get("item", {}) for e in obj.get("itemListElement", [])]
                    for item in items:
                        nombre = item.get("name", "")[:600]
                        if not nombre:
                            continue
                        url_prod = item.get("url", "")
                        offer = item.get("offers", {})
                        precio = float(offer.get("price", 0) if isinstance(offer, dict) else 0)
                        if precio <= 0:
                            continue
                        imgs   = item.get("image", [])
                        imagen = (imgs[0] if isinstance(imgs, list) and imgs else imgs) or ""
                        productos.append({
                            "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                            "categoria": categoria, "tienda": "Ktronix",
                            "url": url_prod, "imagen_url": str(imagen), "condicion": "nuevo",
                            "precio": precio, "precio_original": precio, "descuento_pct": 0,
                        })
                        if len(productos) >= max_items:
                            break
                except Exception:
                    continue
        except Exception as e:
            print(f"[Ktronix ERROR web] query='{query}': {e}")

    time.sleep(0.5)
    print(f"[Ktronix] {len(productos)} productos para '{query}'")
    return productos
