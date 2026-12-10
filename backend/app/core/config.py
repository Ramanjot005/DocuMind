"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve the repository root (DocuMind/) so ".env" is found
# even when commands are run from inside the backend/ folder.
ROOT_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = ROOT_DIR / ".env"


class Settings(BaseSettings):
    """Centralized settings loaded from the root .env file."""

    # Application
    APP_NAME: str = "DocuMind"
    APP_ENV: str = "development"

    # Server & CORS
    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "documind"

    # JWT Authentication (used in the auth phase)
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # RAG & LLM Settings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100
    TOP_K_RESULTS: int = 4
    SIMILARITY_THRESHOLD: float = 0.25
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"

    # Local storage & upload limits
    UPLOAD_DIR: str = "backend/storage/uploads"
    FAISS_DIR: str = "backend/storage/faiss_indexes"
    MAX_UPLOAD_SIZE_MB: int = 20

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Split the comma-separated CORS_ORIGINS string into a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def upload_dir_path(self) -> Path:
        """Resolve the upload directory relative to the repository root."""
        path = Path(self.UPLOAD_DIR)
        return path if path.is_absolute() else ROOT_DIR / path

    @property
    def faiss_dir_path(self) -> Path:
        """Resolve the FAISS storage directory relative to the repository root."""
        path = Path(self.FAISS_DIR)
        return path if path.is_absolute() else ROOT_DIR / path


settings = Settings()
