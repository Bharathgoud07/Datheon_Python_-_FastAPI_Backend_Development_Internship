"""Tests for the BookStore API endpoints."""

import pytest
from fastapi.testclient import TestClient

import main
from schemas import BookResponse


@pytest.fixture(autouse=True)
def isolate_book_store(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each test its own book dictionary and ID counter."""
    monkeypatch.setattr(
        main,
        "books",
        {
            1: BookResponse(
                id=1,
                title="The Great Gatsby",
                author="F. Scott Fitzgerald",
                price=10.99,
                description="A classic novel set in the Jazz Age.",
                available=True,
            ),
            2: BookResponse(
                id=2,
                title="To Kill a Mockingbird",
                author="Harper Lee",
                price=12.50,
                description="A novel about justice and compassion in the American South.",
                available=True,
            ),
        },
    )
    monkeypatch.setattr(main, "next_book_id", 3)


@pytest.fixture
def client() -> TestClient:
    """Create a synchronous test client for the FastAPI application."""
    return TestClient(main.app)


def test_list_books_returns_seeded_books(client: TestClient) -> None:
    response = client.get("/books")

    assert response.status_code == 200
    assert [book["id"] for book in response.json()] == [1, 2]


def test_get_book_returns_book_and_missing_id_is_not_found(
    client: TestClient,
) -> None:
    response = client.get("/books/1")

    assert response.status_code == 200
    assert response.json()["title"] == "The Great Gatsby"
    assert client.get("/books/999").status_code == 404


def test_create_book_returns_created_book(client: TestClient) -> None:
    response = client.post(
        "/books",
        json={
            "title": "The Hobbit",
            "author": "J. R. R. Tolkien",
            "price": 14.25,
            "description": "A fantasy novel.",
            "available": True,
        },
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 3,
        "title": "The Hobbit",
        "author": "J. R. R. Tolkien",
        "price": 14.25,
        "description": "A fantasy novel.",
        "available": True,
    }


def test_create_book_rejects_missing_required_fields(client: TestClient) -> None:
    response = client.post("/books", json={"title": "Incomplete"})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "No price", "author": "A. Writer"},
        {"title": "Negative", "author": "A. Writer", "price": -1},
        {"title": "Zero", "author": "A. Writer", "price": 0},
    ],
)
def test_create_book_rejects_missing_or_non_positive_price(
    client: TestClient,
    payload: dict[str, object],
) -> None:
    response = client.post("/books", json=payload)

    assert response.status_code == 422


def test_update_book_changes_supplied_fields(client: TestClient) -> None:
    response = client.put("/books/1", json={"price": 11.5, "available": False})

    assert response.status_code == 200
    assert response.json()["price"] == 11.5
    assert response.json()["available"] is False
    assert response.json()["title"] == "The Great Gatsby"


def test_update_book_rejects_empty_or_invalid_payload(client: TestClient) -> None:
    assert client.put("/books/1", json={}).status_code == 422
    assert client.put("/books/1", json={"price": -1}).status_code == 422
    assert client.put("/books/1", json={"title": None}).status_code == 422


def test_update_missing_book_returns_not_found(client: TestClient) -> None:
    response = client.put("/books/999", json={"title": "Missing"})

    assert response.status_code == 404


def test_delete_book_returns_no_content_and_removes_book(
    client: TestClient,
) -> None:
    response = client.delete("/books/1")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/books/1").status_code == 404


def test_delete_missing_book_returns_not_found(client: TestClient) -> None:
    assert client.delete("/books/999").status_code == 404


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ("title=great", [1]),
        ("title=GREAT", [1]),
        ("author=lee", [2]),
        ("author=FITZGERALD", [1]),
        ("title=great&author=fitzgerald", [1]),
        ("title=great&author=lee", []),
    ],
)
def test_list_books_filters_by_title_and_author(
    client: TestClient,
    query: str,
    expected_ids: list[int],
) -> None:
    response = client.get(f"/books?{query}")

    assert response.status_code == 200
    assert [book["id"] for book in response.json()] == expected_ids


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ("skip=0&limit=1", [1]),
        ("skip=1&limit=1", [2]),
        ("skip=2&limit=1", []),
        ("skip=0&limit=2", [1, 2]),
    ],
)
def test_list_books_paginates_results(
    client: TestClient,
    query: str,
    expected_ids: list[int],
) -> None:
    response = client.get(f"/books?{query}")

    assert response.status_code == 200
    assert [book["id"] for book in response.json()] == expected_ids


@pytest.mark.parametrize(
    "query",
    ["skip=-1", "limit=0", "limit=101"],
)
def test_list_books_rejects_invalid_pagination(client: TestClient, query: str) -> None:
    assert client.get(f"/books?{query}").status_code == 422
