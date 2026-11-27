"""Pydantic models for authentication inputs and public API responses."""

from enum import Enum

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRole(str, Enum):
    """Roles supported by this example API."""

    ADMIN = "admin"
    USER = "user"


class UserCreate(BaseModel):
    """Validated fields accepted when registering a new account."""

    username: str = Field(
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9_.-]+$",
        description="A 3-32 character username using letters, digits, dot, dash, or underscore.",
    )
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, password: str) -> str:
        """Check encoded length because bcrypt limits bytes, not characters."""
        if len(password.encode("utf-8")) > 72:
            raise ValueError("Password cannot exceed 72 UTF-8 bytes.")
        return password


class UserResponse(BaseModel):
    """Public user data; password hashes and passwords are never included."""

    username: str
    email: EmailStr
    role: UserRole


class Token(BaseModel):
    """OAuth2 bearer token response."""

    access_token: str
    token_type: str = "bearer"
