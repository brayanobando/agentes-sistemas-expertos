import requests
from datetime import date
from config import OPENALEX_URL, PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0 (mailto:research@example.com)"}

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers en OpenAlex (completamente gratuito, sin API key)."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "search":       query,
            "per-page":     min(n, 50),
            "sort":         "publication_date:desc",
            "filter":       "is_oa:true",
            "select":       "id,title,authorships,abstract_inverted_index,publication_year,doi,primary_location,open_access,cited_by_count,concepts,publication_date",
        }
        resp = requests.get(OPENALEX_URL, params=params,
                            headers=HEADERS, timeout=20)
        resp.raise_for_status()
        data  = resp.json()
        items = data.get("results", [])

        for item in items:
            titulo = item.get("title", "") or ""
            anio   = item.get("publication_year")
            citas  = item.get("cited_by_count", 0) or 0
            doi    = item.get("doi", "")
            if doi:
                doi = doi.replace("https://doi.org/", "")
            pub_date = item.get("publication_date")

            # Reconstruir resumen desde índice invertido
            inv_index = item.get("abstract_inverted_index") or {}
            resumen   = _reconstruir_resumen(inv_index)

            # Autores
            autores = [
                a.get("author", {}).get("display_name", "")
                for a in (item.get("authorships", []) or [])
            ][:10]

            # URL y PDF
            loc     = item.get("primary_location") or {}
            url     = loc.get("landing_page_url", "") or item.get("id", "")
            url_pdf = loc.get("pdf_url", "") or ""
            source  = loc.get("source") or {}
            journal = source.get("display_name", "") if isinstance(source, dict) else ""

            # Conceptos/categorías
            conceptos = [
                c.get("display_name", "")
                for c in (item.get("concepts", []) or [])[:5]
            ]

            try:
                fecha = date.fromisoformat(pub_date) if pub_date else None
            except Exception:
                fecha = None

            if not titulo:
                continue

            papers.append({
                "titulo":            titulo,
                "autores":           autores,
                "resumen":           resumen,
                "anio":              anio,
                "doi":               doi or None,
                "url":               url,
                "url_pdf":           url_pdf,
                "fuente":            "OpenAlex",
                "tema":              tema,
                "categorias":        conceptos,
                "citas":             citas,
                "journal":           journal,
                "fecha_publicacion": fecha,
            })

        print(f"[OpenAlex] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[OpenAlex ERROR] query='{query}': {e}")
    return papers

def _reconstruir_resumen(inv_index: dict) -> str:
    """Reconstruye el texto del resumen desde el índice invertido de OpenAlex."""
    if not inv_index:
        return ""
    try:
        palabras = {}
        for palabra, posiciones in inv_index.items():
            for pos in posiciones:
                palabras[pos] = palabra
        return " ".join(palabras[i] for i in sorted(palabras))
    except Exception:
        return ""
