import requests
from datetime import datetime
from config import TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}
URL     = "https://remotive.com/api/remote-jobs?category=software-dev&limit=100"

def _detectar_tecnologias(texto: str, tags: list = None) -> list:
    texto_lower = texto.lower()
    detectadas  = [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]
    if tags:
        detectadas += [t.strip() for t in tags if t.strip()]
    return list(set(detectadas))[:20]

def scrape() -> list:
    """Obtiene ofertas desde la API de Remotive."""
    ofertas = []
    try:
        resp = requests.get(URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        jobs = resp.json().get("jobs", [])

        for item in jobs:
            titulo      = item.get("title", "")
            empresa     = item.get("company_name", "")
            descripcion = item.get("description", "")
            url         = item.get("url", "")
            tags        = item.get("tags", []) or []
            fecha_str   = item.get("publication_date", "")
            categoria   = item.get("job_type", "full_time")

            try:
                fecha = datetime.fromisoformat(fecha_str.replace("Z", "+00:00")) if fecha_str else datetime.now()
            except Exception:
                fecha = datetime.now()

            tipo = "full-time" if "full" in categoria else "part-time" if "part" in categoria else categoria

            techs = _detectar_tecnologias(f"{titulo} {descripcion}", tags)

            if not url:
                continue

            ofertas.append({
                "titulo":            titulo,
                "empresa":           empresa,
                "ubicacion":         item.get("candidate_required_location", "Worldwide") or "Worldwide",
                "modalidad":         "remoto",
                "tipo_contrato":     tipo,
                "tecnologias":       techs,
                "descripcion":       descripcion[:2000],
                "salario_min":       None,
                "salario_max":       None,
                "moneda":            "USD",
                "url_oferta":        url,
                "fuente":            "Remotive",
                "fecha_publicacion": fecha,
            })

        print(f"[Remotive] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[Remotive ERROR] {e}")
    return ofertas
