"""A group in an institution's thesis library (faculty, department, subject...).

Every library document belongs to exactly one category of its institution. Categories only
organise the library; detection always compares with the whole library.
"""

import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

MAX_CATEGORY_NAME = 120
MAX_CATEGORY_DESCRIPTION = 300


class LibraryCategory(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "library_categories"
    __table_args__ = (UniqueConstraint("institution_id", "name"),)

    institution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(MAX_CATEGORY_NAME))
    description: Mapped[str | None] = mapped_column(String(MAX_CATEGORY_DESCRIPTION))
