import requests
from datetime import date
from config import PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0"}
# SciELO API — repositorio latinoamericano de ciencia
URL_SEARCH = "https://search.scielo.org/api/v2/article"

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers en SciELO — repositorio iberoamericano de ciencia."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "q":       query,
            "count":   min(n, 50),
            "from":    0,
            "output":  "json",
            "lang":    "en,es,pt",
        }
        resp = requests.get(URL_SEARCH, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        data  = resp.json()
        items = data.get("articles", []) or data.get("hits", {}).get("hits", [])

        # Manejar dos formatos posibles de respuesta
        if not items:
            # Intentar con la API de artículos directamente
            resp2 = requests.get(
                "https://articlemeta.scielo.org/api/v1/article/identifiers/",
                params={"collection": "scl,col,arg,esp,prt,ven,bol,bra,chl,cri,cub,ecu,mex,pry,per,uru",
                        "from": "2020-01-01", "subject_area": "Applied Social Sciences"},
                headers=HEADERS, timeout=15
            )
            if resp2.ok:
                items = resp2.json().get("objects", [])[:n]

        for item in items:
            # Compatibilidad con diferentes estructuras
            titulo   = (item.get("title", {}) or {})
            if isinstance(titulo, dict):
                titulo = titulo.get("en") or titulo.get("es") or titulo.get("pt") or next(iter(titulo.values()), "")
            titulo = str(titulo).strip() if titulo else ""
            if not titulo:
                continue

            resumen_raw = item.get("abstract", {}) or {}
            if isinstance(resumen_raw, dict):
                resumen = resumen_raw.get("en") or resumen_raw.get("es") or resumen_raw.get("pt") or next(iter(resumen_raw.values()), "")
            else:
                resumen = str(resumen_raw)

            doi     = item.get("doi", "") or None
            pid     = item.get("pid", "") or item.get("code", "")
            url     = f"https://www.scielo.org/article/{pid}" if pid else (f"https://doi.org/{doi}" if doi else "")
            url_pdf = item.get("pdf_url", "") or ""

            autores_raw = item.get("authors", []) or []
            autores = []
            for a in autores_raw[:10]:
                if isinstance(a, dict):
                    autores.append(f"{a.get('given_names','')} {a.get('surname','')}".strip())
                else:
                    autores.append(str(a))

            journal   = item.get("journal_title", "") or item.get("source", "") or ""
            anio_raw  = item.get("publication_year", "") or item.get("year", "")
            try:
                anio  = int(str(anio_raw)[:4]) if anio_raw else None
                fecha = date(anio, 1, 1) if anio else None
            except Exception:
                anio, fecha = None, None

            keywords = item.get("keywords", []) or []
            if isinstance(keywords, dict):
                keywords = list(keywords.values())
                if keywords and isinstance(keywords[0], list):
                    keywords = keywords[0]

            if not url:
                continue

            papers.append({
                "titulo":            titulo,
                "autores":           autores,
                "resumen":           str(resumen)[:2000],
                "anio":              anio,
                "doi":               doi,
                "url":               url,
                "url_pdf":           url_pdf,
                "fuente":            "SciELO",
                "tema":              tema,
                "categorias":        [str(k) for k in keywords[:5]],
                "citas":             0,
                "journal":           journal,
                "fecha_publicacion": fecha,
            })

        print(f"[SciELO] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[SciELO ERROR] query='{query}': {e}")
    return papers
