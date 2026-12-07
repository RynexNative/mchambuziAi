from fnmatch import fnmatch
from pathlib import Path

import huggingface_hub
import pytest

from app.embeddings.local import download

# Files in the real sentence-transformers/LaBSE repository.
LABSE_REPO = [
    "config.json",
    "model.safetensors",
    "pytorch_model.bin",
    "tf_model.h5",
    "onnx/model.onnx",
    "openvino/openvino_model.bin",
    "tokenizer.json",
    "vocab.txt",
    "modules.json",
    "2_Dense/model.safetensors",
    "2_Dense/pytorch_model.bin",
    "1_Pooling/config.json",
]


def fake_hub(monkeypatch: pytest.MonkeyPatch, root: Path, repo: list[str]) -> list[list[str]]:
    """Fake snapshot_download: 'downloads' the repo files the patterns select into `root`."""
    fetched: list[list[str]] = []

    def snapshot_download(_name, *, revision, allow_patterns, ignore_patterns):
        files = [
            f
            for f in repo
            if any(fnmatch(f, p) for p in allow_patterns)
            and not any(fnmatch(f, p) for p in ignore_patterns)
        ]
        for f in files:
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).touch()
        fetched.append(files)
        return str(root)

    monkeypatch.setattr(huggingface_hub, "snapshot_download", snapshot_download)
    return fetched


def test_only_pytorch_files_are_downloaded(monkeypatch, tmp_path) -> None:
    fetched = fake_hub(monkeypatch, tmp_path, LABSE_REPO)
    assert download("sentence-transformers/LaBSE", None) == str(tmp_path)
    [files] = fetched
    assert "model.safetensors" in files
    assert "2_Dense/model.safetensors" in files
    assert "1_Pooling/config.json" in files
    assert not [f for f in files if f.endswith((".bin", ".h5", ".onnx"))]


def test_bin_weights_are_used_when_a_repo_has_no_safetensors(monkeypatch, tmp_path) -> None:
    repo = ["config.json", "pytorch_model.bin", "openvino/openvino_model.bin", "vocab.txt"]
    fetched = fake_hub(monkeypatch, tmp_path, repo)
    download("old/model", "abc123")
    assert fetched[-1] == ["config.json", "pytorch_model.bin", "vocab.txt"]
