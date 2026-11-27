"""Password hashing, JWT creation, and authentication dependencies."""

import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from schemas import UserResponse, UserRole

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
BCRYPT_MAX_PASSWORD_BYTES = 72

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def _jwt_secret() -> str:
    """Read and validate the signing key supplied through the environment."""
    secret = os.getenv("JWT_SECRET", "")
    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET must be set to a secret of at least 32 UTF-8 bytes."
        )
    return secret


def hash_password(password: str) -> str:
    """Hash a password with bcrypt; bcrypt 5 accepts at most 72 input bytes."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError("Password cannot exceed 72 UTF-8 bytes.")

    hashed_password = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed_password.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Compare a submitted password to its bcrypt hash without raising on length."""
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > BCRYPT_MAX_PASSWORD_BYTES:
        return False

    try:
        return bcrypt.checkpw(password_bytes, hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    subject: str,
    role: UserRole,
    expires_delta: timedelta | None = None,
) -> str:
    """Sign a JWT containing a subject, role, and expiration timestamp."""
    expires_at = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    claims = {
        "sub": subject,
        "role": role.value,
        "exp": expires_at,
    }
    return jwt.encode(claims, _jwt_secret(), algorithm=ALGORITHM)


def _unauthorized() -> HTTPException:
    """Build the standard response for missing, invalid, or expired credentials."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> UserResponse:
    """Verify a bearer token and load its current account from the user store."""
    try:
        claims = jwt.decode(token, _jwt_secret(), algorithms=[ALGORITHM])
        username = claims.get("sub")
        token_role = claims.get("role")
        if not isinstance(username, str) or not isinstance(token_role, str):
            raise _unauthorized()
        UserRole(token_role)
    except (JWTError, ValueError, RuntimeError) as error:
        raise _unauthorized() from error

    # Import locally to keep auth helpers independent of the FastAPI app module.
    from main import users

    record = users.get(username.casefold())
    if record is None:
        raise _unauthorized()

    try:
        current_role = UserRole(record["role"])
    except (KeyError, ValueError) as error:
        raise _unauthorized() from error

    return UserResponse(
        username=record["username"],
        email=record["email"],
        role=current_role,
    )
