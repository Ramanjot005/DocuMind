"""Pydantic schemas for stored MongoDB document metadata."""

from datetime import datetime

from pydantic import BaseModel


class DocumentMetadata(BaseModel):
    """Metadata describing an uploaded document owned by a specific user."""

    document_id: str
    owner_id: str
    filename: str
    file_type: str
    uploaded_at: datetime
    num_pages: int
    num_chunks: int


class DocumentListResponse(BaseModel):
    """Response returned when listing a user's uploaded documents."""

    files: list[str]
    documents: list[DocumentMetadata]
    total_indexed_chunks: int


class DeleteDocumentResponse(BaseModel):
    """Response returned after deleting a document and its indexed chunks."""

    message: str
    document_id: str
    remaining_indexed_chunks: int
