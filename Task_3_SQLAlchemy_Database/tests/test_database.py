"""Tests for async SQLAlchemy persistence and user/note relationships."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from main import create_app


@pytest.fixture
def database_url(tmp_path) -> Iterator[str]:
    """Provide a separate file-backed SQLite database for each test."""
    yield f"sqlite+aiosqlite:///{(tmp_path / 'test_database.db').as_posix()}"


@pytest.fixture
def client(database_url: str) -> Iterator[TestClient]:
    """Start an app using only the temporary test database."""
    with TestClient(create_app(database_url)) as test_client:
        yield test_client


def create_user(client: TestClient, username: str = "reader") -> dict[str, object]:
    """Create a user for endpoint tests."""
    response = client.post(
        "/users",
        json={"username": username, "email": f"{username}@example.com"},
    )
    assert response.status_code == 201
    return response.json()


def create_note(
    client: TestClient,
    user_id: int,
    title: str = "First note",
) -> dict[str, object]:
    """Create a note associated with the specified user."""
    response = client.post(
        "/notes",
        json={"title": title, "content": "Note content.", "user_id": user_id},
    )
    assert response.status_code == 201
    return response.json()


def test_create_and_retrieve_user(client: TestClient) -> None:
    created = create_user(client)

    response = client.get(f"/users/{created['id']}")

    assert response.status_code == 200
    assert response.json()["username"] == "reader"
    assert response.json()["email"] == "reader@example.com"
    assert response.json()["notes"] == []
    assert client.get("/users").json() == [response.json()]


def test_create_and_retrieve_note(client: TestClient) -> None:
    user = create_user(client)
    created = create_note(client, int(user["id"]))

    response = client.get(f"/notes/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created
    assert client.get("/notes").json() == [created]


def test_user_response_includes_related_notes(client: TestClient) -> None:
    user = create_user(client)
    first = create_note(client, int(user["id"]), "First")
    second = create_note(client, int(user["id"]), "Second")

    response = client.get(f"/users/{user['id']}")

    assert response.status_code == 200
    assert [note["id"] for note in response.json()["notes"]] == [
        first["id"],
        second["id"],
    ]


def test_update_note_changes_title_and_content(client: TestClient) -> None:
    user = create_user(client)
    note = create_note(client, int(user["id"]))

    response = client.put(
        f"/notes/{note['id']}",
        json={"title": "Updated title", "content": "Updated content."},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"
    assert response.json()["content"] == "Updated content."
    assert response.json()["user_id"] == user["id"]


def test_delete_note_removes_it(client: TestClient) -> None:
    user = create_user(client)
    note = create_note(client, int(user["id"]))

    response = client.delete(f"/notes/{note['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/notes/{note['id']}").status_code == 404


def test_missing_records_return_404(client: TestClient) -> None:
    assert client.get("/users/999").status_code == 404
    assert client.get("/notes/999").status_code == 404
    assert client.put("/notes/999", json={"title": "Missing"}).status_code == 404
    assert client.delete("/notes/999").status_code == 404


def test_note_requires_an_existing_user(client: TestClient) -> None:
    response = client.post(
        "/notes",
        json={"title": "Orphan", "content": "No owner.", "user_id": 999},
    )

    assert response.status_code == 404


def test_note_input_is_validated(client: TestClient) -> None:
    response = client.post(
        "/notes",
        json={"title": "", "content": "No title.", "user_id": -1},
    )

    assert response.status_code == 422
    assert client.put("/notes/1", json={}).status_code == 422


def test_database_data_persists_across_app_restart(
    database_url: str,
) -> None:
    first_app = create_app(database_url)
    with TestClient(first_app) as first_client:
        user = create_user(first_client, "persistent")
        note = create_note(first_client, int(user["id"]), "Saved")

    restarted_app = create_app(database_url)
    with TestClient(restarted_app) as restarted_client:
        user_response = restarted_client.get(f"/users/{user['id']}")
        note_response = restarted_client.get(f"/notes/{note['id']}")

    assert user_response.status_code == 200
    assert user_response.json()["username"] == "persistent"
    assert user_response.json()["notes"][0]["title"] == "Saved"
    assert note_response.status_code == 200
