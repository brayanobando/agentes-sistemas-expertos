import requests
from datetime import datetime
from config import TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}
URL     = "https://www.arbeitnow.com/api/job-board-api"

def _detectar_tecnologias(texto: str, tags: list = None) -> list:
    texto_lower = texto.lower()
    detectadas  = [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]
    if tags:
        detectadas += [t.strip() for t in tags if t.strip()]
    return list(set(detectadas))[:20]

def scrape() -> list:
    """Obtiene ofertas desde la API de Arbeitnow."""
    ofertas  = []
    pagina   = 1
    max_pags = 3  # máximo 3 páginas (≈75 ofertas)

    try:
        while pagina <= max_pags:
            resp = requests.get(f"{URL}?page={pagina}", headers=HEADERS, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            jobs = data.get("data", [])
            if not jobs:
                break

            for item in jobs:
                titulo      = item.get("title", "")
                empresa     = item.get("company_name", "")
                descripcion = item.get("description", "")
                url         = item.get("url", "")
                tags        = item.get("tags", []) or []
                fecha_ts    = item.get("created_at")
                remoto      = item.get("remote", False)

                try:
                    fecha = datetime.fromtimestamp(fecha_ts) if fecha_ts else datetime.now()
                except Exception:
                    fecha = datetime.now()

                modalidad = "remoto" if remoto else "presencial"
                techs     = _detectar_tecnologias(f"{titulo} {descripcion}", tags)

                if not url:
                    continue

                ofertas.append({
                    "titulo":            titulo,
                    "empresa":           empresa,
                    "ubicacion":         item.get("location", "Europa") or "Europa",
                    "modalidad":         modalidad,
                    "tipo_contrato":     "full-time",
                    "tecnologias":       techs,
                    "descripcion":       descripcion[:2000],
                    "salario_min":       None,
                    "salario_max":       None,
                    "moneda":            "EUR",
                    "url_oferta":        url,
                    "fuente":            "Arbeitnow",
                    "fecha_publicacion": fecha,
                })

            # Si hay menos de 25 resultados ya no hay más páginas
            if len(jobs) < 25:
                break
            pagina += 1

        print(f"[Arbeitnow] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[Arbeitnow ERROR] {e}")
    return ofertas
