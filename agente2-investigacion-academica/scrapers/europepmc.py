import requests
from datetime import date
from config import PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0"}
URL     = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers en Europe PMC — repositorio europeo de ciencias."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "query":       f"{query} AND OPEN_ACCESS:y",
            "format":      "json",
            "pageSize":    min(n, 50),
            "sort":        "CITED desc",
            "resulttype":  "core",
        }
        resp = requests.get(URL, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        items = resp.json().get("resultList", {}).get("result", [])

        for item in items:
            titulo  = item.get("title", "") or ""
            if not titulo:
                continue

            resumen  = item.get("abstractText", "") or ""
            pmid     = item.get("pmid", "")
            doi      = item.get("doi", "") or None
            anio_str = item.get("pubYear", "")
            journal  = item.get("journalTitle", "") or ""
            citas    = int(item.get("citedByCount", 0) or 0)

            # Autores
            autores_raw = item.get("authorString", "") or ""
            autores = [a.strip() for a in autores_raw.split(",") if a.strip()][:10]

            # URL
            if doi:
                url = f"https://doi.org/{doi}"
            elif pmid:
                url = f"https://europepmc.org/article/MED/{pmid}"
            else:
                url = ""

            # PDF
            url_pdf = ""
            if item.get("isOpenAccess") == "Y" and pmid:
                url_pdf = f"https://europepmc.org/articles/PMC{item.get('pmcid','').replace('PMC','')}?pdf=render"

            try:
                anio  = int(anio_str) if anio_str else None
                fecha = date(anio, 1, 1) if anio else None
            except Exception:
                anio, fecha = None, None

            papers.append({
                "titulo":            titulo,
                "autores":           autores,
                "resumen":           resumen[:2000],
                "anio":              anio,
                "doi":               doi,
                "url":               url,
                "url_pdf":           url_pdf,
                "fuente":            "EuropePMC",
                "tema":              tema,
                "categorias":        [],
                "citas":             citas,
                "journal":           journal,
                "fecha_publicacion": fecha,
            })

        print(f"[EuropePMC] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[EuropePMC ERROR] query='{query}': {e}")
    return papers
