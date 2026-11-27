# Async Users and Notes API

A FastAPI example that persists users and notes in SQLite through SQLAlchemy
2.x's asynchronous ORM. It does not use a synchronous SQLAlchemy session or an
in-memory dictionary as its database.

## Setup and run

From this directory, create and activate a virtual environment and install the
dependencies:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

By default, the API stores data in `bookstore.db` in the current directory.
Set the `DATABASE_URL` environment variable to use a different SQLite file, for
example:

```powershell
$env:DATABASE_URL = "sqlite+aiosqlite:///./my_data.db"
uvicorn main:app --reload
```

Tables are created automatically when the application starts. Data in the
SQLite file remains available when the server restarts.

## Endpoints

- `POST /users` creates a user.
- `GET /users` lists users and their notes.
- `GET /users/{user_id}` retrieves a user and their notes.
- `POST /notes` creates a note for an existing user.
- `GET /notes` lists notes.
- `GET /notes/{note_id}` retrieves a note.
- `PUT /notes/{note_id}` updates a note's title and/or content.
- `DELETE /notes/{note_id}` deletes a note.

Users own multiple notes. Notes have a foreign key with `ON DELETE CASCADE`,
and the ORM relationship also cascades deletes. SQLite foreign-key enforcement
is enabled for each database connection.

## Tests

Run the test suite with:

```powershell
python -m pytest -v
```

Tests use a temporary file-backed SQLite database, separate from the default
application database. One test opens the same file with a second app instance
to verify persisted data survives an application restart.
