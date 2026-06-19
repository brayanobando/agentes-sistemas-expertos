import requests
from datetime import date
from config import PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0 (mailto:research@example.com)"}
URL     = "https://api.crossref.org/works"

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers en CrossRef — la mayor BD de DOIs del mundo."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "query":            query,
            "rows":             min(n, 50),
            "sort":             "relevance",
            "order":            "desc",
            "filter":           "type:journal-article",
            "select":           "DOI,title,author,abstract,published,URL,container-title,is-referenced-by-count,subject",
        }
        resp = requests.get(URL, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        items = resp.json().get("message", {}).get("items", [])

        for item in items:
            titulos = item.get("title", [])
            titulo  = titulos[0].strip() if titulos else ""
            if not titulo:
                continue

            resumen = item.get("abstract", "") or ""
            # Limpiar tags JATS del resumen
            import re
            resumen = re.sub(r"<[^>]+>", "", resumen).strip()

            doi    = item.get("DOI", "") or ""
            url    = item.get("URL", f"https://doi.org/{doi}")
            citas  = item.get("is-referenced-by-count", 0) or 0
            sujetos= item.get("subject", []) or []

            journal_list = item.get("container-title", [])
            journal      = journal_list[0] if journal_list else ""

            autores = []
            for a in (item.get("author", []) or []):
                nombre = f"{a.get('given','')} {a.get('family','')}".strip()
                if nombre:
                    autores.append(nombre)

            # Fecha de publicación
            pub = item.get("published", {}) or {}
            parts = pub.get("date-parts", [[]])[0] if pub.get("date-parts") else []
            anio  = parts[0] if parts else None
            try:
                if len(parts) >= 3:
                    fecha = date(parts[0], parts[1], parts[2])
                elif len(parts) >= 1:
                    fecha = date(parts[0], 1, 1)
                else:
                    fecha = None
            except Exception:
                fecha = None

            papers.append({
                "titulo":            titulo,
                "autores":           autores[:10],
                "resumen":           resumen[:2000],
                "anio":              anio,
                "doi":               doi or None,
                "url":               url,
                "url_pdf":           "",
                "fuente":            "CrossRef",
                "tema":              tema,
                "categorias":        sujetos[:5],
                "citas":             citas,
                "journal":           journal,
                "fecha_publicacion": fecha,
            })

        print(f"[CrossRef] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[CrossRef ERROR] query='{query}': {e}")
    return papers
