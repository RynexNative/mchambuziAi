"""File storage behind an interface (local now, S3-compatible later)."""

from __future__ import annotations

from app.core.config import Settings
from app.storage.base import Storage
from app.storage.local import LocalStorage


def get_storage(settings: Settings) -> Storage:
    if settings.storage_backend == "local":
        return LocalStorage(settings.storage_path)
    raise NotImplementedError("S3 storage arrives after the MVP")
