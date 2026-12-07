"""LLM verification of one candidate match (pipeline step 6).

Only the suspect passage and the source passage are sent, never the whole document
(CLAUDE.md principle 3). The prompt lives in versioned files under `prompts/`; the version is
recorded in each analysis so results can be reproduced.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.enums import Language, MatchType
from app.llm.base import LLM, ask_json

PROMPT_VERSION = "verify_v1"
PROMPTS = Path(__file__).parent / "prompts"
# Long merged passages are cut so they fit a small local model's context window. The cut is
# marked, so the model knows the passage continues.
MAX_PASSAGE_CHARS = 2000
CUT_MARK = " [...]"

LANGUAGE_NAMES = {Language.EN: "English", Language.SW: "Kiswahili", Language.MIXED: "mixed"}
EXPLANATION_LANGUAGES = {"en": "English", "sw": "Kiswahili"}

LLMVerdict = Literal["plagiarism", "common_academic_phrase", "properly_cited", "false_match"]


class Verification(BaseModel):
    # The explanation comes first, so models reason before they commit to a verdict.
    explanation: str = Field(min_length=1, max_length=800)
    verdict: LLMVerdict
    confidence: float = Field(ge=0.0, le=1.0)


@cache
def prompt(part: Literal["system", "user"]) -> str:
    return (PROMPTS / f"{PROMPT_VERSION}.{part}.md").read_text(encoding="utf-8")


def clip(text: str) -> str:
    text = text.strip()
    if len(text) <= MAX_PASSAGE_CHARS:
        return text
    return text[:MAX_PASSAGE_CHARS].rsplit(" ", 1)[0] + CUT_MARK


def user_message(
    suspect: str,
    source: str,
    *,
    match_type: MatchType,
    similarity: float,
    suspect_language: Language,
    source_language: Language,
    explanation_language: str,
) -> str:
    return prompt("user").format(
        match_type=match_type.value,
        similarity=f"{similarity:.2f}",
        suspect_language=LANGUAGE_NAMES[suspect_language],
        source_language=LANGUAGE_NAMES[source_language],
        suspect=clip(suspect),
        source=clip(source),
        explanation_language=EXPLANATION_LANGUAGES[explanation_language],
    )


def verify_match(
    llm: LLM,
    suspect: str,
    source: str,
    *,
    match_type: MatchType,
    similarity: float,
    suspect_language: Language,
    source_language: Language,
    explanation_language: str = "en",
) -> Verification | None:
    """The LLM's verdict, or None when it gave invalid output twice (the match stays
    unverified). Raises LLMError when the provider is unavailable."""
    message = user_message(
        suspect,
        source,
        match_type=match_type,
        similarity=similarity,
        suspect_language=suspect_language,
        source_language=source_language,
        explanation_language=explanation_language,
    )
    return ask_json(llm, prompt("system"), message, Verification)
