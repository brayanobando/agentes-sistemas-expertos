import requests
from datetime import datetime
from config import TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}
URL     = "https://himalayas.app/jobs/api?limit=100"

def _detectar_tecnologias(texto: str, skills: list = None) -> list:
    texto_lower = texto.lower()
    detectadas  = [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]
    if skills:
        detectadas += [s.strip() for s in skills if s.strip()]
    return list(set(detectadas))[:20]

def _parsear_salario(item: dict):
    sal_min = item.get("salaryMin") or item.get("salary_min")
    sal_max = item.get("salaryMax") or item.get("salary_max")
    try:
        return (int(sal_min) if sal_min else None,
                int(sal_max) if sal_max else None)
    except Exception:
        return None, None

def scrape() -> list:
    """Obtiene ofertas desde la API de Himalayas."""
    ofertas = []
    try:
        resp = requests.get(URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        jobs = data.get("jobs", []) if isinstance(data, dict) else data

        for item in jobs:
            titulo      = item.get("title", "")
            empresa     = item.get("company", {}).get("name", "") if isinstance(item.get("company"), dict) else item.get("companyName", "")
            descripcion = item.get("description", "") or item.get("summary", "")
            url         = item.get("applicationLink", "") or item.get("url", "")
            skills      = item.get("skills", []) or []
            fecha_str   = item.get("publishedAt", "") or item.get("createdAt", "")
            ubicacion   = item.get("location", "Worldwide") or "Worldwide"
            sal_min, sal_max = _parsear_salario(item)
            moneda      = item.get("salaryCurrency", "USD") or "USD"

            try:
                fecha = datetime.fromisoformat(fecha_str.replace("Z", "+00:00")) if fecha_str else datetime.now()
            except Exception:
                fecha = datetime.now()

            techs = _detectar_tecnologias(f"{titulo} {descripcion}", skills)

            if not url:
                continue

            ofertas.append({
                "titulo":            titulo,
                "empresa":           empresa,
                "ubicacion":         ubicacion,
                "modalidad":         "remoto",
                "tipo_contrato":     item.get("jobType", "full-time") or "full-time",
                "tecnologias":       techs,
                "descripcion":       descripcion[:2000],
                "salario_min":       sal_min,
                "salario_max":       sal_max,
                "moneda":            moneda,
                "url_oferta":        url,
                "fuente":            "Himalayas",
                "fecha_publicacion": fecha,
            })

        print(f"[Himalayas] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[Himalayas ERROR] {e}")
    return ofertas
