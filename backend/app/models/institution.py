"""Institution (university) that owns users and repository documents."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class Institution(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "institutions"

    name: Mapped[str] = mapped_column(String(255), unique=True)
