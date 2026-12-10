"""Sentence-Transformers embedding generation service."""

import numpy as np
from sentence_transformers import SentenceTransformer

from app.core.config import settings


class EmbeddingService:
    """Generates normalized dense vector embeddings for text chunks and queries."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._model: SentenceTransformer | None = None

    def _get_model(self) -> SentenceTransformer:
        """Load the SentenceTransformer model lazily on first use."""
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Convert a list of texts into L2-normalized float32 embeddings."""
        if not texts:
            return np.empty((0, 0), dtype=np.float32)

        model = self._get_model()
        embeddings = model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(embeddings, dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        """Convert a single search query into a 2D normalized embedding array."""
        return self.embed_texts([query])


_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    """Return a shared EmbeddingService singleton so the model loads once."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
