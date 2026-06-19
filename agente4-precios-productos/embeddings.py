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

def generar_embedding(nombre: str, categoria: str = "", descripcion: str = "") -> np.ndarray:
    texto = f"{nombre} {categoria} {descripcion[:400]}".strip()
    return get_modelo().encode(texto, normalize_embeddings=True)

def generar_embedding_query(query: str) -> np.ndarray:
    return get_modelo().encode(query, normalize_embeddings=True)
