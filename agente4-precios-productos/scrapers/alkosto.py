"""
Scraper Alkosto Colombia — tienda de tecnología y electrodomésticos.
Usa la API de búsqueda interna basada en Elasticsearch.
"""
import requests
import json
import time
from bs4 import BeautifulSoup
import re

BASE = "https://www.alkosto.com"

HEADERS = {
    "User-Agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36",
    "Accept":          "application/json, text/html, */*",
    "Accept-Language": "es-CO,es;q=0.9",
    "Referer":         "https://www.alkosto.com/",
}

def _limpiar_precio(texto: str) -> float:
    solo = re.sub(r"[^\d]", "", texto or "")
    return float(solo) if solo else 0.0

def scrape(query: str, categoria: str, max_items: int = 30) -> list:
    productos = []

    # ── Método 1: API interna Elasticsearch ──────────────────────────────────
    try:
        resp = requests.get(
            f"{BASE}/search",
            headers={**HEADERS, "Accept": "text/html"},
            params={"text": query, "start": 0, "sz": min(max_items, 48)},
            timeout=15,
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # Buscar JSON embebido en window.__STATE__ o similar
        for sc in soup.find_all("script"):
            txt = sc.string or ""
            # Alkosto a veces embebe datos en window.digitalData o __STATE__
            if "digitalData" in txt or '"product"' in txt:
                try:
                    match = re.search(r'window\.digitalData\s*=\s*(\{.*?\});', txt, re.S)
                    if match:
                        dd = json.loads(match.group(1))
                        prods = dd.get("product") or dd.get("products") or []
                        for p in prods[:max_items]:
                            nombre = p.get("productInfo", {}).get("productName", "")[:600]
                            if not nombre:
                                continue
                            precio = float(p.get("price", {}).get("sellingPrice") or
                                           p.get("price", {}).get("basePrice") or 0)
                            if precio <= 0:
                                continue
                            url_prod = f"{BASE}/{p.get('productInfo', {}).get('productURL', '')}"
                            productos.append({
                                "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                                "categoria": categoria, "tienda": "Alkosto",
                                "url": url_prod, "imagen_url": "", "condicion": "nuevo",
                                "precio": precio, "precio_original": precio, "descuento_pct": 0,
                            })
                        if productos:
                            break
                except Exception:
                    pass

        # ── Método 2: JSON-LD ────────────────────────────────────────────────
        if not productos:
            for sc in soup.find_all("script", type="application/ld+json"):
                try:
                    obj = json.loads(sc.string or "")
                    items = []
                    if isinstance(obj, list):
                        items = obj
                    elif isinstance(obj, dict):
                        if obj.get("@type") == "ItemList":
                            items = [e.get("item", e) for e in obj.get("itemListElement", [])]
                        elif obj.get("@type") == "Product":
                            items = [obj]
                    for item in items:
                        nombre = (item.get("name") or "")[:600]
                        if not nombre:
                            continue
                        url_prod = item.get("url", "")
                        if not url_prod:
                            continue
                        offer  = item.get("offers") or {}
                        precio = 0.0
                        if isinstance(offer, dict):
                            precio = float(offer.get("price") or offer.get("lowPrice") or 0)
                        elif isinstance(offer, list) and offer:
                            precio = float(offer[0].get("price") or 0)
                        if precio <= 0:
                            continue
                        imgs   = item.get("image") or []
                        imagen = (imgs[0] if isinstance(imgs, list) and imgs else imgs) or ""
                        productos.append({
                            "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                            "categoria": categoria, "tienda": "Alkosto",
                            "url": url_prod, "imagen_url": str(imagen), "condicion": "nuevo",
                            "precio": precio, "precio_original": precio, "descuento_pct": 0,
                        })
                        if len(productos) >= max_items:
                            break
                    if productos:
                        break
                except Exception:
                    continue

        # ── Método 3: tarjetas HTML ──────────────────────────────────────────
        if not productos:
            tarjetas = (soup.select("li.product__list--item") or
                        soup.select(".js-tile-product") or
                        soup.select("[data-product-id]") or
                        soup.select("article"))
            for t in tarjetas[:max_items]:
                try:
                    nombre_el = (t.select_one("[class*='product-name']") or
                                 t.select_one("[class*='title']") or
                                 t.select_one("h2") or t.select_one("h3"))
                    nombre = nombre_el.get_text(strip=True)[:600] if nombre_el else ""
                    if not nombre:
                        continue
                    link_el  = t.select_one("a[href]")
                    href     = link_el["href"] if link_el else ""
                    url_prod = href if href.startswith("http") else BASE + href
                    precio_el = (t.select_one("[class*='price']") or
                                 t.select_one("[class*='Price']"))
                    precio = _limpiar_precio(precio_el.get_text()) if precio_el else 0.0
                    if precio <= 0:
                        continue
                    img_el = t.select_one("img")
                    imagen = (img_el.get("src") or img_el.get("data-src", "")) if img_el else ""
                    productos.append({
                        "nombre": nombre, "descripcion": f"{nombre} {categoria}",
                        "categoria": categoria, "tienda": "Alkosto",
                        "url": url_prod, "imagen_url": imagen, "condicion": "nuevo",
                        "precio": precio, "precio_original": precio, "descuento_pct": 0,
                    })
                except Exception:
                    continue

    except Exception as e:
        print(f"[Alkosto ERROR] query='{query}': {e}")

    time.sleep(0.8)
    print(f"[Alkosto] {len(productos)} productos para '{query}'")
    return productos
