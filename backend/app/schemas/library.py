"""Thesis library categories (not part of the CLAUDE.md data contracts)."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, NonNegativeInt

from app.models.library_category import MAX_CATEGORY_DESCRIPTION, MAX_CATEGORY_NAME
from app.schemas.base import ContractModel


def _one_line(value: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise ValueError("must not be empty")
    return value


def _optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())
    return value or None


CategoryName = Annotated[str, Field(max_length=MAX_CATEGORY_NAME), AfterValidator(_one_line)]
CategoryDescription = Annotated[
    str | None, Field(max_length=MAX_CATEGORY_DESCRIPTION), AfterValidator(_optional_text)
]


class CategoryCreate(BaseModel):
    name: CategoryName
    description: CategoryDescription = None


class CategoryUpdate(BaseModel):
    name: CategoryName | None = None
    description: CategoryDescription = None


class CategoryRead(ContractModel):
    id: UUID
    name: str
    description: str | None
    created_at: datetime
    document_count: NonNegativeInt  # documents in the library under this category


class LibraryPlacement(BaseModel):
    """Which category a document goes into (adding a check, or moving a library document)."""

    category_id: UUID
