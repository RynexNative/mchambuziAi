"""Verification stage of the analysis job: an LLM verdict for each semantic passage.

Exact copies are not sent to the LLM (CLAUDE.md section 4). When the LLM is unavailable, the
analysis still completes: the remaining passages stay `unverified`, and the snapshot says so.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from app.core.config import Settings
from app.detection.merge import Candidate
from app.domain.enums import Language, MatchType
from app.ingestion.language import detect_text
from app.llm import LLM, LLMError
from app.llm.verify import PROMPT_VERSION, Verification, verify_match

logger = logging.getLogger(__name__)
VERIFIED_TYPES = (MatchType.PARAPHRASE, MatchType.TRANSLATION)

LLMFactory = Callable[[], LLM]
Progress = Callable[[int, int], None]  # (done, total)


def verification_snapshot(settings: Settings) -> dict[str, Any]:
    return {
        "provider": settings.llm_provider,
        "model": settings.llm_model,
        "prompt_version": PROMPT_VERSION,
        "explanation_language": settings.explanation_language,
        "match_types": [t.value for t in VERIFIED_TYPES],
    }


@dataclass
class VerificationRun:
    results: dict[int, Verification]  # passage index -> verdict
    status: str  # "completed", "partial" (some invalid output), "unavailable", "not_needed"
    attempted: int
    invalid: int


def verify_passages(
    passages: Sequence[Candidate],
    suspect_text: str,
    source_texts: dict[str, str],
    snapshot: dict[str, Any],
    llm: LLM | None,
    progress: Progress,
) -> VerificationRun:
    todo = [i for i, p in enumerate(passages) if p.match_type in VERIFIED_TYPES]
    if not todo:
        return VerificationRun({}, "not_needed", 0, 0)
    if llm is None:
        return VerificationRun({}, "unavailable", 0, 0)
    results: dict[int, Verification] = {}
    invalid = 0
    for done, index in enumerate(todo):
        passage = passages[index]
        suspect = suspect_text[passage.start : passage.end]
        source = source_texts[passage.source_id][passage.source_start : passage.source_end]
        try:
            verdict = verify_match(
                llm,
                suspect,
                source,
                match_type=passage.match_type,
                similarity=passage.similarity,
                suspect_language=detect_text(suspect) or Language.MIXED,
                source_language=detect_text(source) or Language.MIXED,
                explanation_language=snapshot["explanation_language"],
            )
        except LLMError:
            logger.warning("LLM unavailable after %d/%d passages", done, len(todo), exc_info=True)
            return VerificationRun(results, "unavailable", done, invalid)
        if verdict is None:
            invalid += 1
        else:
            results[index] = verdict
        progress(done + 1, len(todo))
    return VerificationRun(results, "partial" if invalid else "completed", len(todo), invalid)


def connect_llm(llm_factory: LLMFactory | None, snapshot: dict[str, Any] | None) -> LLM | None:
    """The LLM the analysis snapshot names, or None when it cannot be used."""
    if llm_factory is None or snapshot is None:
        return None
    try:
        llm = llm_factory()
    except LLMError:
        logger.warning("LLM client could not be created", exc_info=True)
        return None
    if (llm.provider, llm.model) != (snapshot["provider"], snapshot["model"]):
        # The analysis was configured for another model; using a different one would make
        # the stored snapshot wrong.
        logger.warning(
            "analysis wants %s/%s, worker has %s/%s",
            snapshot["provider"],
            snapshot["model"],
            llm.provider,
            llm.model,
        )
        return None
    return llm
