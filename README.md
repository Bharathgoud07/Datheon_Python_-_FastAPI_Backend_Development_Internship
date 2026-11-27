# Python & FastAPI Backend Development Internship

## Project overview

This repository contains three completed backend development tasks built with
Python and FastAPI. The tasks cover a book catalog API, JWT-based user
authentication with role-based access control, and an asynchronous
SQLAlchemy-backed users and notes API.

Each task is a standalone application in its own folder. Its dependencies and
development environment are managed independently.

## Internship objective

The objective of this internship submission is to apply core backend
development concepts by building and testing REST APIs, validating request
data, handling authentication and authorization, and working with persistent
database storage.

## Completed tasks

### Task 1 — BookStore API

An in-memory book catalog API. It supports listing books with optional title
and author filters and pagination, retrieving a book by ID, creating a book,
updating supplied book fields, and deleting a book. Book data remains in
memory while the application is running.

**Technologies:** Python, FastAPI, Pydantic, Uvicorn, pytest, HTTPX.

**API routes:** `GET /books`, `GET /books/{book_id}`, `POST /books`,
`PUT /books/{book_id}`, and `DELETE /books/{book_id}`.

**Run independently (PowerShell):**

```powershell
cd Task_1_BookStore_API
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

### Task 2 — JWT Authentication

A user authentication API with account registration, password hashing, JWT
bearer-token login, and role-based access control. It provides an authenticated
user profile route and an administrator-only dashboard route. User data is
stored in memory and is not retained when the application stops.

**Technologies:** Python, FastAPI, Pydantic, `python-jose`, `bcrypt`, Uvicorn,
pytest, HTTPX.

**API routes:** `POST /register`, `POST /token`, `GET /users/me`, and
`GET /admin/dashboard`.

**Run independently (PowerShell):**

```powershell
cd Task_2_JWT_Authentication
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:JWT_SECRET = "<set-a-private-random-secret-of-at-least-32-bytes>"
uvicorn main:app --reload
```

Set `JWT_SECRET` to a private, randomly generated value before starting the
application; do not use a public or committed secret.

### Task 3 — SQLAlchemy Database

An asynchronous users and notes API using SQLAlchemy with SQLite storage. It
supports creating and retrieving users and notes, listing users and notes,
updating note content, and deleting notes. Data is persisted in the SQLite
database file.

**Technologies:** Python, FastAPI, Pydantic, SQLAlchemy (async ORM), SQLite,
`aiosqlite`, Uvicorn, pytest, HTTPX.

**API routes:** `POST /users`, `GET /users`, `GET /users/{user_id}`,
`POST /notes`, `GET /notes`, `GET /notes/{note_id}`, `PUT /notes/{note_id}`,
and `DELETE /notes/{note_id}`.

**Run independently (PowerShell):**

```powershell
cd Task_3_SQLAlchemy_Database
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

## Test results

| Task | Result |
| --- | ---: |
| Task 1 — BookStore API | 25 tests passed |
| Task 2 — JWT Authentication | 18 tests passed |
| Task 3 — SQLAlchemy Database | 9 tests passed |
| **Total** | **52 tests passed** |

To run a task's tests, open a terminal in that task's directory, activate that
task's virtual environment, and run:

```powershell
python -m pytest -v
```

## API documentation

After starting a task's application, open
[`http://127.0.0.1:8000/docs`](http://127.0.0.1:8000/docs) in a browser to view
its interactive Swagger UI documentation and try the available API routes.
Only one of these applications should use port `8000` at a time unless you
configure a different port.

## Repository structure

```text
.
├── Task_1_BookStore_API/
├── Task_2_JWT_Authentication/
├── Task_3_SQLAlchemy_Database/
└── screenshots/
```

Each task has its own virtual environment and `requirements.txt`. Activate the
environment and install dependencies from within the corresponding task
directory; the three applications can then be installed, tested, and run
independently.

## Conclusion

This submission demonstrates practical backend development across REST API
design, request validation, authentication and authorization, asynchronous
database access, and automated testing. The three self-contained tasks provide
a clear foundation for continued development with Python and FastAPI.
