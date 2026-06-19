import requests
from datetime import datetime
from config import FUENTES, TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}

def _detectar_tecnologias(texto: str) -> list:
    texto_lower = texto.lower()
    return [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]

def scrape() -> list:
    """Obtiene ofertas desde la API JSON de RemoteOK."""
    ofertas = []
    try:
        resp = requests.get(FUENTES["remoteok"], headers=HEADERS, timeout=15)
        resp.raise_for_status()
        datos = resp.json()

        for item in datos:
            if not isinstance(item, dict) or "position" not in item:
                continue

            titulo      = item.get("position", "")
            empresa     = item.get("company", "")
            descripcion = item.get("description", "")
            tags        = item.get("tags", []) or []
            url         = item.get("url") or f"https://remoteok.com/remote-jobs/{item.get('id','')}"
            fecha_str   = item.get("date", "")

            try:
                fecha = datetime.fromisoformat(fecha_str.replace("Z", "+00:00")) if fecha_str else datetime.now()
            except Exception:
                fecha = datetime.now()

            # Tecnologías desde tags + texto
            techs = list(set(
                [t.strip() for t in tags if t.strip()] +
                _detectar_tecnologias(f"{titulo} {descripcion}")
            ))
            techs = [t for t in techs if len(t) > 1][:20]

            # Salario
            salario_min = item.get("salary_min") or item.get("salary") or None
            salario_max = item.get("salary_max") or None

            ofertas.append({
                "titulo":            titulo,
                "empresa":           empresa,
                "ubicacion":         "Remoto",
                "modalidad":         "remoto",
                "tipo_contrato":     "full-time",
                "tecnologias":       techs,
                "descripcion":       descripcion,
                "salario_min":       int(salario_min) if salario_min else None,
                "salario_max":       int(salario_max) if salario_max else None,
                "moneda":            "USD",
                "url_oferta":        url,
                "fuente":            "RemoteOK",
                "fecha_publicacion": fecha,
            })

        print(f"[RemoteOK] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[RemoteOK ERROR] {e}")
    return ofertas
