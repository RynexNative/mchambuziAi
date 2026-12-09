"""The ORM models, the Pydantic schemas and CLAUDE.md section 9 must agree."""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy import inspect

from app.domain import enums
from app.models import Analysis, Base, Chunk, Document, Match, Section
from app.schemas import (
    REPORT_DISCLAIMER,
    AnalysisRead,
    ChunkRead,
    DocumentRead,
    MatchRead,
    Report,
    SectionRead,
)

SCHEMA_TO_MODEL: list[tuple[type[BaseModel], type[Base]]] = [
    (DocumentRead, Document),
    (SectionRead, Section),
    (ChunkRead, Chunk),
    (MatchRead, Match),
    (AnalysisRead, Analysis),
]

# Copied from CLAUDE.md section 9. If this test fails, update both places on purpose.
CONTRACT_VALUES: dict[type[StrEnum], set[str]] = {
    enums.Language: {"en", "sw", "mixed"},
    enums.DocumentStatus: {"uploaded", "extracted", "failed"},
    enums.DocumentPurpose: {"check", "library"},
    enums.SectionKind: {
        "title_page",
        "toc",
        "abstract",
        "body",
        "references",
        "appendix",
        "other",
    },
    enums.SourceType: {
        "repository",
        "openalex",
        "crossref",
        "core",
        "semantic_scholar",
        "web",
    },
    enums.MatchType: {"exact", "paraphrase", "translation"},
    enums.Verdict: {
        "plagiarism",
        "common_academic_phrase",
        "properly_cited",
        "false_match",
        "unverified",
    },
    enums.AnalysisStatus: {"queued", "running", "completed", "failed"},
}


@pytest.mark.parametrize(("schema", "model"), SCHEMA_TO_MODEL)
def test_every_schema_field_is_a_model_column(schema: type[BaseModel], model: type[Base]) -> None:
    columns = {column.key for column in inspect(model).columns}
    assert set(schema.model_fields) <= columns


@pytest.mark.parametrize(("enum_cls", "expected"), CONTRACT_VALUES.items())
def test_enum_values_match_contract(enum_cls: type[StrEnum], expected: set[str]) -> None:
    assert {member.value for member in enum_cls} == expected


def chunk_payload(**overrides: object) -> dict[str, object]:
    return {
        "id": uuid4(),
        "document_id": uuid4(),
        "index": 0,
        "text": "Utafiti huu unachunguza athari za mabadiliko ya tabianchi kwa wakulima.",
        "start_char": 0,
        "end_char": 71,
        "language": "sw",
        "excluded": False,
        "exclusion_reason": None,
        **overrides,
    }


def test_chunk_keeps_kiswahili_text_intact() -> None:
    chunk = ChunkRead.model_validate(chunk_payload())
    assert chunk.language is enums.Language.SW
    assert ChunkRead.model_validate_json(chunk.model_dump_json()) == chunk


def test_chunk_rejects_reversed_span() -> None:
    with pytest.raises(ValidationError, match="end_char"):
        ChunkRead.model_validate(chunk_payload(start_char=50, end_char=10))


def test_match_similarity_must_be_in_unit_interval() -> None:
    payload = {
        "id": uuid4(),
        "analysis_id": uuid4(),
        "chunk_id": uuid4(),
        "source_type": "repository",
        "source_ref": str(uuid4()),
        "source_title": None,
        "source_text": "...",
        "match_type": "translation",
        "similarity": 1.2,
        "verdict": "unverified",
        "confidence": None,
        "explanation": None,
        "excluded_by_user": False,
    }
    with pytest.raises(ValidationError, match="similarity"):
        MatchRead.model_validate(payload)


def test_report_always_carries_the_disclaimer() -> None:
    report = Report(
        analysis_id=uuid4(),
        similarity_percent=0.0,
        total_words=0,
        matched_words=0,
        by_source=[],
        by_type={},
        matches=[],
    )
    assert report.disclaimer == REPORT_DISCLAIMER


def test_analysis_progress_is_bounded() -> None:
    with pytest.raises(ValidationError, match="progress"):
        AnalysisRead(
            id=uuid4(),
            document_id=uuid4(),
            status=enums.AnalysisStatus.RUNNING,
            progress=101,
            stage="detection",
            config_snapshot={},
            error=None,
            created_at=datetime.now(UTC),
            completed_at=None,
        )
