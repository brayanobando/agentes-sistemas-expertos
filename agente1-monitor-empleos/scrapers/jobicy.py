import requests
from datetime import datetime
from config import FUENTES, TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}

def _detectar_tecnologias(texto: str, tags: list = None) -> list:
    texto_lower = texto.lower()
    detectadas = [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]
    if tags:
        detectadas += [t.strip() for t in tags if t.strip()]
    return list(set(detectadas))[:20]

def _parsear_salario(salario_str: str):
    """Intenta extraer min/max de strings como '80k-120k' o '$80,000'."""
    if not salario_str:
        return None, None
    import re
    numeros = re.findall(r'\d+\.?\d*', salario_str.replace(",", ""))
    valores = []
    for n in numeros:
        v = float(n)
        if v < 1000:
            v *= 1000  # convertir "80k" a 80000
        valores.append(int(v))
    if len(valores) >= 2:
        return min(valores), max(valores)
    elif len(valores) == 1:
        return valores[0], None
    return None, None

def scrape() -> list:
    """Obtiene ofertas desde la API de Jobicy."""
    ofertas = []
    try:
        resp = requests.get(FUENTES["jobicy"], headers=HEADERS, timeout=15)
        resp.raise_for_status()
        datos = resp.json()

        jobs = datos.get("jobs", []) if isinstance(datos, dict) else datos

        for item in jobs:
            titulo      = item.get("jobTitle", "") or item.get("title", "")
            empresa     = item.get("companyName", "") or item.get("company", "")
            descripcion = item.get("jobDescription", "") or item.get("description", "")
            url         = item.get("url") or item.get("jobGeo", "")
            ubicacion   = item.get("jobGeo", "Worldwide") or "Worldwide"
            tags        = item.get("jobIndustry", []) or []
            if isinstance(tags, str):
                tags = [tags]
            fecha_str   = item.get("pubDate", "") or item.get("publishedAt", "")
            salario_str = item.get("annualSalaryMin") or item.get("salary", "")

            try:
                if fecha_str:
                    fecha = datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
                else:
                    fecha = datetime.now()
            except Exception:
                fecha = datetime.now()

            salario_min, salario_max = None, None
            if item.get("annualSalaryMin"):
                salario_min = int(item["annualSalaryMin"])
            if item.get("annualSalaryMax"):
                salario_max = int(item["annualSalaryMax"])
            if salario_min is None and salario_str:
                salario_min, salario_max = _parsear_salario(str(salario_str))

            techs = _detectar_tecnologias(f"{titulo} {descripcion}", tags)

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
                "salario_min":       salario_min,
                "salario_max":       salario_max,
                "moneda":            item.get("salaryCurrency", "USD") or "USD",
                "url_oferta":        url,
                "fuente":            "Jobicy",
                "fecha_publicacion": fecha,
            })

        print(f"[Jobicy] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[Jobicy ERROR] {e}")
    return ofertas
