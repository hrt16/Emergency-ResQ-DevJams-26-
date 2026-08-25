"""
Sentence-Transformers embedding wrapper used by both the ChromaDB indexer
and query-time retrieval. Lazily loads the model once per process with offline fallback.
"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from typing import Any

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


@lru_cache
def get_embedding_model() -> Any:
    try:
        from sentence_transformers import SentenceTransformer
        logger.info("Loading embedding model: {}", settings.embedding_model)
        return SentenceTransformer(settings.embedding_model)
    except Exception as exc:
        logger.warning("SentenceTransformer model unavailable ({}), falling back to deterministic edge hashing", exc)
        return None


def _hash_embed(text: str, dim: int = 384) -> list[float]:
    """Deterministic hash-based dense vector for offline/testing fallback."""
    vec = [0.0] * dim
    words = text.lower().split()
    for word in words:
        h = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        vec[idx] += 1.0
    norm = sum(x * x for x in vec) ** 0.5
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts, returning a list of float vectors."""
    model = get_embedding_model()
    if model is not None:
        try:
            vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            return vectors.tolist()
        except Exception as exc:
            logger.warning("Model inference failed ({}), using fallback vector", exc)
    return [_hash_embed(t) for t in texts]


def embed_query(text: str) -> list[float]:
    """Embed a single query string. bge models recommend an instruction prefix for queries."""
    prefixed = f"Represent this sentence for searching relevant passages: {text}"
    return embed_texts([prefixed])[0]

