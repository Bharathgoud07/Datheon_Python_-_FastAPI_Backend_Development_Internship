"""Pydantic request and response schemas for users and notes."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class NoteCreate(BaseModel):
    """Fields required to create a note for an existing user."""

    title: str = Field(min_length=1, max_length=200)
    content: str
    user_id: int = Field(gt=0)


class NoteUpdate(BaseModel):
    """Fields that may be changed when updating a note."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None

    @model_validator(mode="after")
    def require_a_change(self) -> "NoteUpdate":
        """Reject empty updates and explicit nulls for changed fields."""
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Updated fields cannot be null.")
        return self


class NoteResponse(BaseModel):
    """Note data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    user_id: int


class UserCreate(BaseModel):
    """Fields required to create a user."""

    username: str = Field(min_length=1, max_length=50)
    email: EmailStr


class UserResponse(BaseModel):
    """User data returned by the API, including its notes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    notes: list[NoteResponse] = Field(default_factory=list)
