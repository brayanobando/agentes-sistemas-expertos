import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from config import ARXIV_URL, PAPERS_POR_TEMA

HEADERS = {"User-Agent": "AcademicResearchBot/1.0 (research project)"}
NS = {
    "atom":    "http://www.w3.org/2005/Atom",
    "arxiv":   "http://arxiv.org/schemas/atom",
    "opensearch": "http://a9.com/-/spec/opensearch/1.1/",
}

def scrape(query: str, tema: str, max_results: int = None) -> list:
    """Busca papers en ArXiv para un query dado."""
    papers = []
    n = max_results or PAPERS_POR_TEMA
    try:
        params = {
            "search_query": f"all:{query}",
            "start":        0,
            "max_results":  n,
            "sortBy":       "submittedDate",
            "sortOrder":    "descending",
        }
        resp = requests.get(ARXIV_URL, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()

        root = ET.fromstring(resp.content)

        for entry in root.findall("atom:entry", NS):
            titulo    = (entry.findtext("atom:title", "", NS) or "").replace("\n", " ").strip()
            resumen   = (entry.findtext("atom:summary", "", NS) or "").replace("\n", " ").strip()
            arxiv_id  = (entry.findtext("atom:id", "", NS) or "").strip()
            published = entry.findtext("atom:published", "", NS) or ""
            doi_el    = entry.find("arxiv:doi", NS)
            doi       = doi_el.text.strip() if doi_el is not None else None
            journal_el= entry.find("arxiv:journal_ref", NS)
            journal   = journal_el.text.strip() if journal_el is not None else ""

            autores = [
                a.findtext("atom:name", "", NS).strip()
                for a in entry.findall("atom:author", NS)
            ]

            categorias = [
                c.get("term", "")
                for c in entry.findall("atom:category", NS)
            ]

            # URL PDF
            url_pdf = ""
            for link in entry.findall("atom:link", NS):
                if link.get("title") == "pdf":
                    url_pdf = link.get("href", "")
                    break

            try:
                fecha = datetime.fromisoformat(published.replace("Z", "+00:00")) if published else None
                anio  = fecha.year if fecha else None
            except Exception:
                fecha, anio = None, None

            if not titulo or not arxiv_id:
                continue

            papers.append({
                "titulo":            titulo,
                "autores":           autores[:10],
                "resumen":           resumen,
                "anio":              anio,
                "doi":               doi,
                "url":               arxiv_id,
                "url_pdf":           url_pdf,
                "fuente":            "ArXiv",
                "tema":              tema,
                "categorias":        categorias[:5],
                "citas":             0,
                "journal":           journal,
                "fecha_publicacion": fecha.date() if fecha else None,
            })

        print(f"[ArXiv] '{query}' → {len(papers)} papers")
    except Exception as e:
        print(f"[ArXiv ERROR] query='{query}': {e}")
    return papers
