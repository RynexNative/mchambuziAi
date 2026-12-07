"""A local model served by Ollama (LLM_PROVIDER=ollama). Nothing leaves the server."""

from __future__ import annotations

from typing import Any

import httpx2 as httpx

from app.llm.base import LLMError


class OllamaLLM:
    def __init__(
        self,
        model: str,
        base_url: str,
        timeout: float = 300.0,
        client: httpx.Client | None = None,
    ) -> None:
        # CPU inference is slow: a few seconds to a minute per answer for small models.
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)
        self._model = model

    @property
    def provider(self) -> str:
        return "ollama"

    @property
    def model(self) -> str:
        return self._model

    def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> str:
        body = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "format": schema,  # Ollama constrains decoding to this JSON schema
            "stream": False,
            # Room for the prompt and two clipped passages; Ollama's default window is smaller.
            "options": {"temperature": 0, "num_ctx": 4096},
        }
        try:
            response = self._client.post("/api/chat", json=body)
            response.raise_for_status()
            content = response.json()["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError) as error:
            raise LLMError(f"ollama: {type(error).__name__}: {error}") from error
        return str(content)
