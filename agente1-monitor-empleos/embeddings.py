from sentence_transformers import SentenceTransformer
from config import EMBEDDING_MODEL
import numpy as np

_modelo = None

def get_modelo() -> SentenceTransformer:
    global _modelo
    if _modelo is None:
        print(f"[Embeddings] Cargando modelo {EMBEDDING_MODEL}...")
        _modelo = SentenceTransformer(EMBEDDING_MODEL)
        print("[Embeddings] Modelo listo.")
    return _modelo

def generar_embedding(titulo: str, empresa: str = "", descripcion: str = "") -> np.ndarray:
    """Genera un vector de 384 dimensiones para una oferta."""
    texto = f"{titulo} {empresa} {descripcion[:500]}".strip()
    modelo = get_modelo()
    vector = modelo.encode(texto, normalize_embeddings=True)
    return vector

def generar_embedding_query(query: str) -> np.ndarray:
    """Genera un vector para una búsqueda de usuario."""
    modelo = get_modelo()
    return modelo.encode(query, normalize_embeddings=True)
