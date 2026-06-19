import os
from dotenv import load_dotenv

load_dotenv()

# Base de datos
DB_HOST     = os.getenv("DB_HOST", "localhost")
DB_PORT     = int(os.getenv("DB_PORT", 5439))
DB_NAME     = os.getenv("DB_NAME", "academica_db")
DB_USER     = os.getenv("DB_USER", "agente")
DB_PASSWORD = os.getenv("DB_PASSWORD", "agente123")

# Agente
INTERVALO_HORAS   = int(os.getenv("INTERVALO_HORAS", 6))
EMBEDDING_MODEL   = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
PAPERS_POR_TEMA   = int(os.getenv("PAPERS_POR_TEMA", 25))

# Web
WEB_PORT = int(os.getenv("WEB_PORT", 8001))

# URLs de las APIs académicas
ARXIV_URL            = "https://export.arxiv.org/api/query"
SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
OPENALEX_URL         = "https://api.openalex.org/works"
