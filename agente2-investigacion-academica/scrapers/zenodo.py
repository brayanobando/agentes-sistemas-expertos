import requests
from datetime import date
from config import PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0"}
URL     = "https://zenodo.org/api/records"

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers/datasets en Zenodo — repositorio abierto del CERN."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "q":      query,
            "size":   min(n, 50),
            "sort":   "mostrecent",
            "type":   "publication",
            "subtype":"article",
            "access_right": "open",
        }
        resp = requests.get(URL, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        items = resp.json().get("hits", {}).get("hits", [])

        for item in items:
            meta    = item.get("metadata", {}) or {}
            titulo  = meta.get("title", "") or ""
            if not titulo:
                continue

            resumen  = meta.get("description", "") or ""
            # Limpiar HTML del resumen
            import re
            resumen  = re.sub(r"<[^>]+>", "", resumen).strip()

            doi      = meta.get("doi", "") or item.get("doi", "") or None
            url      = item.get("links", {}).get("html", "") or f"https://zenodo.org/record/{item.get('id','')}"
            url_pdf  = item.get("links", {}).get("pdf", "") or ""
            journal  = meta.get("journal", {}).get("title", "") if isinstance(meta.get("journal"), dict) else ""
            citas    = 0

            # Autores
            autores = [
                c.get("name", "") for c in (meta.get("creators", []) or [])
            ][:10]

            # Fecha
            fecha_str = meta.get("publication_date", "") or ""
            try:
                fecha = date.fromisoformat(fecha_str[:10]) if fecha_str else None
                anio  = fecha.year if fecha else None
            except Exception:
                fecha, anio = None, None

            # Categorías/keywords
            keywords = meta.get("keywords", []) or []

            papers.append({
                "titulo":            titulo,
                "autores":           autores,
                "resumen":           resumen[:2000],
                "anio":              anio,
                "doi":               doi,
                "url":               url,
                "url_pdf":           url_pdf,
                "fuente":            "Zenodo",
                "tema":              tema,
                "categorias":        keywords[:5],
                "citas":             citas,
                "journal":           journal,
                "fecha_publicacion": fecha,
            })

        print(f"[Zenodo] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[Zenodo ERROR] query='{query}': {e}")
    return papers
