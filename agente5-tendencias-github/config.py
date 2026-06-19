import os
from dotenv import load_dotenv
load_dotenv()

DB_HOST     = os.getenv("DB_HOST", "localhost")
DB_PORT     = int(os.getenv("DB_PORT", 5441))
DB_NAME     = os.getenv("DB_NAME", "github_db")
DB_USER     = os.getenv("DB_USER", "agente")
DB_PASSWORD = os.getenv("DB_PASSWORD", "agente123")

INTERVALO_HORAS = int(os.getenv("INTERVALO_HORAS", 6))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
WEB_PORT        = int(os.getenv("WEB_PORT", 8003))
GITHUB_TOKEN    = os.getenv("GITHUB_TOKEN", "")

LENGUAJES_DEFAULT = [
    # Lenguajes originales
    "Python", "JavaScript", "TypeScript", "Go", "Rust",
    "Java", "C++", "Kotlin", "Swift", "PHP",
    # Lenguajes nuevos
    "Ruby", "C#", "Dart", "Shell", "Scala",
    "R", "Vue", "Elixir", "Lua", "Zig",
]

# Colores por lenguaje (para la UI) — colores oficiales de GitHub linguist
LENGUAJE_COLORES = {
    "Python":     "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Go":         "#00ADD8",
    "Rust":       "#dea584",
    "Java":       "#b07219",
    "C++":        "#f34b7d",
    "Kotlin":     "#A97BFF",
    "Swift":      "#F05138",
    "PHP":        "#4F5D95",
    "Ruby":       "#701516",
    "C#":         "#178600",
    "Dart":       "#00B4AB",
    "Shell":      "#89e051",
    "Scala":      "#c22d40",
    "R":          "#198CE7",
    "Vue":        "#41b883",
    "Elixir":     "#6e4a7e",
    "Lua":        "#000080",
    "Zig":        "#ec915c",
}
