from pathlib import Path

import pytest

from app.storage.base import document_key
from app.storage.local import LocalStorage


def test_save_load_delete(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    key = document_key("abc", ".pdf")
    storage.save(key, b"%PDF-1.7")
    assert storage.load(key) == b"%PDF-1.7"
    storage.delete(key)
    storage.delete(key)  # deleting twice is fine
    with pytest.raises(FileNotFoundError):
        storage.load(key)


def test_overwrite_leaves_no_temp_files(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)
    storage.save("documents/a.pdf", b"one")
    storage.save("documents/a.pdf", b"two")
    assert storage.load("documents/a.pdf") == b"two"
    assert [p.name for p in (tmp_path / "documents").iterdir()] == ["a.pdf"]


@pytest.mark.parametrize("key", ["../outside.pdf", "/etc/passwd", "documents/../../x"])
def test_keys_cannot_escape_the_root(tmp_path: Path, key: str) -> None:
    with pytest.raises(ValueError, match="escapes"):
        LocalStorage(tmp_path / "root").save(key, b"x")
