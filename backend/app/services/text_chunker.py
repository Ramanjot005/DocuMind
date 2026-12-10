"""Configurable overlapping text chunking that preserves page metadata."""

from dataclasses import dataclass

from app.services.document_extractor import ExtractedPage


@dataclass
class TextChunk:
    """A single chunk of text linked back to its source filename and page number."""

    text: str
    filename: str
    page_number: int
    chunk_index: int


def split_text_with_overlap(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split a string into overlapping fixed-size character chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size.")

    normalized = " ".join(text.split())
    if not normalized:
        return []

    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    step = chunk_size - chunk_overlap
    start = 0

    while start < len(normalized):
        end = start + chunk_size
        chunk = normalized[start:end]
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start += step

    return chunks


def chunk_pages(
    pages: list[ExtractedPage],
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> list[TextChunk]:
    """Chunk each extracted page independently so every chunk keeps its exact page number."""
    all_chunks: list[TextChunk] = []
    chunk_index = 0

    for page in pages:
        page_chunks = split_text_with_overlap(
            page.text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        for chunk_text in page_chunks:
            all_chunks.append(
                TextChunk(
                    text=chunk_text,
                    filename=page.filename,
                    page_number=page.page_number,
                    chunk_index=chunk_index,
                )
            )
            chunk_index += 1

    return all_chunks
