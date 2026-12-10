"""MongoDB client setup and connection helpers."""

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.core.config import settings

_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    """Return a shared MongoClient instance configured with a short timeout."""
    global _client
    if _client is None:
        _client = MongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=2000,
        )
    return _client


def close_mongo_client() -> None:
    """Close the shared MongoClient instance if it was initialized."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


def get_database() -> Database:
    """Return the configured MongoDB database."""
    client = get_mongo_client()
    return client[settings.MONGODB_DB_NAME]


def ensure_indexes(db: Database | None = None) -> None:
    """Create required MongoDB indexes for users and documents."""
    target_db = db if db is not None else get_database()
    target_db["users"].create_index("email", unique=True)
    target_db["documents"].create_index([("owner_id", 1), ("uploaded_at", -1)])


def check_db_connection() -> str:
    """Ping MongoDB and return a simple status string without raising."""
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return "connected"
    except PyMongoError:
        return "disconnected"
