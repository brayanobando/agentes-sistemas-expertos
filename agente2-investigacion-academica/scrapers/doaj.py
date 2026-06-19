import requests
from datetime import date
from config import PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0"}
URL     = "https://doaj.org/api/search/articles"

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca en DOAJ — directorio de revistas de acceso abierto verificadas."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "q":        query,
            "pageSize": min(n, 100),
            "page":     1,
            "sort":     "relevance",
        }
        resp = requests.get(f"{URL}/{requests.utils.quote(query)}",
                            params={"pageSize": min(n,100), "page":1},
                            headers=HEADERS, timeout=20)
        if not resp.ok:
            # Intentar con endpoint alternativo
            resp = requests.get(
                f"https://doaj.org/api/search/articles/{requests.utils.quote(query)}",
                headers=HEADERS, timeout=20
            )
            resp.raise_for_status()

        items = resp.json().get("results", [])

        for item in items:
            bibjson = item.get("bibjson", {}) or {}
            titulo  = bibjson.get("title", "") or ""
            if not titulo:
                continue

            resumen  = bibjson.get("abstract", "") or ""
            doi_list = [i.get("id","") for i in (bibjson.get("identifier",[]) or []) if i.get("type","").lower()=="doi"]
            doi      = doi_list[0] if doi_list else None

            # URL
            links    = bibjson.get("link", []) or []
            url      = next((l.get("url","") for l in links if l.get("type")=="fulltext"), "")
            url_pdf  = next((l.get("url","") for l in links if "pdf" in l.get("type","").lower()), "")
            if not url and doi:
                url = f"https://doi.org/{doi}"

            journal_info = bibjson.get("journal", {}) or {}
            journal      = journal_info.get("title", "") or ""

            autores = [
                f"{a.get('name','')}".strip()
                for a in (bibjson.get("author", []) or [])
            ][:10]

            # Fecha
            anio = bibjson.get("year")
            try:
                anio  = int(anio) if anio else None
                month = bibjson.get("month")
                fecha = date(anio, int(month) if month else 1, 1) if anio else None
            except Exception:
                fecha = None

            keywords = [k.get("term","") for k in (bibjson.get("keywords",[]) or [])][:5]

            papers.append({
                "titulo":            titulo,
                "autores":           autores,
                "resumen":           resumen[:2000],
                "anio":              anio,
                "doi":               doi,
                "url":               url,
                "url_pdf":           url_pdf,
                "fuente":            "DOAJ",
                "tema":              tema,
                "categorias":        keywords,
                "citas":             0,
                "journal":           journal,
                "fecha_publicacion": fecha,
            })

        print(f"[DOAJ] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[DOAJ ERROR] query='{query}': {e}")
    return papers
