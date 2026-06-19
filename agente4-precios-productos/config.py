import os
from dotenv import load_dotenv
load_dotenv()

DB_HOST     = os.getenv("DB_HOST", "localhost")
DB_PORT     = int(os.getenv("DB_PORT", 5440))
DB_NAME     = os.getenv("DB_NAME", "precios_db")
DB_USER     = os.getenv("DB_USER", "agente")
DB_PASSWORD = os.getenv("DB_PASSWORD", "agente123")

INTERVALO_HORAS  = int(os.getenv("INTERVALO_HORAS", 4))
EMBEDDING_MODEL  = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
WEB_PORT         = int(os.getenv("WEB_PORT", 8002))

# Tiendas habilitadas
TIENDAS = ["MercadoLibre", "Linio", "OLX"]

# Categorías de búsqueda — palabras cortas y simples para mejor compatibilidad VTEX
CATEGORIAS_DEFAULT = [
    # Computadores
    {"nombre": "Laptops y Computadores", "query": "laptop"},
    {"nombre": "Laptops y Computadores", "query": "portatil"},
    {"nombre": "Laptops y Computadores", "query": "computador"},
    # Celulares y tablets
    {"nombre": "Celulares",              "query": "celular"},
    {"nombre": "Celulares",              "query": "smartphone"},
    {"nombre": "Tablets",                "query": "tablet"},
    {"nombre": "Tablets",                "query": "ipad"},
    # Audio
    {"nombre": "Audífonos",              "query": "audifonos"},
    {"nombre": "Audífonos",              "query": "auriculares"},
    {"nombre": "Parlantes",              "query": "parlante"},
    {"nombre": "Parlantes",              "query": "bocina"},
    # Pantallas
    {"nombre": "Televisores",            "query": "televisor"},
    {"nombre": "Televisores",            "query": "pantalla"},
    {"nombre": "Monitores",              "query": "monitor"},
    # Consolas y videojuegos
    {"nombre": "Consolas",               "query": "playstation"},
    {"nombre": "Consolas",               "query": "xbox"},
    {"nombre": "Consolas",               "query": "nintendo"},
    {"nombre": "Videojuegos",            "query": "videojuego"},
    # Accesorios tech
    {"nombre": "Teclados y Mouse",       "query": "teclado"},
    {"nombre": "Teclados y Mouse",       "query": "mouse"},
    {"nombre": "Smartwatches",           "query": "smartwatch"},
    {"nombre": "Cámaras",                "query": "camara"},
    {"nombre": "Impresoras",             "query": "impresora"},
    # Electrodomésticos grandes
    {"nombre": "Neveras",                "query": "nevera"},
    {"nombre": "Lavadoras",              "query": "lavadora"},
    {"nombre": "Aires Acondicionados",   "query": "aire acondicionado"},
    # Electrodomésticos pequeños
    {"nombre": "Electrodomésticos",      "query": "licuadora"},
    {"nombre": "Electrodomésticos",      "query": "microondas"},
    {"nombre": "Electrodomésticos",      "query": "freidora"},
    {"nombre": "Electrodomésticos",      "query": "cafetera"},
]
