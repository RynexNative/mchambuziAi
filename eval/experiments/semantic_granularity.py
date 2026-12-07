"""Semantic matching: compare chunks or sentences, and at which cosine threshold?

Repository documents are built from the reviewed benchmark pairs. Suspect documents hide one
planted passage among their own sentences:

- translation EN->SW: the Kiswahili translation of 1-3 consecutive sentences of an English
  repository document (the Kiswahili version is not in the repository);
- translation SW->EN: the reverse;
- paraphrase EN / SW: one sentence rewritten in the same language (`benchmark/paraphrases.csv`).

Clean documents contain own sentences only. Own sentences come from benchmark groups that are
not in the repository in either language, but they cover the same subject areas, so they test
false positives on topic-similar text.

Three ways of comparing are measured (suspect unit -> repository unit, top 5 neighbours):
chunk -> chunk, sentence -> sentence and sentence -> chunk. Chunks come from the real Phase 1
chunker.

Run from `eval/` (needs the `models` group and the backend's chunker):

    PYTHONPATH=../backend uv run --group models python experiments/semantic_granularity.py
"""

from __future__ import annotations

import csv
import random
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from app.domain.enums import Language, SectionKind
from app.ingestion.chunking import ChunkingConfig, chunk_document, split_sentences
from app.ingestion.types import SectionSpan, Span

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "benchmark" / "jozi_za_sentensi.csv"
PARAPHRASES = ROOT / "benchmark" / "paraphrases.csv"
RESULTS = ROOT / "experiments" / "semantic_granularity.md"

MODEL = "sentence-transformers/LaBSE"
SEED = 20261207
CHUNKING = ChunkingConfig(window_sentences=3, stride_sentences=2, max_words=90)
TOP_K = 5
THRESHOLDS = (0.60, 0.65, 0.70, 0.75, 0.80, 0.85)
DOCS_PER_LANGUAGE = 10
SENTENCES_PER_DOC = 20
OWN_SENTENCES = 12
TRANSLATION_TRIALS = 30
CLEAN_DOCS = 40


# --- Data ------------------------------------------------------------------------------------


@dataclass
class Doc:
    name: str
    text: str
    sentences: list[tuple[Span, frozenset[str]]]  # span and the pair ids it contains
    chunks: list[tuple[Span, frozenset[str]]] = field(default_factory=list)
    planted: Span | None = None
    planted_ids: frozenset[str] = frozenset()
    kind: str = "clean"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def sw_text(row: dict[str, str]) -> str:
    return (row["kiswahili_iliyokaguliwa"] or row["kiswahili_rasimu"]).strip()


def paraphrase_text(row: dict[str, str]) -> str:
    return (row["paraphrase_iliyokaguliwa"] or row["paraphrase_rasimu"]).strip()


def make_doc(name: str, parts: list[tuple[str, str]]) -> Doc:
    """`parts` are (pair id, sentence). Paragraphs of four sentences, chunked like Phase 1."""
    text, spans = "", []
    for i, (pair_id, sentence) in enumerate(parts):
        if i:
            text += "\n\n" if i % 4 == 0 else " "
        spans.append((Span(len(text), len(text) + len(sentence)), pair_id))
        text += sentence
    doc = Doc(name, text, [(span, frozenset({pid})) for span, pid in spans])
    body = [SectionSpan(SectionKind.BODY, Span(0, len(text)), excluded=False)]
    for chunk in chunk_document(text, body, [], CHUNKING, Language.EN):
        ids = frozenset(pid for span, pid in spans if span.overlaps(chunk.span))
        doc.chunks.append((chunk.span, ids))
    # Sentences as the chunker splits them (abbreviations can merge two benchmark sentences).
    doc.sentences = [
        (s, frozenset(pid for span, pid in spans if span.overlaps(s)))
        for s in split_sentences(text, Span(0, len(text)))
    ]
    return doc


