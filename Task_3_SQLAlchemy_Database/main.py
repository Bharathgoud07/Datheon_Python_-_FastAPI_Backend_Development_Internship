"""FastAPI endpoints backed by asynchronous SQLAlchemy sessions."""

from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database import DATABASE_URL, create_database_lifespan, get_db
from models import Note, User
from schemas import NoteCreate, NoteResponse, NoteUpdate, UserCreate, UserResponse

DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
router = APIRouter()


def create_app(database_url: str = DATABASE_URL) -> FastAPI:
    """Build an API instance with its own async engine and database lifecycle."""
    application = FastAPI(
        title="Users and Notes API",
        description="A beginner-friendly async SQLite persistence example.",
        lifespan=create_database_lifespan(database_url),
    )
    application.include_router(router)
    return application


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(user_data: UserCreate, db: DatabaseSession) -> User:
    """Create a user and return it with an initially empty notes collection."""
    user = User(username=user_data.username, email=str(user_data.email))
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already in use.",
        ) from error
    await db.refresh(user)
    return user


@router.get("/users", response_model=list[UserResponse])
async def list_users(db: DatabaseSession) -> list[User]:
    """Return all users and eagerly load their notes."""
    result = await db.execute(select(User).options(selectinload(User.notes)))
    return list(result.scalars().all())


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: DatabaseSession) -> User:
    """Return one user and their notes, or raise 404 when absent."""
    result = await db.execute(
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.notes))
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} was not found.",
        )
    return user


@router.post(
    "/notes",
    response_model=NoteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_note(note_data: NoteCreate, db: DatabaseSession) -> Note:
    """Create a note only when its referenced owner exists."""
    user = await db.get(User, note_data.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {note_data.user_id} was not found.",
        )

    note = Note(
        title=note_data.title,
        content=note_data.content,
        user_id=note_data.user_id,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return note


@router.get("/notes", response_model=list[NoteResponse])
async def list_notes(db: DatabaseSession) -> list[Note]:
    """Return all notes from the database."""
    result = await db.execute(select(Note).order_by(Note.id))
    return list(result.scalars().all())


@router.get("/notes/{note_id}", response_model=NoteResponse)
async def get_note(note_id: int, db: DatabaseSession) -> Note:
    """Return one note, or raise 404 when absent."""
    note = await db.get(Note, note_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} was not found.",
        )
    return note


@router.put("/notes/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: int,
    update_data: NoteUpdate,
    db: DatabaseSession,
) -> Note:
    """Update a note's supplied fields and return the saved record."""
    note = await db.get(Note, note_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} was not found.",
        )

    for field_name, value in update_data.model_dump(exclude_unset=True).items():
        setattr(note, field_name, value)
    await db.commit()
    await db.refresh(note)
    return note


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(note_id: int, db: DatabaseSession) -> Response:
    """Delete one note and return an empty 204 response."""
    note = await db.get(Note, note_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} was not found.",
        )

    await db.delete(note)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


app = create_app()
