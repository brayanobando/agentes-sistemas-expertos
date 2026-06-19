import requests
import xml.etree.ElementTree as ET
from datetime import date
from config import PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0 (research project)"}

# Redalyc expone un endpoint OAI-PMH estándar
OAI_URL    = "https://www.redalyc.org/oai/request"
SEARCH_URL = "https://www.redalyc.org/busquedaArticuloFiltros.oa"

# Namespaces OAI-PMH y Dublin Core
NS = {
    "oai":  "http://www.openarchives.org/OAI/2.0/",
    "dc":   "http://purl.org/dc/elements/1.1/",
    "oai_dc": "http://www.openarchives.org/OAI/2.0/oai_dc/",
}

def _scrape_oai(query: str, tema: str, n: int) -> list:
    """Obtiene papers via protocolo OAI-PMH de Redalyc."""
    papers = []
    try:
        params = {
            "verb":            "ListRecords",
            "metadataPrefix":  "oai_dc",
            "set":             "article",
        }
        resp = requests.get(OAI_URL, params=params, headers=HEADERS, timeout=25)
        resp.raise_for_status()

        root = ET.fromstring(resp.content)
        records = root.findall(".//oai:record", NS)

        query_words = query.lower().split()

        for record in records:
            if len(papers) >= n:
                break

            meta = record.find(".//oai_dc:dc", NS)
            if meta is None:
                continue

            titulo   = meta.findtext("dc:title",    "", NS).strip()
            resumen  = meta.findtext("dc:description", "", NS).strip()
            if not titulo:
                continue

            # Filtrar por relevancia al query
            texto_lower = f"{titulo} {resumen}".lower()
            if not any(w in texto_lower for w in query_words):
                continue

            autores   = [a.text.strip() for a in meta.findall("dc:creator", NS) if a.text][:10]
            fecha_str = meta.findtext("dc:date",      "", NS).strip()
            publisher = meta.findtext("dc:publisher", "", NS).strip()
            journal   = meta.findtext("dc:source",    "", NS).strip()
            idioma    = meta.findtext("dc:language",  "", NS).strip()
            subjects  = [s.text.strip() for s in meta.findall("dc:subject", NS) if s.text][:5]

            # URL e identificador
            ids = [i.text.strip() for i in meta.findall("dc:identifier", NS) if i.text]
            url     = next((i for i in ids if i.startswith("http")), "")
            url_pdf = next((i for i in ids if "pdf" in i.lower()), "")
            doi     = next((i.replace("https://doi.org/","").replace("http://doi.org/","")
                           for i in ids if "doi.org" in i), None)

            try:
                anio  = int(fecha_str[:4]) if fecha_str and len(fecha_str) >= 4 else None
                fecha = date(anio, 1, 1) if anio else None
            except Exception:
                anio, fecha = None, None

            if not url:
                continue

            papers.append({
                "titulo":            titulo,
                "autores":           autores,
                "resumen":           resumen[:2000],
                "anio":              anio,
                "doi":               doi,
                "url":               url,
                "url_pdf":           url_pdf,
                "fuente":            "Redalyc",
                "tema":              tema,
                "categorias":        subjects,
                "citas":             0,
                "journal":           journal or publisher,
                "fecha_publicacion": fecha,
            })

    except Exception as e:
        print(f"[Redalyc OAI ERROR]: {e}")
    return papers


def _scrape_search(query: str, tema: str, n: int) -> list:
    """Fallback: busca en el buscador web de Redalyc."""
    papers = []
    try:
        params = {
            "q":    query,
            "lang": "es",
        }
        resp = requests.get(
            f"https://www.redalyc.org/busquedaArticuloFiltros.oa?q={requests.utils.quote(query)}&lang=es",
            headers={**HEADERS, "Accept": "application/json"},
            timeout=20
        )
        if resp.ok and resp.headers.get("content-type","").startswith("application/json"):
            data  = resp.json()
            items = data.get("articuloList", []) or data.get("results", []) or []
            for item in items[:n]:
                titulo  = item.get("titulo", "") or item.get("title", "")
                if not titulo:
                    continue
                papers.append({
                    "titulo":            titulo,
                    "autores":           item.get("autores", []) or [],
                    "resumen":           (item.get("resumen") or item.get("abstract",""))[:2000],
                    "anio":              item.get("anio") or item.get("year"),
                    "doi":               item.get("doi") or None,
                    "url":               item.get("url") or item.get("link",""),
                    "url_pdf":           item.get("urlPdf",""),
                    "fuente":            "Redalyc",
                    "tema":              tema,
                    "categorias":        item.get("palabrasClave",[])[:5],
                    "citas":             0,
                    "journal":           item.get("revista",""),
                    "fecha_publicacion": None,
                })
    except Exception as e:
        print(f"[Redalyc Search ERROR]: {e}")
    return papers


def scrape(query: str, tema: str, max_results: int = None) -> list:
    """
    Busca papers en Redalyc — repositorio iberoamericano de revistas científicas.
    Usa OAI-PMH como método principal y búsqueda web como fallback.
    """
    n = max_results or PAPERS_POR_TEMA

    # Intentar OAI-PMH primero
    papers = _scrape_oai(query, tema, n)

    # Si OAI no dio resultados, intentar búsqueda web
    if not papers:
        papers = _scrape_search(query, tema, n)

    print(f"[Redalyc] '{query}' → {len(papers)} papers")
    return papers
