"""Core Retrieval-Augmented Generation (RAG) pipeline service."""

from pathlib import Path

from app.core.config import settings
from app.models.rag import QuestionResponse, SourceCitation, UploadResponse
from app.services.document_extractor import extract_text_from_file
from app.services.embedding_service import EmbeddingService, get_embedding_service
from app.services.llm_service import NOT_FOUND_MESSAGE, LLMService
from app.services.text_chunker import chunk_pages
from app.services.vector_store import FAISSVectorStore


class RAGService:
    """Coordinates document ingestion, semantic retrieval, and grounded Q&A."""

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        vector_store: FAISSVectorStore | None = None,
        llm_service: LLMService | None = None,
        faiss_base_dir: Path | None = None,
    ) -> None:
        self.embedding_service = embedding_service or get_embedding_service()
        self.vector_store = vector_store
        self.llm_service = llm_service or LLMService()
        self.faiss_base_dir = (
            Path(faiss_base_dir) if faiss_base_dir else settings.faiss_dir_path
        )

    def get_vector_store(self, owner_id: str | None = None) -> FAISSVectorStore:
        """Return an isolated per-user FAISS store, or the configured store if unauthenticated."""
        if owner_id is not None:
            safe_owner = Path(owner_id).name
            if not safe_owner or safe_owner != owner_id:
                raise ValueError("Invalid owner ID for vector store isolation.")
            return FAISSVectorStore(faiss_dir=self.faiss_base_dir / safe_owner)

        if self.vector_store is None:
            self.vector_store = FAISSVectorStore(faiss_dir=self.faiss_base_dir)
        return self.vector_store

    def ingest_document(
        self,
        file_path: Path,
        filename: str,
        owner_id: str | None = None,
        document_id: str | None = None,
    ) -> UploadResponse:
        """Extract text, split into overlapping chunks, embed, and store in FAISS."""
        pages = extract_text_from_file(file_path, filename=filename)
        chunks = chunk_pages(
            pages,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
        )
        embeddings = self.embedding_service.embed_texts([chunk.text for chunk in chunks])
        store = self.get_vector_store(owner_id)
        total_indexed = store.add_chunks(
            chunks,
            embeddings,
            document_id=document_id,
            owner_id=owner_id,
        )

        return UploadResponse(
            message="Document processed and indexed successfully.",
            document_id=document_id,
            filename=filename,
            pages_extracted=len(pages),
            chunks_created=len(chunks),
            total_indexed_chunks=total_indexed,
        )

    def delete_document_vectors(self, document_id: str, owner_id: str) -> int:
        """Remove a document's chunks from its owner's FAISS index and return remaining count."""
        store = self.get_vector_store(owner_id)
        store.delete_document(document_id)
        return store.total_chunks

    def retrieve_relevant_chunks(
        self,
        question: str,
        top_k: int | None = None,
        owner_id: str | None = None,
    ) -> list[dict]:
        """Embed a question and return relevant chunks above the similarity threshold."""
        store = self.get_vector_store(owner_id)
        if store.total_chunks == 0:
            return []

        k = top_k or settings.TOP_K_RESULTS
        query_embedding = self.embedding_service.embed_query(question)
        matches = store.search(query_embedding, top_k=k, owner_id=owner_id)
        return [
            match for match in matches if match["score"] >= settings.SIMILARITY_THRESHOLD
        ]

    @staticmethod
    def _build_citations(chunks: list[dict]) -> list[SourceCitation]:
        """Build ordered source citations keeping unique (filename, page_number) pairs."""
        citations: list[SourceCitation] = []
        seen: set[tuple[str, int]] = set()

        for chunk in chunks:
            key = (chunk["filename"], int(chunk["page_number"]))
            if key in seen:
                continue
            seen.add(key)

            text = chunk["text"].strip()
            snippet = text[:200] + "..." if len(text) > 200 else text
            citations.append(
                SourceCitation(
                    filename=chunk["filename"],
                    page_number=int(chunk["page_number"]),
                    score=round(float(chunk["score"]), 4),
                    snippet=snippet,
                )
            )

        return citations

    def answer_question(
        self,
        question: str,
        top_k: int | None = None,
        owner_id: str | None = None,
    ) -> QuestionResponse:
        """Retrieve relevant document chunks and generate a cited LLM answer."""
        cleaned_question = question.strip()
        if not cleaned_question:
            raise ValueError("Question cannot be empty.")

        store = self.get_vector_store(owner_id)
        if store.total_chunks == 0:
            return QuestionResponse(
                answer="No documents have been uploaded yet. Please upload a PDF, DOCX, or TXT document first.",
                sources=[],
                grounded=False,
            )

        relevant_chunks = self.retrieve_relevant_chunks(
            cleaned_question,
            top_k=top_k,
            owner_id=owner_id,
        )
        if not relevant_chunks:
            return QuestionResponse(
                answer=NOT_FOUND_MESSAGE,
                sources=[],
                grounded=False,
            )

        answer = self.llm_service.generate_answer(cleaned_question, relevant_chunks)
        if NOT_FOUND_MESSAGE.lower() in answer.lower():
            return QuestionResponse(
                answer=NOT_FOUND_MESSAGE,
                sources=[],
                grounded=False,
            )

        return QuestionResponse(
            answer=answer,
            sources=self._build_citations(relevant_chunks),
            grounded=True,
        )


_rag_service: RAGService | None = None


def get_rag_service() -> RAGService:
    """Return a shared RAGService instance."""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
