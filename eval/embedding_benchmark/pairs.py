"""Load and validate the reviewed EN-SW sentence pairs (eval/benchmark/jozi_za_sentensi.csv)."""

from __future__ import annotations

import csv
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

COL_ID = "id"
COL_DOMAIN = "eneo"
COL_GROUP = "kundi"  # optional: id shared by near-identical hard pairs
COL_DIFFICULTY = "aina_ugumu"  # optional: rahisi, msingi, kukanusha, namba, ...
DEFAULT_DIFFICULTY = "rahisi"
COL_ENGLISH = "english"
COL_DRAFT = "kiswahili_rasimu"
COL_REVIEWED = "kiswahili_iliyokaguliwa"
COL_STATUS = "hali"
REQUIRED_COLUMNS = (COL_ID, COL_DOMAIN, COL_ENGLISH, COL_DRAFT, COL_REVIEWED, COL_STATUS)


class ReviewStatus(StrEnum):
    """Values the reviewer writes in the `hali` column."""

    PENDING = "inasubiri"
    APPROVED = "sawa"
    CORRECTED = "imerekebishwa"
    REJECTED = "ikataliwe"


class PairFileError(ValueError):
    """The pairs file is malformed. The message names the line to fix."""


@dataclass(frozen=True)
class SentencePair:
    pair_id: str
    domain: str
    english: str
    kiswahili: str
    status: ReviewStatus
    group: str = ""  # empty for pairs that are not part of a hard group
    difficulty: str = DEFAULT_DIFFICULTY


@dataclass(frozen=True)
class PairSet:
    pairs: tuple[SentencePair, ...]  # usable pairs (rejected ones removed)
    rejected: int
    pending: int

    @property
    def is_fully_reviewed(self) -> bool:
        return self.pending == 0


def read_pairs(path: Path) -> PairSet:
    """Read the CSV the reviewer edited. Accepts `,` `;` or tab, with or without a UTF-8 BOM."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise PairFileError(f"{path} is not UTF-8. Save it again as 'CSV UTF-8'.") from exc
    lines = text.splitlines()
    if not lines:
        raise PairFileError(f"{path} is empty.")
    reader = csv.DictReader(lines, delimiter=_detect_delimiter(lines[0]))
    _check_columns(reader.fieldnames)
    return parse_rows(reader)


def parse_rows(rows: Iterable[Mapping[str, str | None]]) -> PairSet:
    """Validate rows and keep the pairs the benchmark should use."""
    pairs: list[SentencePair] = []
    seen: set[str] = set()
    rejected = pending = 0
    for line_no, row in enumerate(rows, start=2):  # line 1 is the header
        pair = _parse_row(row, line_no)
        if pair.pair_id in seen:
            raise PairFileError(f"line {line_no}: duplicate id {pair.pair_id!r}")
        seen.add(pair.pair_id)
        if pair.status is ReviewStatus.REJECTED:
            rejected += 1
            continue
        if pair.status is ReviewStatus.PENDING:
            pending += 1
        pairs.append(pair)
    if not pairs:
        raise PairFileError("no usable pairs")
    return PairSet(pairs=tuple(pairs), rejected=rejected, pending=pending)


def _parse_row(row: Mapping[str, str | None], line_no: int) -> SentencePair:
    def cell(column: str) -> str:
        return (row.get(column) or "").strip()

    status = _parse_status(cell(COL_STATUS), line_no)
    english, draft, reviewed = cell(COL_ENGLISH), cell(COL_DRAFT), cell(COL_REVIEWED)
    if status is ReviewStatus.CORRECTED and not reviewed:
        raise PairFileError(
            f"line {line_no}: status is {status.value!r} but {COL_REVIEWED!r} is empty"
        )
    kiswahili = reviewed or draft
    if status is not ReviewStatus.REJECTED and not (english and kiswahili):
        raise PairFileError(f"line {line_no}: English or Kiswahili text is missing")
    return SentencePair(
        pair_id=cell(COL_ID),
        domain=cell(COL_DOMAIN),
        english=english,
        kiswahili=kiswahili,
        status=status,
        group=cell(COL_GROUP),
        difficulty=cell(COL_DIFFICULTY) or DEFAULT_DIFFICULTY,
    )


def _parse_status(value: str, line_no: int) -> ReviewStatus:
    try:
        return ReviewStatus(value.lower())
    except ValueError:
        allowed = ", ".join(s.value for s in ReviewStatus)
        raise PairFileError(
            f"line {line_no}: {COL_STATUS!r} is {value!r}; expected one of: {allowed}"
        ) from None


def _check_columns(fieldnames: Iterable[str] | None) -> None:
    present = {name.strip() for name in fieldnames or ()}
    missing = [c for c in REQUIRED_COLUMNS if c not in present]
    if missing:
        raise PairFileError(f"missing columns: {', '.join(missing)}")


def _detect_delimiter(header: str) -> str:
    # Spreadsheet programs in some locales save CSV with ';' instead of ','.
    return max((",", ";", "\t"), key=header.count)
