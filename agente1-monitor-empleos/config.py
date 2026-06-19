import os
from dotenv import load_dotenv

load_dotenv()

# Base de datos
DB_HOST     = os.getenv("DB_HOST", "localhost")
DB_PORT     = int(os.getenv("DB_PORT", 5438))
DB_NAME     = os.getenv("DB_NAME", "empleos_db")
DB_USER     = os.getenv("DB_USER", "agente")
DB_PASSWORD = os.getenv("DB_PASSWORD", "agente123")

# Agente
INTERVALO_HORAS  = int(os.getenv("INTERVALO_HORAS", 2))
EMBEDDING_MODEL  = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# Web
WEB_PORT = int(os.getenv("WEB_PORT", 8000))

# Fuentes de scraping
FUENTES = {
    "remoteok":        "https://remoteok.com/api?tag=dev",
    "weworkremotely":  "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "jobicy":          "https://jobicy.com/api/v2/remote-jobs?industry=it-programming&count=50",
    "remotive":        "https://remotive.com/api/remote-jobs?category=software-dev&limit=100",
    "arbeitnow":       "https://www.arbeitnow.com/api/job-board-api",
    "himalayas":          "https://himalayas.app/jobs/api?limit=100",
    "findwork":           "https://findwork.dev/api/jobs/?remote=true&order_by=-date",
    "getonboard":         "https://www.getonbrd.com/api/v0/jobs",
    "vacantesdigitales":  "https://vacantesdigitales.co/empleos",
}

# Tecnologías a detectar (para normalización)
TECNOLOGIAS_CONOCIDAS = [
    "Python", "JavaScript", "TypeScript", "React", "Node.js", "Vue.js",
    "Angular", "Django", "FastAPI", "Flask", "PostgreSQL", "MySQL",
    "MongoDB", "Redis", "Docker", "Kubernetes", "AWS", "GCP", "Azure",
    "Go", "Rust", "Java", "PHP", "Ruby", "Swift", "Kotlin", "C#", ".NET",
    "GraphQL", "REST", "HTML", "CSS", "Linux", "Git", "Terraform",
]
