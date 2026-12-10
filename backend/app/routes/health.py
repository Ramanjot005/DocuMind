"""Health check endpoint to verify the backend server is running."""

from fastapi import APIRouter

from app.core.config import settings
from app.db.mongodb import check_db_connection

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict:
    """Return basic service status and database connectivity."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": check_db_connection(),
    }
