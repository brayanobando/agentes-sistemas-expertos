import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from config import FUENTES, TECNOLOGIAS_CONOCIDAS

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobMonitorBot/1.0)"}

def _detectar_tecnologias(texto: str) -> list:
    texto_lower = texto.lower()
    return [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]

def scrape() -> list:
    """Obtiene ofertas desde el RSS de WeWorkRemotely."""
    ofertas = []
    try:
        resp = requests.get(FUENTES["weworkremotely"], headers=HEADERS, timeout=15)
        resp.raise_for_status()

        root = ET.fromstring(resp.content)
        channel = root.find("channel")
        if channel is None:
            return []

        for item in channel.findall("item"):
            titulo_raw = item.findtext("title", "").strip()
            link       = item.findtext("link", "").strip()
            descripcion= item.findtext("description", "").strip()
            pub_date   = item.findtext("pubDate", "").strip()
            region     = item.findtext("{https://weworkremotely.com}region", "Worldwide")

            # El título tiene formato "Empresa: Título del puesto"
            if ":" in titulo_raw:
                partes  = titulo_raw.split(":", 1)
                empresa = partes[0].strip()
                titulo  = partes[1].strip()
            else:
                empresa = "Desconocida"
                titulo  = titulo_raw

            try:
                fecha = parsedate_to_datetime(pub_date) if pub_date else datetime.now()
            except Exception:
                fecha = datetime.now()

            techs = _detectar_tecnologias(f"{titulo} {descripcion}")

            ofertas.append({
                "titulo":            titulo,
                "empresa":           empresa,
                "ubicacion":         region or "Remoto",
                "modalidad":         "remoto",
                "tipo_contrato":     "full-time",
                "tecnologias":       techs,
                "descripcion":       descripcion[:2000],
                "salario_min":       None,
                "salario_max":       None,
                "moneda":            "USD",
                "url_oferta":        link,
                "fuente":            "WeWorkRemotely",
                "fecha_publicacion": fecha,
            })

        print(f"[WeWorkRemotely] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[WeWorkRemotely ERROR] {e}")
    return ofertas
