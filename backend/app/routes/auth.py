"""Authentication routes for user registration, login, and profile lookup."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.mongodb import ensure_indexes, get_database
from app.models.auth import (
    AuthResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: UserRegisterRequest,
    db: Database = Depends(get_database),
) -> AuthResponse:
    """Register a new user with a bcrypt-hashed password and return a JWT token."""
    name = payload.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name cannot be empty.",
        )

    if len(payload.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at most 72 bytes long.",
        )

    email = payload.email.strip().lower()

    try:
        ensure_indexes(db)
        if db["users"].find_one({"email": email}) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        now = datetime.now(timezone.utc)
        password_hash = hash_password(payload.password)
        result = db["users"].insert_one(
            {
                "name": name,
                "email": email,
                "hashed_password": password_hash,
                "created_at": now,
            }
        )
        user_id = str(result.inserted_id)
        token = create_access_token(user_id=user_id, email=email)
    except HTTPException:
        raise
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable.",
        ) from exc

    return AuthResponse(
        message="User registered successfully.",
        access_token=token,
        user=UserResponse(
            id=user_id,
            name=name,
            email=email,
            created_at=now,
        ),
    )


@router.post("/login", response_model=AuthResponse)
def login_user(
    payload: UserLoginRequest,
    db: Database = Depends(get_database),
) -> AuthResponse:
    """Authenticate an existing user and issue a JWT access token."""
    email = payload.email.strip().lower()

    try:
        user_doc = db["users"].find_one({"email": email})
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable.",
        ) from exc

    if user_doc is None or not verify_password(payload.password, user_doc["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = str(user_doc["_id"])
    try:
        token = create_access_token(user_id=user_id, email=user_doc["email"])
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return AuthResponse(
        message="Login successful.",
        access_token=token,
        user=UserResponse(
            id=user_id,
            name=user_doc["name"],
            email=user_doc["email"],
            created_at=user_doc["created_at"],
        ),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's profile."""
    return current_user
