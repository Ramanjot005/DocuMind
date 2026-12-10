"""Pydantic schemas for user registration, login, and authenticated user info."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserRegisterRequest(BaseModel):
    """Request payload for creating a new user account."""

    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)


class UserLoginRequest(BaseModel):
    """Request payload for logging in with email and password."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=72)


class UserResponse(BaseModel):
    """Public user fields returned in API responses (never includes password hash)."""

    id: str
    name: str
    email: EmailStr
    created_at: datetime


class AuthResponse(BaseModel):
    """Response returned after registration or login with a JWT access token."""

    message: str
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
