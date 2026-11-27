"""A small in-memory BookStore REST API built with FastAPI."""

from fastapi import FastAPI, HTTPException, Query, Response, status

from schemas import BookCreate, BookResponse, BookUpdate

app = FastAPI(title="BookStore API", description="A beginner-friendly book catalog.")

# The dictionary keeps books available while the application is running.
books: dict[int, BookResponse] = {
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
}

next_book_id = max(books) + 1


@app.get("/books", response_model=list[BookResponse])
def list_books(
    title: str | None = Query(default=None, min_length=1),
    author: str | None = Query(default=None, min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
) -> list[BookResponse]:
    """Return books matching optional title/author filters and pagination."""
    matching_books = list(books.values())

    if title is not None:
        title_filter = title.casefold()
        matching_books = [
            book for book in matching_books if title_filter in book.title.casefold()
        ]

    if author is not None:
        author_filter = author.casefold()
        matching_books = [
            book for book in matching_books if author_filter in book.author.casefold()
        ]

    return matching_books[skip : skip + limit]


@app.get("/books/{book_id}", response_model=BookResponse)
def get_book(book_id: int) -> BookResponse:
    """Return one book, or a 404 response if its ID does not exist."""
    book = books.get(book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} was not found.",
        )
    return book


@app.post(
    "/books",
    response_model=BookResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_book(book_data: BookCreate) -> BookResponse:
    """Validate and save a new book, assigning it the next available ID."""
    global next_book_id

    book = BookResponse(id=next_book_id, **book_data.model_dump())
    books[next_book_id] = book
    next_book_id += 1
    return book


@app.put("/books/{book_id}", response_model=BookResponse)
def update_book(book_id: int, book_data: BookUpdate) -> BookResponse:
    """Update the provided fields of a book and return the updated record."""
    existing_book = books.get(book_id)
    if existing_book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} was not found.",
        )

    updated_book = existing_book.model_copy(
        update=book_data.model_dump(exclude_unset=True)
    )
    books[book_id] = updated_book
    return updated_book


@app.delete("/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int) -> Response:
    """Delete a book, returning 204 when successful and 404 when not found."""
    if book_id not in books:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with ID {book_id} was not found.",
        )

    del books[book_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)
