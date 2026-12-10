"""FastAPI application entry point for DocuMind."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.core.config import settings
from app.db.mongodb import close_mongo_client, ensure_indexes
from app.routes import auth, documents, health, qa


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize MongoDB indexes on startup if the database is reachable."""
    try:
        ensure_indexes()
    except PyMongoError:
        pass
    yield
    close_mongo_client()


app = FastAPI(
    title=settings.APP_NAME,
    description="RAG-Based Document Q&A Assistant API",
    version="0.2.0",
    lifespan=lifespan,
)

# Allow the React frontend to call this API during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(qa.router, prefix="/api")


@app.get("/")
def root() -> dict:
    """Simple root endpoint pointing to the API docs and health check."""
    return {
        "message": f"Welcome to {settings.APP_NAME} API",
        "health": "/api/health",
        "docs": "/docs",
    }