def build(rng: random.Random) -> tuple[list[Doc], list[Doc]]:
    rows = {r["id"]: r for r in read_csv(PAIRS)}
    paraphrases = read_csv(PARAPHRASES)
    groups: dict[str, list[str]] = defaultdict(list)
    for pid, row in rows.items():
        groups[row["kundi"] or pid].append(pid)

    # Paraphrased originals go to the repository: English ones in English documents (set A),
    # Kiswahili ones in Kiswahili documents (set B). A pair is never in both languages.
    para_en = [p for p in paraphrases if p["lugha"] == "en"]
    para_sw = [p for p in paraphrases if p["lugha"] == "sw"]
    rng.shuffle(para_en)
    rng.shuffle(para_sw)
    para_en = para_en[:15]
    para_sw = [p for p in para_sw if p["chanzo_id"] not in {q["chanzo_id"] for q in para_en}][:15]
    size = DOCS_PER_LANGUAGE * SENTENCES_PER_DOC
    side_a = [p["chanzo_id"] for p in para_en]
    side_b = [p["chanzo_id"] for p in para_sw]
    forced = set(side_a) | set(side_b)
    units = [g for g in groups.values() if not set(g) & forced]
    rng.shuffle(units)
    own: list[str] = []
    for unit in units:
        if len(side_a) + len(unit) <= size:
            side_a.extend(unit)
        elif len(side_b) + len(unit) <= size:
            side_b.extend(unit)
        else:
            own.extend(unit)
    rng.shuffle(side_a)
    rng.shuffle(side_b)

    repository = []
    for language, side in (("en", side_a), ("sw", side_b)):
        for d in range(DOCS_PER_LANGUAGE):
            ids = side[d * SENTENCES_PER_DOC : (d + 1) * SENTENCES_PER_DOC]
            text = (
                (lambda p: rows[p]["english"].strip())
                if language == "en"
                else (lambda p: sw_text(rows[p]))
            )
            repository.append(make_doc(f"repo-{language}-{d}", [(p, text(p)) for p in ids]))

    def own_parts(language: str, n: int) -> list[tuple[str, str]]:
        picked = rng.sample(own, n)
        if language == "en":
            return [(f"own-{p}", rows[p]["english"].strip()) for p in picked]
        return [(f"own-{p}", sw_text(rows[p])) for p in picked]

    suspects = []

    def plant(kind: str, language: str, planted: list[tuple[str, str]], trial: int) -> None:
        body = own_parts(language, OWN_SENTENCES)
        at = rng.randrange(OWN_SENTENCES + 1)
        doc = make_doc(f"{kind}-{trial}", body[:at] + planted + body[at:])
        first = doc.sentences[0][0]
        planted_spans = [s for s, ids in doc.sentences if ids & {p for p, _ in planted}]
        first = planted_spans[0]
        doc.planted = Span(first.start, planted_spans[-1].end)
        doc.planted_ids = frozenset(p for p, _ in planted)
        doc.kind = kind
        suspects.append(doc)

    for length in (1, 2, 3):
        for trial in range(TRANSLATION_TRIALS):
            for kind, side, language, text in (
                (f"translation EN->SW, {length} sent.", side_a, "sw", lambda p: sw_text(rows[p])),
                (f"translation SW->EN, {length} sent.", side_b, "en", lambda p: rows[p]["english"]),
            ):
                d = rng.randrange(DOCS_PER_LANGUAGE)
                start = rng.randrange(SENTENCES_PER_DOC - length + 1)
                ids = side[d * SENTENCES_PER_DOC + start : d * SENTENCES_PER_DOC + start + length]
                plant(kind, language, [(p, text(p).strip()) for p in ids], trial)
    for trial, row in enumerate(para_en):
        plant("paraphrase EN, 1 sent.", "en", [(row["chanzo_id"], paraphrase_text(row))], trial)
    for trial, row in enumerate(para_sw):
        plant("paraphrase SW, 1 sent.", "sw", [(row["chanzo_id"], paraphrase_text(row))], trial)
    for i in range(CLEAN_DOCS):
        language = rng.choice(("en", "sw"))
        suspects.append(make_doc(f"clean-{i}", own_parts(language, OWN_SENTENCES + 2)))
    return repository, suspects


# --- Embedding and search --------------------------------------------------------------------


class Embedder:
    def __init__(self) -> None:
        self.model = SentenceTransformer(MODEL, device="cpu")
        self.cache: dict[str, np.ndarray] = {}
        self.seconds = 0.0

    def __call__(self, texts: list[str]) -> np.ndarray:
        missing = sorted({t for t in texts if t not in self.cache})
        if missing:
            started = time.perf_counter()
            vectors = self.model.encode(missing, batch_size=32, normalize_embeddings=True)
            self.seconds += time.perf_counter() - started
            self.cache.update(zip(missing, vectors, strict=True))
        return np.stack([self.cache[t] for t in texts])


@dataclass(frozen=True)
class Unit:
    doc: Doc
    span: Span
    ids: frozenset[str]

    @property
    def text(self) -> str:
        return self.doc.text[self.span.start : self.span.end]


