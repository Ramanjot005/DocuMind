"""Protected document upload, listing, and deletion endpoints with user isolation."""

from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.core.config import settings
from app.core.security import get_current_user
from app.db.mongodb import get_database
from app.models.auth import UserResponse
from app.models.document import (
    DeleteDocumentResponse,
    DocumentListResponse,
    DocumentMetadata,
)
from app.models.rag import UploadResponse
from app.services.document_extractor import SUPPORTED_EXTENSIONS
from app.services.rag_service import RAGService, get_rag_service

router = APIRouter(prefix="/documents", tags=["Documents"])


def _get_user_upload_dir(user_id: str) -> Path:
    """Return the isolated upload directory for a specific user."""
    safe_user_id = Path(user_id).name
    if not safe_user_id or safe_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user identifier.",
        )
    return settings.upload_dir_path / safe_user_id


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    file: UploadFile = File(...),
    current_user: UserResponse = Depends(get_current_user),
    db: Database = Depends(get_database),
    rag_service: RAGService = Depends(get_rag_service),
) -> UploadResponse:
    """Upload a PDF, DOCX, or TXT file for the authenticated user and index it in FAISS."""
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file name provided.",
        )

    safe_filename = Path(file.filename).name
    if not safe_filename or safe_filename in {".", ".."}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file name.",
        )

    extension = Path(safe_filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{extension}'. Allowed types: {supported}",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    doc_object_id = ObjectId()
    document_id = str(doc_object_id)

    user_upload_dir = _get_user_upload_dir(current_user.id)
    user_upload_dir.mkdir(parents=True, exist_ok=True)
    destination = (user_upload_dir / f"{document_id}_{safe_filename}").resolve()
    if not destination.is_relative_to(user_upload_dir.resolve()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file name.",
        )

    try:
        bytes_written = 0
        with destination.open("wb") as buffer:
            while chunk := file.file.read(1024 * 1024):
                bytes_written += len(chunk)
                if bytes_written > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
                    )
                buffer.write(chunk)

        upload_result = rag_service.ingest_document(
            destination,
            filename=safe_filename,
            owner_id=current_user.id,
            document_id=document_id,
        )

        db["documents"].insert_one(
            {
                "_id": doc_object_id,
                "owner_id": current_user.id,
                "original_filename": safe_filename,
                "file_type": extension.lstrip("."),
                "file_path": str(destination),
                "uploaded_at": datetime.now(timezone.utc),
                "num_pages": upload_result.pages_extracted,
                "num_chunks": upload_result.chunks_created,
            }
        )
        return upload_result
    except HTTPException:
        destination.unlink(missing_ok=True)
        raise
    except ValueError as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except PyMongoError as exc:
        rag_service.delete_document_vectors(document_id, owner_id=current_user.id)
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to save document metadata to database.",
        ) from exc
    finally:
        file.file.close()


@router.get("", response_model=DocumentListResponse)
def list_uploaded_documents(
    current_user: UserResponse = Depends(get_current_user),
    db: Database = Depends(get_database),
    rag_service: RAGService = Depends(get_rag_service),
) -> DocumentListResponse:
    """List only the authenticated user's uploaded documents and indexed chunk count."""
    try:
        cursor = db["documents"].find({"owner_id": current_user.id}).sort("uploaded_at", -1)
        documents = [
            DocumentMetadata(
                document_id=str(doc["_id"]),
                owner_id=doc["owner_id"],
                filename=doc["original_filename"],
                file_type=doc["file_type"],
                uploaded_at=doc["uploaded_at"],
                num_pages=doc["num_pages"],
                num_chunks=doc["num_chunks"],
            )
            for doc in cursor
        ]
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable.",
        ) from exc

    user_store = rag_service.get_vector_store(owner_id=current_user.id)
    return DocumentListResponse(
        files=[doc.filename for doc in documents],
        documents=documents,
        total_indexed_chunks=user_store.total_chunks,
    )


@router.delete("/{document_id}", response_model=DeleteDocumentResponse)
def delete_document(
    document_id: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Database = Depends(get_database),
    rag_service: RAGService = Depends(get_rag_service),
) -> DeleteDocumentResponse:
    """Delete a document owned by the authenticated user from MongoDB, disk, and FAISS."""
    if not ObjectId.is_valid(document_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document ID.",
        )

    doc_object_id = ObjectId(document_id)
    try:
        doc = db["documents"].find_one({"_id": doc_object_id})
        if doc is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if doc["owner_id"] != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this document.",
            )

        db["documents"].delete_one({"_id": doc_object_id, "owner_id": current_user.id})
    except HTTPException:
        raise
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable.",
        ) from exc

    remaining_chunks = rag_service.delete_document_vectors(
        document_id=document_id,
        owner_id=current_user.id,
    )

    user_upload_dir = _get_user_upload_dir(current_user.id).resolve()
    raw_file_path = doc.get("file_path")
    if raw_file_path:
        stored_path = Path(raw_file_path).resolve()
        if stored_path.is_relative_to(user_upload_dir):
            stored_path.unlink(missing_ok=True)

    return DeleteDocumentResponse(
        message="Document deleted successfully.",
        document_id=document_id,
        remaining_indexed_chunks=remaining_chunks,
    )
