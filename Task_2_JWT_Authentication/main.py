"""FastAPI routes for user registration, login, and role-protected resources."""

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from schemas import Token, UserCreate, UserResponse, UserRole

app = FastAPI(
    title="User Authentication and RBAC API",
    description="A beginner-friendly JWT authentication example.",
)

# This dictionary is intentionally in memory for the standalone internship task.
# Usernames are stored case-insensitively; records contain password hashes only.
users: dict[str, dict[str, str]] = {}


@app.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(user_data: UserCreate) -> UserResponse:
    """Create a user account without ever returning or storing a plain password."""
    username_key = user_data.username.casefold()
    email_key = user_data.email.casefold()

    if username_key in users:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That username is already registered.",
        )

    if any(record["email"].casefold() == email_key for record in users.values()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That email address is already registered.",
        )

    record = {
        "username": user_data.username,
        "email": str(user_data.email),
        "hashed_password": hash_password(user_data.password),
        "role": UserRole.USER.value,
    }
    users[username_key] = record

    return UserResponse(
        username=record["username"],
        email=record["email"],
        role=UserRole(record["role"]),
    )


@app.post("/token", response_model=Token)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    """Validate form credentials and return a signed JWT bearer token."""
    record = users.get(form_data.username.casefold())

    if record is None or not verify_password(
        form_data.password, record["hashed_password"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        subject=record["username"],
        role=UserRole(record["role"]),
    )
    return Token(access_token=access_token)


@app.get("/users/me", response_model=UserResponse)
def read_current_user(
    current_user: Annotated[UserResponse, Depends(get_current_user)],
) -> UserResponse:
    """Return the authenticated user's public profile."""
    return current_user


def require_admin(
    current_user: Annotated[UserResponse, Depends(get_current_user)],
) -> UserResponse:
    """Allow access only when the authenticated account has the admin role."""
    if current_user.role is not UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required.",
        )
    return current_user


@app.get("/admin/dashboard")
def read_admin_dashboard(
    admin: Annotated[UserResponse, Depends(require_admin)],
) -> dict[str, str]:
    """Return a sample dashboard response to administrators only."""
    return {"message": f"Welcome to the admin dashboard, {admin.username}."}
