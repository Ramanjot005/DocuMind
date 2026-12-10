"""Password hashing, JWT token utilities, and FastAPI auth dependency."""

from datetime import datetime, timedelta, timezone

import bcrypt
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from jwt.exceptions import InvalidTokenError
from pymongo.database import Database

from app.core.config import settings
from app.db.mongodb import get_database
from app.models.auth import UserResponse

_PLACEHOLDER_SECRETS = {"", "replace-with-a-long-random-secret-key"}
bearer_scheme = HTTPBearer(auto_error=False)


def _get_jwt_secret() -> str:
    """Return the configured JWT secret key or fail clearly if unset."""
    secret = settings.JWT_SECRET_KEY.strip()
    if secret in _PLACEHOLDER_SECRETS:
        raise ValueError(
            "JWT_SECRET_KEY is not configured. Copy .env.example to .env and set a secure JWT_SECRET_KEY."
        )
    return secret


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Password must be at most 72 bytes long.")
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check whether a plain-text password matches a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def create_access_token(user_id: str, email: str) -> str:
    """Create a signed JWT access token containing the user's ID and email."""
    secret = _get_jwt_secret()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": expires_at,
    }
    return jwt.encode(payload, secret, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    secret = _get_jwt_secret()
    return jwt.decode(
        token,
        secret,
        algorithms=[settings.JWT_ALGORITHM],
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Database = Depends(get_database),
) -> UserResponse:
    """FastAPI dependency that authenticates requests via a Bearer JWT token."""
    unauthorized_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized_exc

    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except InvalidTokenError as exc:
        raise unauthorized_exc from exc

    user_id = payload.get("sub")
    if not user_id or not ObjectId.is_valid(user_id):
        raise unauthorized_exc

    user_doc = db["users"].find_one({"_id": ObjectId(user_id)})
    if user_doc is None:
        raise unauthorized_exc

    return UserResponse(
        id=str(user_doc["_id"]),
        name=user_doc["name"],
        email=user_doc["email"],
        created_at=user_doc["created_at"],
    )
