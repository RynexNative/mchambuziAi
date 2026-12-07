"""LLM-written search queries for external sources (pipeline step 4c).

Only a few short passages of the document are sent, one at a time, never the whole document
(CLAUDE.md principle 3).
"""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from app.llm.base import LLM, ask_json
from app.llm.verify import clip

PROMPT_VERSION = "queries_v1"
PROMPTS = Path(__file__).parent / "prompts"


class SearchQueries(BaseModel):
    queries: list[str] = Field(min_length=1, max_length=2)


@cache
def prompt(part: Literal["system", "user"]) -> str:
    return (PROMPTS / f"{PROMPT_VERSION}.{part}.md").read_text(encoding="utf-8")


def write_queries(llm: LLM, passage: str) -> list[str]:
    """Up to two cleaned queries; empty when the model gave invalid output twice.

    Raises LLMError when the provider is unavailable.
    """
    answer = ask_json(
        llm, prompt("system"), prompt("user").format(passage=clip(passage)), SearchQueries
    )
    if answer is None:
        return []
    cleaned = []
    for query in answer.queries:
        words = query.replace('"', " ").split()[:12]
        if len(words) >= 2:
            cleaned.append(" ".join(words))
    return cleaned