def units(docs: list[Doc], level: str) -> list[Unit]:
    return [
        Unit(d, span, ids)
        for d in docs
        for span, ids in (d.sentences if level == "sentence" else d.chunks)
    ]


@dataclass
class Outcome:
    found: dict[str, list[bool]] = field(default_factory=lambda: defaultdict(list))
    clean_flagged: int = 0
    wrong_chars: int = 0
    own_chars: int = 0


def evaluate(
    embed: Embedder,
    repository: list[Doc],
    suspects: list[Doc],
    suspect_level: str,
    repo_level: str,
) -> dict[float, Outcome]:
    repo_units = units(repository, repo_level)
    repo_matrix = embed([u.text for u in repo_units])
    outcomes = {t: Outcome() for t in THRESHOLDS}
    for doc in suspects:
        doc_units = units([doc], suspect_level)
        scores = embed([u.text for u in doc_units]) @ repo_matrix.T
        top = np.argsort(-scores, axis=1)[:, :TOP_K]
        for threshold, outcome in outcomes.items():
            hit = False
            wrong: set[int] = set()
            any_match = False
            for row, unit in enumerate(doc_units):
                neighbours = [repo_units[j] for j in top[row] if scores[row, j] >= threshold]
                if not neighbours:
                    continue
                any_match = True
                in_plant = doc.planted is not None and unit.span.overlaps(doc.planted)
                if in_plant and any(n.ids & doc.planted_ids for n in neighbours):
                    hit = True
                if not in_plant:
                    wrong.update(range(unit.span.start, unit.span.end))
            if doc.planted is None:
                outcome.clean_flagged += any_match
                continue
            outcome.found[doc.kind].append(hit)
            plant_chars = set(range(doc.planted.start, doc.planted.end))
            outcome.wrong_chars += len(wrong - plant_chars)
            outcome.own_chars += len(doc.text) - len(plant_chars)
    return outcomes


def main() -> None:
    rng = random.Random(SEED)
    repository, suspects = build(rng)
    embed = Embedder()
    clean_total = sum(d.planted is None for d in suspects)
    kinds = sorted({d.kind for d in suspects if d.planted is not None})
    lines = [
        "# Semantic matching: unit size and cosine threshold",
        "",
        f"Generated by `eval/experiments/semantic_granularity.py` (seed {SEED}, {MODEL}).",
        f"Repository: {len(repository)} documents of {SENTENCES_PER_DOC} sentences "
        f"({DOCS_PER_LANGUAGE} EN, {DOCS_PER_LANGUAGE} SW). Suspects: "
        f"{len(suspects) - clean_total} with one planted passage among {OWN_SENTENCES} own "
        f"sentences; {clean_total} clean. Top {TOP_K} neighbours per suspect unit.",
        "",
        "Found: the planted passage matched a repository unit containing its source. "
        "Clean flagged: clean documents with any match. Own text matched: share of the "
        "suspects' own characters inside a matched unit.",
        "",
    ]
    for suspect_level, repo_level in (
        ("chunk", "chunk"),
        ("sentence", "sentence"),
        ("sentence", "chunk"),
    ):
        outcomes = evaluate(embed, repository, suspects, suspect_level, repo_level)
        lines += [
            f"## Suspect {suspect_level} -> repository {repo_level}",
            "",
            "| Threshold | " + " | ".join(kinds) + " | Clean flagged | Own text matched |",
            "|---|" + "---|" * (len(kinds) + 2),
        ]
        for threshold, outcome in outcomes.items():
            cells = [f"{sum(outcome.found[k])}/{len(outcome.found[k])}" for k in kinds]
            lines.append(
                f"| {threshold:.2f} | "
                + " | ".join(cells)
                + f" | {outcome.clean_flagged}/{clean_total}"
                + f" | {100 * outcome.wrong_chars / outcome.own_chars:.1f}% |"
            )
        lines.append("")
    repo_sentences = sum(len(d.sentences) for d in repository)
    repo_chunks = sum(len(d.chunks) for d in repository)
    lines += [
        "## Cost",
        "",
        f"Repository vectors: {repo_sentences} sentences or {repo_chunks} chunks "
        f"({repo_sentences / repo_chunks:.1f}x as many for sentences). "
        f"Embedding all {len(embed.cache)} distinct texts took {embed.seconds:.0f} s on CPU "
        f"({len(embed.cache) / embed.seconds:.0f} texts/s).",
        "",
    ]
    RESULTS.write_text("\n".join(lines), encoding="utf-8")
    sys.stdout.write("\n".join(lines))


if __name__ == "__main__":
    main()
