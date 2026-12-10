"""Protected question-answering endpoint powered by the isolated RAG pipeline."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.models.auth import UserResponse
from app.models.rag import QuestionRequest, QuestionResponse
from app.services.llm_service import LLMServiceError
from app.services.rag_service import RAGService, get_rag_service

router = APIRouter(prefix="/qa", tags=["Q&A"])


@router.post("/ask", response_model=QuestionResponse)
def ask_question(
    payload: QuestionRequest,
    current_user: UserResponse = Depends(get_current_user),
    rag_service: RAGService = Depends(get_rag_service),
) -> QuestionResponse:
    """Answer a question using only the authenticated user's indexed documents."""
    try:
        return rag_service.answer_question(
            question=payload.question,
            top_k=payload.top_k,
            owner_id=current_user.id,
        )
    except LLMServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        message = str(exc)
        status_code = (
            status.HTTP_503_SERVICE_UNAVAILABLE
            if "LLM_API_KEY" in message
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=status_code, detail=message) from exc
