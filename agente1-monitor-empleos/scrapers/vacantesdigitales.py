import requests
from bs4 import BeautifulSoup
from datetime import datetime
from config import TECNOLOGIAS_CONOCIDAS

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "es-CO,es;q=0.9",
}
BASE_URL   = "https://vacantesdigitales.co"
SEARCH_URL = f"{BASE_URL}/empleos"

def _detectar_tecnologias(texto: str) -> list:
    texto_lower = texto.lower()
    return [t for t in TECNOLOGIAS_CONOCIDAS if t.lower() in texto_lower]

def _parsear_oferta(card, base_url: str) -> dict | None:
    """Extrae los datos de una card de oferta del HTML."""
    try:
        # Título
        titulo_el = (card.find("h2") or card.find("h3") or
                     card.find(class_=lambda c: c and "title" in c.lower()))
        titulo = titulo_el.get_text(strip=True) if titulo_el else ""
        if not titulo:
            return None

        # Empresa
        empresa_el = card.find(class_=lambda c: c and any(
            w in (c or "").lower() for w in ["company", "empresa", "employer"]))
        empresa = empresa_el.get_text(strip=True) if empresa_el else ""

        # URL
        link_el = card.find("a", href=True)
        if not link_el:
            return None
        href = link_el["href"]
        url  = href if href.startswith("http") else f"{base_url}{href}"

        # Descripción / extracto
        desc_el = card.find(class_=lambda c: c and any(
            w in (c or "").lower() for w in ["description", "excerpt", "summary", "desc"]))
        descripcion = desc_el.get_text(strip=True) if desc_el else card.get_text(separator=" ", strip=True)[:500]

        # Modalidad
        texto_completo = card.get_text().lower()
        if any(w in texto_completo for w in ["remoto", "remote", "teletrabajo"]):
            modalidad = "remoto"
        elif any(w in texto_completo for w in ["híbrido", "hibrido", "hybrid"]):
            modalidad = "híbrido"
        else:
            modalidad = "presencial"

        # Ubicación
        ubicacion_el = card.find(class_=lambda c: c and any(
            w in (c or "").lower() for w in ["location", "ubicacion", "city", "lugar"]))
        ubicacion = ubicacion_el.get_text(strip=True) if ubicacion_el else "Colombia"

        techs = _detectar_tecnologias(f"{titulo} {descripcion}")

        return {
            "titulo":            titulo,
            "empresa":           empresa,
            "ubicacion":         ubicacion or "Colombia",
            "modalidad":         modalidad,
            "tipo_contrato":     "full-time",
            "tecnologias":       techs,
            "descripcion":       descripcion[:2000],
            "salario_min":       None,
            "salario_max":       None,
            "moneda":            "COP",
            "url_oferta":        url,
            "fuente":            "VacantesDigitales",
            "fecha_publicacion": datetime.now(),
        }
    except Exception:
        return None

def scrape() -> list:
    """Raspa ofertas de Vacantes Digitales — portal colombiano de empleo tech."""
    ofertas = []
    pagina  = 1
    max_pags = 5

    try:
        while pagina <= max_pags:
            url = f"{SEARCH_URL}?page={pagina}" if pagina > 1 else SEARCH_URL
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()

            soup  = BeautifulSoup(resp.text, "lxml")

            # Buscar cards de ofertas con diferentes selectores comunes
            cards = (soup.find_all(class_=lambda c: c and any(
                         w in (c or "").lower() for w in
                         ["job-card", "oferta", "vacancy", "listing", "position", "job-item"]))
                     or soup.find_all("article")
                     or soup.select(".jobs-list li, .vacantes li, ul.ofertas li"))

            if not cards:
                # Último intento: buscar cualquier <a> que parezca oferta
                links = soup.find_all("a", href=lambda h: h and (
                    "/empleo/" in h or "/oferta/" in h or "/vacante/" in h or "/job/" in h))
                for link in links[:30]:
                    titulo = link.get_text(strip=True)
                    href   = link["href"]
                    url_o  = href if href.startswith("http") else f"{BASE_URL}{href}"
                    if titulo and url_o:
                        ofertas.append({
                            "titulo":            titulo,
                            "empresa":           "",
                            "ubicacion":         "Colombia",
                            "modalidad":         "presencial",
                            "tipo_contrato":     "full-time",
                            "tecnologias":       _detectar_tecnologias(titulo),
                            "descripcion":       titulo,
                            "salario_min":       None,
                            "salario_max":       None,
                            "moneda":            "COP",
                            "url_oferta":        url_o,
                            "fuente":            "VacantesDigitales",
                            "fecha_publicacion": datetime.now(),
                        })
                break

            nuevas_en_pagina = 0
            for card in cards:
                oferta = _parsear_oferta(card, BASE_URL)
                if oferta:
                    ofertas.append(oferta)
                    nuevas_en_pagina += 1

            if nuevas_en_pagina == 0:
                break
            pagina += 1

        print(f"[VacantesDigitales] {len(ofertas)} ofertas obtenidas")
    except Exception as e:
        print(f"[VacantesDigitales ERROR] {e}")
    return ofertas
