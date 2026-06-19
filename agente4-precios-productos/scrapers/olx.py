"""
Scraper Alkosto Colombia — reemplaza a OLX (cerró en Colombia).
Scraping web de alkosto.com usando BeautifulSoup.
"""
import requests
from bs4 import BeautifulSoup
import time
import re
import json

BASE = "https://www.alkosto.com"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-CO,es;q=0.9",
    "Referer": "https://www.alkosto.com/",
}

def _limpiar_precio(texto: str) -> float:
    if not texto:
        return 0.0
    solo = re.sub(r"[^\d]", "", texto)
    return float(solo) if solo else 0.0

def scrape(query: str, categoria: str, max_items: int = 30) -> list:
    productos = []
    try:
        url    = f"{BASE}/search"
        params = {"text": query, "start": 0}
        resp   = requests.get(url, headers=HEADERS, params=params, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # Intentar extraer JSON de datos de producto embebido en la página
        scripts = soup.find_all("script", type="application/ld+json")
        for sc in scripts:
            try:
                data = json.loads(sc.string or "")
                if isinstance(data, dict) and data.get("@type") == "ItemList":
                    for elem in data.get("itemListElement", []):
                        item = elem.get("item", {})
                        nombre = item.get("name", "")[:600]
                        if not nombre:
                            continue
                        url_prod = item.get("url", "")
                        precio   = 0.0
                        offer    = item.get("offers", {})
                        if isinstance(offer, dict):
                            precio = float(offer.get("price", 0) or 0)
                        elif isinstance(offer, list) and offer:
                            precio = float(offer[0].get("price", 0) or 0)
                        if precio <= 0:
                            continue
                        imagen = ""
                        imgs = item.get("image", [])
                        if isinstance(imgs, list) and imgs:
                            imagen = imgs[0]
                        elif isinstance(imgs, str):
                            imagen = imgs

                        productos.append({
                            "nombre":          nombre,
                            "descripcion":     f"{nombre} {categoria}",
                            "categoria":       categoria,
                            "tienda":          "Alkosto",
                            "url":             url_prod,
                            "imagen_url":      imagen,
                            "condicion":       "nuevo",
                            "precio":          precio,
                            "precio_original": precio,
                            "descuento_pct":   0,
                        })
                        if len(productos) >= max_items:
                            break
            except Exception:
                continue

        # Fallback: parsear tarjetas HTML directamente
        if not productos:
            tarjetas = (soup.select("li.product__list--item") or
                        soup.select(".product-card") or
                        soup.select("article.product"))
            for t in tarjetas[:max_items]:
                try:
                    nombre_el = (t.select_one("h2.product__information--name") or
                                 t.select_one(".product-title") or
                                 t.select_one("h2"))
                    nombre = nombre_el.get_text(strip=True)[:600] if nombre_el else ""
                    if not nombre:
                        continue

                    link_el  = t.select_one("a")
                    href     = link_el["href"] if link_el else ""
                    url_prod = href if href.startswith("http") else BASE + href

                    precio_el = (t.select_one(".price") or
                                 t.select_one("[class*='price']") or
                                 t.select_one(".product__price"))
                    precio = _limpiar_precio(precio_el.get_text()) if precio_el else 0.0
                    if precio <= 0:
                        continue

                    img_el = t.select_one("img")
                    imagen = img_el.get("src") or img_el.get("data-src", "") if img_el else ""

                    productos.append({
                        "nombre":          nombre,
                        "descripcion":     f"{nombre} {categoria}",
                        "categoria":       categoria,
                        "tienda":          "Alkosto",
                        "url":             url_prod,
                        "imagen_url":      imagen,
                        "condicion":       "nuevo",
                        "precio":          precio,
                        "precio_original": precio,
                        "descuento_pct":   0,
                    })
                except Exception:
                    continue

        time.sleep(1)

    except Exception as e:
        print(f"[Alkosto ERROR] query='{query}': {e}")

    print(f"[Alkosto] {len(productos)} productos para '{query}'")
    return productos
