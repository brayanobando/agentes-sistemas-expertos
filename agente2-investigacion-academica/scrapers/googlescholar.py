"""
Scraper de Google Scholar usando la librería `scholarly`.
⚠️  Google no tiene API oficial. Este scraper puede ser bloqueado.
     Si falla, el sistema continúa con las otras 8 fuentes sin problemas.
"""
from datetime import date
from config import PAPERS_POR_TEMA

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers en Google Scholar vía librería scholarly."""
    papers = []
    n = max_results or min(PAPERS_POR_TEMA, 10)  # Scholar es lento, limitamos a 10

    try:
        from scholarly import scholarly, ProxyGenerator
    except ImportError:
        print("[GoogleScholar] Librería 'scholarly' no instalada. Ejecuta: pip install scholarly")
        return []

    try:
        resultados = scholarly.search_pubs(query)

        for i, item in enumerate(resultados):
            if i >= n:
                break
            try:
                bib   = item.get("bib", {}) or {}
                titulo = bib.get("title", "") or ""
                if not titulo:
                    continue

                resumen  = bib.get("abstract", "") or ""
                autores  = bib.get("author", []) or []
                if isinstance(autores, str):
                    autores = [a.strip() for a in autores.split(" and ")]
                anio_raw = bib.get("pub_year", "") or ""
                journal  = bib.get("venue", "") or bib.get("journal", "") or ""
                url      = item.get("pub_url", "") or ""
                url_pdf  = item.get("eprint_url", "") or ""
                citas    = int(item.get("num_citations", 0) or 0)

                try:
                    anio  = int(str(anio_raw)[:4]) if anio_raw else None
                    fecha = date(anio, 1, 1) if anio else None
                except Exception:
                    anio, fecha = None, None

                if not url:
                    continue

                papers.append({
                    "titulo":            titulo,
                    "autores":           autores[:10],
                    "resumen":           resumen[:2000],
                    "anio":              anio,
                    "doi":               None,
                    "url":               url,
                    "url_pdf":           url_pdf,
                    "fuente":            "GoogleScholar",
                    "tema":              tema,
                    "categorias":        [],
                    "citas":             citas,
                    "journal":           journal,
                    "fecha_publicacion": fecha,
                })
            except Exception as e:
                print(f"[GoogleScholar] Error en item: {e}")
                continue

        print(f"[GoogleScholar] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[GoogleScholar ERROR] query='{query}': {e} (Google puede estar bloqueando)")
    return papers
