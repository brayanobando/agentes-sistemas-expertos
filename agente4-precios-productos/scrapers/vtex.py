"""
Scraper VTEX genérico — funciona para cualquier tienda que use la plataforma VTEX.
Todas las tiendas VTEX exponen la misma API pública sin autenticación.
"""
import requests
import time

HEADERS = {
    "User-Agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/124.0.0.0 Safari/537.36",
    "Accept":          "application/json",
    "Accept-Language": "es-CO,es;q=0.9",
}

def scrape_vtex(query: str, categoria: str, dominio: str,
                nombre_tienda: str, max_items: int = 48) -> list:
    """
    Parámetros:
      dominio      — ej: 'www.exito.com'
      nombre_tienda — ej: 'Éxito'
    """
    productos = []
    base      = f"https://{dominio}"
    headers   = {**HEADERS, "Referer": f"{base}/"}

    try:
        url    = f"{base}/api/catalog_system/pub/products/search/{requests.utils.quote(query)}"
        params = {
            "_from": 0,
            "_to":   min(max_items - 1, 47),
            "O":     "OrderByScoreDESC",
        }
        resp = requests.get(url, headers=headers, params=params, timeout=15)
        resp.raise_for_status()
        items = resp.json()

        if not isinstance(items, list):
            # Algunos VTEX responden con ft= en vez de path
            url2 = f"{base}/api/catalog_system/pub/products/search"
            resp = requests.get(url2, headers=headers,
                                params={"ft": query, "_from": 0, "_to": min(max_items-1, 47)},
                                timeout=15)
            resp.raise_for_status()
            items = resp.json()
            if not isinstance(items, list):
                items = []

        for item in items:
            try:
                nombre = item.get("productName", "")[:600]
                if not nombre:
                    continue

                # linkText es el slug limpio del producto — más confiable que link
                # Funciona igual en todas las tiendas VTEX: {base}/{linkText}/p
                link_text = item.get("linkText", "").strip().strip("/")
                link_full = item.get("link", "").strip()

                if link_text:
                    url_prod = f"{base}/{link_text}/p"
                elif link_full.startswith("http"):
                    url_prod = link_full
                elif link_full.startswith("/"):
                    url_prod = f"{base}{link_full}"
                    if not url_prod.rstrip("/").endswith("/p"):
                        url_prod = url_prod.rstrip("/") + "/p"
                else:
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
                imgs      = item.get("items", [{}])[0].get("images", [])
                imagen    = imgs[0].get("imageUrl", "") if imgs else ""

                productos.append({
                    "nombre":          nombre,
                    "descripcion":     f"{nombre} {categoria}",
                    "categoria":       categoria,
                    "tienda":          nombre_tienda,
                    "url":             url_prod,
                    "imagen_url":      imagen,
                    "condicion":       "nuevo",
                    "precio":          precio,
                    "precio_original": precio_og,
                    "descuento_pct":   descuento,
                })
                time.sleep(0.03)

            except Exception:
                continue

    except Exception as e:
        print(f"[{nombre_tienda} ERROR] query='{query}': {e}")

    print(f"[{nombre_tienda}] {len(productos)} productos para '{query}'")
    return productos
