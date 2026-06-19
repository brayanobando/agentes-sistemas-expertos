"""
GitHub Search API — repositorios con más estrellas por lenguaje.
Límite sin token: 60 req/hora. Con token: 5000 req/hora.
"""
import requests
import time
from datetime import datetime, timedelta
from config import GITHUB_TOKEN

BASE = "https://api.github.com"

def _headers():
    h = {"Accept": "application/vnd.github+json",
         "User-Agent": "GitHubTrendsBot/1.0"}
    if GITHUB_TOKEN:
        h["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return h

def _parsear_repo(item: dict, fuente: str = "search_api") -> dict:
    licencia = None
    if item.get("license") and isinstance(item["license"], dict):
        licencia = item["license"].get("spdx_id") or item["license"].get("name")

    return {
        "nombre":            item.get("name", ""),
        "propietario":       (item.get("owner") or {}).get("login", ""),
        "nombre_completo":   item.get("full_name", ""),
        "descripcion":       item.get("description") or "",
        "lenguaje":          item.get("language"),
        "topics":            item.get("topics", []),
        "url":               item.get("html_url", ""),
        "url_clone":         item.get("clone_url", ""),
        "estrellas":         item.get("stargazers_count", 0),
        "forks":             item.get("forks_count", 0),
        "watchers":          item.get("watchers_count", 0),
        "issues_abiertos":   item.get("open_issues_count", 0),
        "licencia":          licencia,
        "es_fork":           item.get("fork", False),
        "fuente":            fuente,
        "fecha_creacion_repo":  item.get("created_at"),
        "fecha_actualizacion":  item.get("updated_at"),
    }

def scrape_por_lenguaje(lenguaje: str, max_items: int = 100) -> list:
    """Retorna repos con más estrellas para el lenguaje dado creados en el último año."""
    repos   = []
    page    = 1
    hace_un_anio = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
    query   = f"language:{lenguaje} stars:>50 created:>{hace_un_anio}"

    while len(repos) < max_items:
        try:
            resp = requests.get(
                f"{BASE}/search/repositories",
                headers=_headers(),
                params={
                    "q":        query,
                    "sort":     "stars",
                    "order":    "desc",
                    "per_page": min(100, max_items - len(repos)),
                    "page":     page,
                },
                timeout=15,
            )
            if resp.status_code == 403:
                print(f"[GitHub Search] Rate limit alcanzado para {lenguaje}. Espera 60s.")
                time.sleep(60)
                continue
            resp.raise_for_status()
            data  = resp.json()
            items = data.get("items", [])
            if not items:
                break
            for item in items:
                repos.append(_parsear_repo(item, "search_api"))
            page += 1
            if len(items) < 100:
                break
            time.sleep(1.2)  # respetar rate limit
        except Exception as e:
            print(f"[GitHub Search ERROR] {lenguaje}: {e}")
            break

    print(f"[GitHub Search] {len(repos)} repos para lenguaje '{lenguaje}'")
    return repos
