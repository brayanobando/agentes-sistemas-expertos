import requests
from datetime import date
from config import SEMANTIC_SCHOLAR_URL, PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0 (research project)"}

FIELDS = "title,authors,abstract,year,externalIds,url,openAccessPdf,publicationVenue,citationCount,fieldsOfStudy,publicationDate"

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers en Semantic Scholar."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "query":  query,
            "limit":  min(n, 100),
            "fields": FIELDS,
        }
        resp = requests.get(SEMANTIC_SCHOLAR_URL, params=params,
                            headers=HEADERS, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data", [])

        for item in items:
            titulo    = item.get("title", "") or ""
            resumen   = item.get("abstract", "") or ""
            anio      = item.get("year")
            citas     = item.get("citationCount", 0) or 0
            url       = item.get("url", "") or ""
            campos    = item.get("fieldsOfStudy", []) or []
            pub_date  = item.get("publicationDate")

            # DOI
            ext_ids = item.get("externalIds", {}) or {}
            doi     = ext_ids.get("DOI") or ext_ids.get("ArXiv")

            # Autores
            autores = [
                a.get("name", "") for a in (item.get("authors", []) or [])
            ][:10]

            # PDF
            pdf_info = item.get("openAccessPdf") or {}
            url_pdf  = pdf_info.get("url", "") if isinstance(pdf_info, dict) else ""

            # Journal
            venue   = item.get("publicationVenue") or {}
            journal = venue.get("name", "") if isinstance(venue, dict) else ""

            # Fecha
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
                "doi":               doi,
                "url":               url,
                "url_pdf":           url_pdf,
                "fuente":            "SemanticScholar",
                "tema":              tema,
                "categorias":        campos[:5],
                "citas":             citas,
                "journal":           journal,
                "fecha_publicacion": fecha,
            })

        print(f"[SemanticScholar] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[SemanticScholar ERROR] query='{query}': {e}")
    return papers
