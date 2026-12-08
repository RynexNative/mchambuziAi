"""LLM interface (CLAUDE.md principle 6: providers are swappable by configuration).

Every Mchambuzi AI call to an LLM asks for one JSON object that matches a schema. Providers only
transport the request; `ask_json` validates the answer with Pydantic and retries once on invalid
output (CLAUDE.md section 6), so that rule lives in one place for every provider.
"""

from __future__ import annotations

import logging
from typing import Any, Protocol

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """The provider could not answer (network, authentication, quota, model missing).

    Callers treat this as "LLM unavailable": the analysis goes on and results stay unverified.
    """


class LLM(Protocol):
    @property
    def provider(self) -> str: ...

    @property
    def model(self) -> str: ...

    def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> str:
        """Raw text of the model's answer, which should be JSON matching `schema`.

        Raises LLMError when the provider fails. Invalid output is returned as is.
        """
        ...


def json_schema[T: BaseModel](model: type[T]) -> dict[str, Any]:
    """The model's JSON schema, closed (`additionalProperties: false`), as providers require."""
    schema = model.model_json_schema()
    schema["additionalProperties"] = False
    schema["required"] = list(schema.get("properties", {}))
    return schema


def ask_json[T: BaseModel](llm: LLM, system: str, user: str, model: type[T]) -> T | None:
    """Ask for one `model` object. Retries once on invalid output, then returns None.

    LLMError (provider failure) propagates: it is not an answer, and the caller decides.
    """
    schema = json_schema(model)
    for attempt in (1, 2):
        text = llm.complete_json(system, user, schema)
        try:
            return model.model_validate_json(_strip_fences(text))
        except ValidationError as error:
            logger.warning(
                "invalid %s output from %s (attempt %d): %s",
                model.__name__,
                llm.model,
                attempt,
                error.errors()[:1],
            )
    return None


def _strip_fences(text: str) -> str:
    """Some local models wrap JSON in ```json fences even when asked for a schema."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        text = text.removesuffix("```").strip()
    return text
