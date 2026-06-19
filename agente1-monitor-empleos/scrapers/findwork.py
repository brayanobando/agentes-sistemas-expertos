import requests
from datetime import datetime
from config import TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}
URL     = "https://findwork.dev/api/jobs/?remote=true&order_by=-date"

def _detectar_tecnologias(texto: str, keywords: list = None) -> list:
    texto_lower = texto.lower()
    detectadas  = [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]
    if keywords:
        detectadas += [k.strip() for k in keywords if k.strip()]
    return list(set(detectadas))[:20]

def scrape() -> list:
    """Obtiene ofertas desde la API de FindWork."""
    ofertas = []
    try:
        resp = requests.get(URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        jobs = data.get("results", []) if isinstance(data, dict) else []

        for item in jobs:
            titulo      = item.get("role", "")
            empresa     = item.get("company_name", "")
            descripcion = item.get("text", "") or ""
            url         = item.get("url", "") or item.get("absolute_url", "")
            keywords    = item.get("keywords", []) or []
            fecha_str   = item.get("date_posted", "")
            ubicacion   = item.get("location", "Remote") or "Remote"

            try:
                fecha = datetime.fromisoformat(fecha_str.replace("Z", "+00:00")) if fecha_str else datetime.now()
            except Exception:
                fecha = datetime.now()

            techs = _detectar_tecnologias(f"{titulo} {descripcion}", keywords)

            if not url:
                continue

            ofertas.append({
                "titulo":            titulo,
                "empresa":           empresa,
                "ubicacion":         ubicacion,
                "modalidad":         "remoto",
                "tipo_contrato":     "full-time",
                "tecnologias":       techs,
                "descripcion":       descripcion[:2000],
                "salario_min":       None,
                "salario_max":       None,
                "moneda":            "USD",
                "url_oferta":        url,
                "fuente":            "FindWork",
                "fecha_publicacion": fecha,
            })

        print(f"[FindWork] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[FindWork ERROR] {e}")
    return ofertas
