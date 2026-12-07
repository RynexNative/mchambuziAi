"""Institution (university) that owns users and repository documents."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class Institution(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "institutions"

    name: Mapped[str] = mapped_column(String(255), unique=True)
    # A suspended institution's users cannot log in; nothing is deleted.
    is_active: Mapped[bool] = mapped_column(default=True, server_default="true")
