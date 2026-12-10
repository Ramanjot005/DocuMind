"""FAISS vector store for saving and searching document chunk embeddings."""

import json
from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings
from app.services.text_chunker import TextChunk


class FAISSVectorStore:
    """Stores normalized embeddings in a FAISS IndexFlatIP alongside JSON metadata."""

    def __init__(self, faiss_dir: Path | None = None) -> None:
        self.faiss_dir = Path(faiss_dir) if faiss_dir else settings.faiss_dir_path
        self.faiss_dir.mkdir(parents=True, exist_ok=True)

        self.index_path = self.faiss_dir / "index.faiss"
        self.metadata_path = self.faiss_dir / "metadata.json"

        self.index: faiss.IndexFlatIP | None = None
        self.metadata: list[dict] = []
        self._load_from_disk()

    @property
    def total_chunks(self) -> int:
        """Return the number of indexed chunks currently stored."""
        if self.index is None:
            return 0
        return int(self.index.ntotal)

    def _load_from_disk(self) -> None:
        """Load an existing FAISS index and metadata file if both are present."""
        if self.index_path.exists() and self.metadata_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))

            if self.index.ntotal != len(self.metadata):
                raise ValueError(
                    "FAISS index count does not match metadata count. "
                    "Clear backend/storage/faiss_indexes and re-upload documents."
                )

    def _save_to_disk(self) -> None:
        """Persist the FAISS index and chunk metadata to disk."""
        if self.index is not None:
            faiss.write_index(self.index, str(self.index_path))
        self.metadata_path.write_text(
            json.dumps(self.metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add_chunks(
        self,
        chunks: list[TextChunk],
        embeddings: np.ndarray,
        document_id: str | None = None,
        owner_id: str | None = None,
    ) -> int:
        """Add text chunks and their normalized embeddings to the FAISS index."""
        if not chunks:
            return self.total_chunks

        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[0] != len(chunks):
            raise ValueError("Embeddings shape must match the number of chunks.")

        dimension = vectors.shape[1]
        if self.index is None:
            self.index = faiss.IndexFlatIP(dimension)
        elif self.index.d != dimension:
            raise ValueError(
                f"Embedding dimension mismatch: expected {self.index.d}, got {dimension}."
            )

        self.index.add(vectors)
        for chunk in chunks:
            item = {
                "filename": chunk.filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
                "text": chunk.text,
            }
            if document_id is not None:
                item["document_id"] = document_id
            if owner_id is not None:
                item["owner_id"] = owner_id
            self.metadata.append(item)

        self._save_to_disk()
        return self.total_chunks

    def delete_document(self, document_id: str) -> int:
        """Remove all chunks belonging to a document_id and rebuild the FAISS index."""
        if self.index is None or not self.metadata:
            return 0

        kept_indices = [
            i
            for i, item in enumerate(self.metadata)
            if item.get("document_id") != document_id
        ]
        removed_count = len(self.metadata) - len(kept_indices)
        if removed_count == 0:
            return 0

        if not kept_indices:
            self.index = None
            self.metadata = []
            self.index_path.unlink(missing_ok=True)
            self._save_to_disk()
            return removed_count

        dimension = self.index.d
        kept_vectors = np.vstack(
            [self.index.reconstruct(i) for i in kept_indices]
        ).astype(np.float32)
        new_index = faiss.IndexFlatIP(dimension)
        new_index.add(kept_vectors)

        self.index = new_index
        self.metadata = [self.metadata[i] for i in kept_indices]
        self._save_to_disk()
        return removed_count

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 4,
        owner_id: str | None = None,
    ) -> list[dict]:
        """Search the FAISS index for the top-k most similar document chunks."""
        if self.index is None or self.index.ntotal == 0:
            return []

        query = np.asarray(query_embedding, dtype=np.float32)
        if query.ndim == 1:
            query = query.reshape(1, -1)

        k = min(top_k, self.index.ntotal)
        scores, indices = self.index.search(query, k)

        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            item = dict(self.metadata[idx])
            if owner_id is not None and item.get("owner_id") != owner_id:
                continue
            item["score"] = float(score)
            results.append(item)

        return results
