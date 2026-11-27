"""Pydantic models used to validate and document book data."""

from pydantic import BaseModel, Field, model_validator


class BookCreate(BaseModel):
    """Fields required or accepted when adding a new book."""

    title: str = Field(min_length=1, description="The book's title")
    author: str = Field(min_length=1, description="The book's author")
    price: float = Field(gt=0, description="The book's price; must be positive")
    description: str = Field(default="", description="A short description")
    available: bool = Field(default=True, description="Whether the book is in stock")


class BookUpdate(BaseModel):
    """Optional fields that can be changed on an existing book."""

    title: str | None = Field(default=None, min_length=1)
    author: str | None = Field(default=None, min_length=1)
    price: float | None = Field(default=None, gt=0)
    description: str | None = None
    available: bool | None = None

    @model_validator(mode="after")
    def check_update_fields(self) -> "BookUpdate":
        """Require at least one field and do not allow null field values."""
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")

        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null.")

        return self


class BookResponse(BaseModel):
    """Book data returned by the API, including its assigned ID."""

    id: int
    title: str
    author: str
    price: float
    description: str
    available: bool
