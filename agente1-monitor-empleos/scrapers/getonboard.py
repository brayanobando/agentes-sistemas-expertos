import requests
from datetime import datetime
from config import TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}
URL     = "https://www.getonbrd.com/api/v0/jobs"

def _detectar_tecnologias(texto: str, tags: list = None) -> list:
    texto_lower = texto.lower()
    detectadas  = [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]
    if tags:
        detectadas += [t.strip() for t in tags if t.strip()]
    return list(set(detectadas))[:20]

def scrape() -> list:
    """Obtiene ofertas desde la API pública de Get on Board — empleos tech LATAM."""
    ofertas = []
    pagina  = 1
    max_pags = 4

    try:
        while pagina <= max_pags:
            params = {
                "per_page": 50,
                "page":     pagina,
                "expand":   ["company", "modality", "seniority"],
            }
            resp = requests.get(URL, params=params, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            # La API puede devolver lista directa o anidada en "data"
            jobs = data if isinstance(data, list) else data.get("data", [])
            if not jobs:
                break

            for item in jobs:
                # Atributos principales
                attrs = item.get("attributes", item)

                titulo      = attrs.get("title", "") or attrs.get("name", "")
                descripcion = attrs.get("description", "") or attrs.get("functions", "")
                url         = attrs.get("url", "") or attrs.get("link", "")
                fecha_str   = attrs.get("published_at", "") or attrs.get("created_at", "")

                # Empresa
                empresa = ""
                company = attrs.get("company", {}) or {}
                if isinstance(company, dict):
                    empresa = company.get("name", "") or company.get("attributes", {}).get("name", "")

                # Modalidad
                modality = attrs.get("modality", {}) or {}
                if isinstance(modality, dict):
                    modalidad = modality.get("name", "remoto").lower()
                else:
                    modalidad = "remoto"
                if "remote" in modalidad or "remot" in modalidad:
                    modalidad = "remoto"
                elif "hybrid" in modalidad or "híbri" in modalidad:
                    modalidad = "híbrido"
                else:
                    modalidad = "presencial"

                # Ubicación
                ubicacion = (attrs.get("country", "") or
                             attrs.get("location", "") or
                             attrs.get("remote_modality", "LATAM") or "LATAM")

                # Salario
                sal_min = attrs.get("min_salary") or attrs.get("salary_from")
                sal_max = attrs.get("max_salary") or attrs.get("salary_to")
                moneda  = attrs.get("currency", "USD") or "USD"

                # Tags/tecnologías
                tags = []
                for k in ("tag_list", "tags", "skills", "categories"):
                    v = attrs.get(k, [])
                    if isinstance(v, list):
                        tags += [str(t) for t in v]
                    elif isinstance(v, str):
                        tags += [t.strip() for t in v.split(",")]

                techs = _detectar_tecnologias(f"{titulo} {descripcion}", tags)

                try:
                    fecha = datetime.fromisoformat(
                        fecha_str.replace("Z", "+00:00")) if fecha_str else datetime.now()
                except Exception:
                    fecha = datetime.now()

                if not url or not titulo:
                    continue

                ofertas.append({
                    "titulo":            titulo,
                    "empresa":           empresa,
                    "ubicacion":         ubicacion,
                    "modalidad":         modalidad,
                    "tipo_contrato":     attrs.get("contract_type", "full-time") or "full-time",
                    "tecnologias":       techs,
                    "descripcion":       descripcion[:2000],
                    "salario_min":       int(sal_min) if sal_min else None,
                    "salario_max":       int(sal_max) if sal_max else None,
                    "moneda":            moneda,
                    "url_oferta":        url,
                    "fuente":            "GetOnBoard",
                    "fecha_publicacion": fecha,
                })

            if len(jobs) < 50:
                break
            pagina += 1

        print(f"[GetOnBoard] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[GetOnBoard ERROR] {e}")
    return ofertas
