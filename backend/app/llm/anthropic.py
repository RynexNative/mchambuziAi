"""Claude through the official Anthropic SDK (LLM_PROVIDER=anthropic)."""

from __future__ import annotations

from typing import Any, Literal

import anthropic
from anthropic.types import MessageParam, OutputConfigParam

from app.llm.base import LLMError

# Verification and query writing are short classification-style tasks; low effort keeps them
# fast and cheap. Thinking stays adaptive (the current models do not allow turning it off).
MAX_TOKENS = 4096


class AnthropicLLM:
    def __init__(
        self,
        model: str,
        api_key: str,
        effort: Literal["low", "medium", "high"],
        timeout: float = 60.0,
    ) -> None:
        # An empty key falls back to the SDK's own resolution (ANTHROPIC_API_KEY,
        # ANTHROPIC_AUTH_TOKEN or an `ant auth login` profile).
        try:
            self._client = anthropic.Anthropic(api_key=api_key or None, timeout=timeout)
        except anthropic.AnthropicError as error:  # no credentials found
            raise LLMError(f"anthropic: {type(error).__name__}") from error
        self._model = model
        self._effort = effort

    @property
    def provider(self) -> str:
        return "anthropic"

    @property
    def model(self) -> str:
        return self._model

    def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> str:
        messages: list[MessageParam] = [{"role": "user", "content": user}]
        output: OutputConfigParam = {
            "effort": self._effort,
            "format": {"type": "json_schema", "schema": schema},
        }
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=messages,
                output_config=output,
            )
        except anthropic.APIError as error:  # connection, auth, rate limit, server errors
            raise LLMError(f"anthropic: {type(error).__name__}") from error
        if response.stop_reason == "refusal":
            return ""  # not valid JSON: counted as invalid output, then left unverified
        return "".join(block.text for block in response.content if block.type == "text")
