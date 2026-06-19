"""
GitHub Trending — scraping de la página pública de tendencias.
No requiere token ni autenticación.
"""
import requests
from bs4 import BeautifulSoup
import time

BASE = "https://github.com"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

PERIODOS = ["daily", "weekly", "monthly"]

def _parsear_numero(texto: str) -> int:
    if not texto:
        return 0
    texto = texto.strip().replace(",", "").replace(" ", "")
    try:
        if texto.endswith("k"):
            return int(float(texto[:-1]) * 1000)
        return int(texto)
    except Exception:
        return 0

def scrape_trending(lenguaje: str = "", periodo: str = "daily") -> list:
    """Obtiene repositorios en tendencia. lenguaje='' para todos los lenguajes."""
    repos = []
    try:
        url = f"{BASE}/trending"
        if lenguaje:
            url += f"/{lenguaje.lower().replace(' ', '-').replace('+', 'plus').replace('#', 'sharp')}"
        url += f"?since={periodo}"

        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        articulos = soup.select("article.Box-row")
        for art in articulos:
            try:
                # Nombre completo del repo
                h2 = art.select_one("h2 a")
                if not h2:
                    continue
                href = h2.get("href", "").lstrip("/")
                partes = href.split("/")
                if len(partes) < 2:
                    continue
                propietario = partes[0]
                nombre      = partes[1]

                # Descripción
                desc_el = art.select_one("p")
                descripcion = desc_el.get_text(strip=True) if desc_el else ""

                # Lenguaje
                lang_el = art.select_one('[itemprop="programmingLanguage"]')
                lang = lang_el.get_text(strip=True) if lang_el else (lenguaje or None)

                # Estrellas
                star_links = art.select("a.Link--muted")
                estrellas = 0
                forks     = 0
                for lnk in star_links:
                    txt = lnk.get_text(strip=True)
                    href_lnk = lnk.get("href", "")
                    if "stargazers" in href_lnk:
                        estrellas = _parsear_numero(txt)
                    elif "forks" in href_lnk:
                        forks = _parsear_numero(txt)

                # Stars ganadas hoy
                # stars_hoy_el = art.select_one("span.d-inline-block.float-sm-right")

                repos.append({
                    "nombre":          nombre,
                    "propietario":     propietario,
                    "nombre_completo": f"{propietario}/{nombre}",
                    "descripcion":     descripcion,
                    "lenguaje":        lang,
                    "topics":          [],
                    "url":             f"{BASE}/{propietario}/{nombre}",
                    "url_clone":       f"{BASE}/{propietario}/{nombre}.git",
                    "estrellas":       estrellas,
                    "forks":           forks,
                    "watchers":        0,
                    "issues_abiertos": 0,
                    "licencia":        None,
                    "es_fork":         False,
                    "fuente":          f"trending_{periodo}",
                    "fecha_creacion_repo": None,
                    "fecha_actualizacion": None,
                })
            except Exception as e:
                print(f"[GitHubTrending] Error al parsear repo: {e}")

        time.sleep(1)

    except Exception as e:
        print(f"[GitHubTrending ERROR] lenguaje='{lenguaje}' periodo='{periodo}': {e}")

    print(f"[GitHubTrending] {len(repos)} repos trending ({lenguaje or 'todos'}/{periodo})")
    return repos
