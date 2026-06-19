"""
GitHub Topics API — repositorios destacados por tema/topic.
"""
import requests
import time
from config import GITHUB_TOKEN
from scrapers.github_search import _headers, _parsear_repo

BASE = "https://api.github.com"

TOPICS_DEFAULT = [
    # IA y datos
    "machine-learning",
    "artificial-intelligence",
    "deep-learning",
    "data-science",
    "computer-vision",
    "natural-language-processing",
    "llm",
    # Desarrollo web y móvil
    "web-development",
    "frontend",
    "backend",
    "api",
    "mobile",
    # Infraestructura y DevOps
    "devops",
    "docker",
    "kubernetes",
    "cloud",
    "cli",
    # Seguridad
    "cybersecurity",
    "hacking",
    # Otras áreas
    "game-development",
    "robotics",
    "database",
    "open-source",
    "blockchain",
]

def scrape_por_topic(topic: str, max_items: int = 50) -> list:
    repos = []
    try:
        resp = requests.get(
            f"{BASE}/search/repositories",
            headers={**_headers(), "Accept": "application/vnd.github.mercy-preview+json"},
            params={
                "q":        f"topic:{topic} stars:>100",
                "sort":     "stars",
                "order":    "desc",
                "per_page": min(100, max_items),
            },
            timeout=15,
        )
        if resp.status_code == 403:
            print(f"[GitHub Topics] Rate limit. Espera 60s.")
            time.sleep(60)
            return repos
        resp.raise_for_status()
        items = resp.json().get("items", [])
        for item in items:
            r = _parsear_repo(item, f"topic_{topic}")
            if not r.get("topics"):
                r["topics"] = [topic]
            repos.append(r)
        time.sleep(1)
    except Exception as e:
        print(f"[GitHub Topics ERROR] topic='{topic}': {e}")

    print(f"[GitHub Topics] {len(repos)} repos para topic '{topic}'")
    return repos
