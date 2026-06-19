"""
Scraper Éxito Colombia — reemplaza a Linio (cerró).
Usa la API VTEX de exito.com, que es pública y no requiere autenticación.
"""
import requests
import time
import re

BASE = "https://www.exito.com"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "es-CO,es;q=0.9",
    "Referer": "https://www.exito.com/",
}

def scrape(query: str, categoria: str, max_items: int = 40) -> list:
    productos = []
    try:
        # VTEX search API
        url = f"{BASE}/api/catalog_system/pub/products/search/{requests.utils.quote(query)}"
        params = {
            "_from": 0,
            "_to":   min(max_items - 1, 47),
            "O":     "OrderByScoreDESC",
        }
        resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
        resp.raise_for_status()
        items = resp.json()

        if not isinstance(items, list):
            raise ValueError(f"Respuesta inesperada: {type(items)}")

        for item in items:
            try:
                nombre = item.get("productName", "")[:600]
                if not nombre:
                    continue

                # URL del producto
                link = item.get("link") or item.get("linkText", "")
                url_prod = f"{BASE}/{link}/p" if link and not link.startswith("http") else link
                if not url_prod:
                    continue

                # Precio desde los SKUs disponibles
                precio = 0.0
                precio_og = 0.0
                items_sku = item.get("items", [])
                for sku in items_sku:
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

                descuento = 0
                if precio_og > precio:
                    descuento = round((1 - precio / precio_og) * 100)

                # Imagen
                imagen = ""
                if items_sku:
                    imgs = items_sku[0].get("images", [])
                    if imgs:
                        imagen = imgs[0].get("imageUrl", "")

                productos.append({
                    "nombre":          nombre,
                    "descripcion":     f"{nombre} {categoria}",
                    "categoria":       categoria,
                    "tienda":          "Éxito",
                    "url":             url_prod,
                    "imagen_url":      imagen,
                    "condicion":       "nuevo",
                    "precio":          precio,
                    "precio_original": precio_og,
                    "descuento_pct":   descuento,
                })
                time.sleep(0.05)

            except Exception:
                continue

    except Exception as e:
        print(f"[Éxito ERROR] query='{query}': {e}")

    print(f"[Éxito] {len(productos)} productos para '{query}'")
    return productos
