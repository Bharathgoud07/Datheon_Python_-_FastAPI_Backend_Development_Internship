"""Tests for registration, login, JWT authentication, and authorization."""

import os
from datetime import timedelta

os.environ["JWT_SECRET"] = "test-only-signing-secret-with-at-least-32-bytes"

import pytest
from fastapi.testclient import TestClient
from jose import jwt

import main
from auth import create_access_token, hash_password
from schemas import UserRole


@pytest.fixture(autouse=True)
def isolate_users(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each test a fresh user store so no production data is changed."""
    monkeypatch.setattr(main, "users", {})


@pytest.fixture
def client() -> TestClient:
    """Create a synchronous client for making API requests in tests."""
    return TestClient(main.app)


def register(client: TestClient, username: str = "reader") -> dict[str, str]:
    """Register a regular account and return its public response."""
    response = client.post(
        "/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "secure-password-123",
        },
    )
    assert response.status_code == 201
    return response.json()


def login(client: TestClient, username: str, password: str) -> dict[str, str]:
    """Submit credentials using the OAuth2 form expected by the token route."""
    response = client.post(
        "/token",
        data={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()


def test_registration_returns_public_user_without_password(client: TestClient) -> None:
    response = client.post(
        "/register",
        json={
            "username": "reader",
            "email": "reader@example.com",
            "password": "secure-password-123",
        },
    )

    assert response.status_code == 201
    assert response.json() == {
        "username": "reader",
        "email": "reader@example.com",
        "role": "user",
    }
    stored_record = main.users["reader"]
    assert stored_record["hashed_password"] != "secure-password-123"
    assert "password" not in stored_record
    assert "hashed_password" not in response.json()


def test_registration_rejects_duplicate_username_and_email(
    client: TestClient,
) -> None:
    register(client)

    duplicate_username = client.post(
        "/register",
        json={
            "username": "READER",
            "email": "another@example.com",
            "password": "secure-password-123",
        },
    )
    duplicate_email = client.post(
        "/register",
        json={
            "username": "another",
            "email": "READER@example.com",
            "password": "secure-password-123",
        },
    )

    assert duplicate_username.status_code == 409
    assert duplicate_email.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "reader@example.com", "password": "secure-password-123"},
        {"username": "reader", "password": "secure-password-123"},
        {"username": "reader", "email": "reader@example.com"},
        {"username": "reader", "email": "not-an-email", "password": "secure-password-123"},
        {"username": "reader", "email": "reader@example.com", "password": "short"},
        {
            "username": "reader",
            "email": "reader@example.com",
            "password": "a" * 73,
        },
        {
            "username": "reader",
            "email": "reader@example.com",
            "password": "é" * 37,
        },
    ],
)
def test_registration_validates_fields_and_bcrypt_byte_limit(
    client: TestClient,
    payload: dict[str, str],
) -> None:
    assert client.post("/register", json=payload).status_code == 422


def test_login_returns_signed_access_token(client: TestClient) -> None:
    register(client)

    token_response = login(client, "reader", "secure-password-123")

    assert token_response["token_type"] == "bearer"
    assert token_response["access_token"]


def test_login_rejects_incorrect_password(client: TestClient) -> None:
    register(client)

    response = client.post(
        "/token",
        data={"username": "reader", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_rejects_password_longer_than_bcrypt_limit(client: TestClient) -> None:
    register(client)

    response = client.post(
        "/token",
        data={"username": "reader", "password": "a" * 73},
    )

    assert response.status_code == 401


def test_token_contains_subject_role_and_expiration(client: TestClient) -> None:
    register(client)
    access_token = login(client, "reader", "secure-password-123")["access_token"]

    claims = jwt.get_unverified_claims(access_token)
    assert claims["sub"] == "reader"
    assert claims["role"] == "user"
    assert "exp" in claims


def test_current_user_requires_valid_bearer_token(client: TestClient) -> None:
    assert client.get("/users/me").status_code == 401
    assert client.get("/admin/dashboard").status_code == 401

    invalid_token_response = client.get(
        "/users/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert invalid_token_response.status_code == 401
    assert invalid_token_response.headers["www-authenticate"] == "Bearer"


def test_expired_token_is_unauthorized(client: TestClient) -> None:
    register(client)
    expired_token = create_access_token(
        "reader",
        UserRole.USER,
        expires_delta=timedelta(seconds=-1),
    )

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401


def test_user_can_access_own_profile_but_not_admin_dashboard(
    client: TestClient,
) -> None:
    register(client)
    access_token = login(client, "reader", "secure-password-123")["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    profile_response = client.get("/users/me", headers=headers)
    dashboard_response = client.get("/admin/dashboard", headers=headers)

    assert profile_response.status_code == 200
    assert profile_response.json()["username"] == "reader"
    assert dashboard_response.status_code == 403


def test_admin_can_access_dashboard(client: TestClient) -> None:
    main.users["admin"] = {
        "username": "admin",
        "email": "admin@example.com",
        "hashed_password": hash_password("admin-password-123"),
        "role": UserRole.ADMIN.value,
    }
    access_token = create_access_token("admin", UserRole.ADMIN)

    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the admin dashboard, admin."}


def test_unknown_user_in_signed_token_is_unauthorized(client: TestClient) -> None:
    token = create_access_token("missing", UserRole.USER)

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
