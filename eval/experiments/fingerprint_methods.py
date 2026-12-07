"""Compare two exact-match methods on synthetic documents with planted copies.

Method A (CLAUDE.md as written): MinHash over each chunk's word 5-gram shingles, LSH lookup,
then the chunk pair matches when its Jaccard similarity reaches the threshold.

Method B (winnowing): winnowed shingle hashes in an inverted index find candidate chunks; a pair
matches when it shares a run of consecutive shingles covering at least MIN_MATCH_WORDS words.

Documents are built from the 600 reviewed EN/SW sentence pairs (`eval/benchmark/`) and chunked
with the real Phase 1 chunker. Repository documents and the suspects' own sentences use disjoint
sentences, so every match outside a planted copy is a false positive.

Run from `backend/` (needs the backend's chunker and `datasketch`):

    PYTHONPATH=. uv run --with datasketch python ../eval/experiments/fingerprint_methods.py
"""

from __future__ import annotations

import csv
import hashlib
import random
import re
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from datasketch import MinHash, MinHashLSH  # type: ignore[import-untyped]

from app.domain.enums import Language, SectionKind
from app.ingestion.chunking import ChunkingConfig, chunk_document
from app.ingestion.types import SectionSpan, Span

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "benchmark" / "jozi_za_sentensi.csv"
RESULTS = ROOT / "experiments" / "fingerprint_methods.md"

SEED = 20261207
SHINGLE = 5
MIN_WORDS = 8
PERMUTATIONS = 128
CHUNKING = ChunkingConfig(window_sentences=3, stride_sentences=2, max_words=90)
REPO_DOCS_PER_LANGUAGE = 20
SENTENCES_PER_REPO_DOC = 20
OWN_SENTENCES = 12
TRIALS = 40
COPY_LENGTHS = (1, 2, 3, 5)
EDITS = ("exact", "light")  # light: one word in eight replaced
CLEAN_DOCS = 40
_WORD = re.compile(r"\w+")


# --- Documents -------------------------------------------------------------------------------


@dataclass
class Doc:
    name: str
    text: str
    chunks: list[tuple[Span, str]]
    planted: Span | None = None  # suspect only: where the copy sits
    source: str | None = None  # suspect only: which repository doc it came from
    source_span: Span | None = None


def load_groups() -> dict[str, list[list[str]]]:
    """Sentences per language, kept in their benchmark groups.

    Grouped sentences are deliberate near-duplicates (negations, swapped numbers) and share long
    phrases, so a group must stay entirely on one side: repository or suspect.
    """
    with PAIRS.open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[row["kundi"] or row["id"]].append(row)
    return {
        "en": [[r["english"].strip() for r in g] for g in groups.values()],
        "sw": [
            [(r["kiswahili_iliyokaguliwa"] or r["kiswahili_rasimu"]).strip() for r in g]
            for g in groups.values()
        ],
    }


def join(sentences: list[str]) -> tuple[str, list[Span]]:
    """Paragraphs of four sentences; returns the text and each sentence's span."""
    text, spans = "", []
    for i, sentence in enumerate(sentences):
        if i:
            text += "\n\n" if i % 4 == 0 else " "
        spans.append(Span(len(text), len(text) + len(sentence)))
        text += sentence
    return text, spans


def chunk(name: str, text: str) -> Doc:
    body = [SectionSpan(SectionKind.BODY, Span(0, len(text)), excluded=False)]
    spans = chunk_document(text, body, [], CHUNKING, Language.EN)
    return Doc(name, text, [(c.span, c.text) for c in spans])


def light_edit(sentence: str, rng: random.Random) -> str:
    words = sentence.split()
    for position in rng.sample(range(len(words)), max(1, len(words) // 8)):
        words[position] = f"zz{rng.randrange(10**6)}"
    return " ".join(words)


def build(rng: random.Random) -> tuple[list[Doc], list[Doc], list[Doc]]:
    size = REPO_DOCS_PER_LANGUAGE * SENTENCES_PER_REPO_DOC
    repo_sentences: dict[str, list[list[str]]] = {}
    own: dict[str, list[str]] = {}
    order = list(range(len(load_groups()["en"])))
    rng.shuffle(order)  # same split for both languages, so a pair never crosses sides
    for language, groups in load_groups().items():
        repo_pool: list[str] = []
        own[language] = []
        for g in order:
            target = repo_pool if len(repo_pool) < size else own[language]
            target.extend(groups[g])
        rng.shuffle(repo_pool)
        repo_sentences[language] = [
            repo_pool[i : i + SENTENCES_PER_REPO_DOC]
            for i in range(0, size, SENTENCES_PER_REPO_DOC)
        ]

    repository: dict[str, Doc] = {}
    repo_spans: dict[str, list[Span]] = {}
    for language, docs in repo_sentences.items():
        for i, doc_sentences in enumerate(docs):
            name = f"repo-{language}-{i}"
            text, spans = join(doc_sentences)
            repository[name] = chunk(name, text)
            repo_spans[name] = spans

    suspects = []
    for length in COPY_LENGTHS:
        for edit in EDITS:
            for trial in range(TRIALS):
                language = rng.choice(("en", "sw"))
                source = f"repo-{language}-{rng.randrange(REPO_DOCS_PER_LANGUAGE)}"
                first = rng.randrange(SENTENCES_PER_REPO_DOC - length + 1)
                copied = repo_sentences[language][int(source.rsplit("-", 1)[1])][
                    first : first + length
                ]
                if edit == "light":
                    copied = [light_edit(s, rng) for s in copied]
                body = rng.sample(own[language], OWN_SENTENCES)
                at = rng.randrange(OWN_SENTENCES + 1)
                text, spans = join(body[:at] + copied + body[at:])
                doc = chunk(f"suspect-{length}-{edit}-{trial}", text)
                doc.planted = Span(spans[at].start, spans[at + length - 1].end)
                doc.source = source
                source_spans = repo_spans[source]
                doc.source_span = Span(
                    source_spans[first].start, source_spans[first + length - 1].end
                )
                suspects.append(doc)

    clean = [
        chunk(f"clean-{i}", join(rng.sample(own[rng.choice(("en", "sw"))], OWN_SENTENCES + 3))[0])
        for i in range(CLEAN_DOCS)
    ]
    return list(repository.values()), suspects, clean


# --- Shingles --------------------------------------------------------------------------------


def words(text: str, offset: int) -> list[tuple[str, Span]]:
    return [
        (m.group().lower(), Span(offset + m.start(), offset + m.end()))
        for m in _WORD.finditer(text)
    ]


def shingles(tokens: list[tuple[str, Span]]) -> list[str]:
    if len(tokens) < SHINGLE:
        return [" ".join(t for t, _ in tokens)] if tokens else []
    return [
        " ".join(t for t, _ in tokens[i : i + SHINGLE]) for i in range(len(tokens) - SHINGLE + 1)
    ]


def stable_hash(shingle: str) -> int:
    return int.from_bytes(
        hashlib.blake2b(shingle.encode(), digest_size=8).digest(), "big", signed=True
    )


def winnow(hashes: list[int], window: int) -> set[int]:
    if len(hashes) <= window:
        return {min(hashes)} if hashes else set()
    return {min(hashes[i : i + window]) for i in range(len(hashes) - window + 1)}


# --- Methods ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Hit:
    suspect_span: Span  # suspect text counted as matched
    source_doc: str
    source_span: Span  # the source chunk


@dataclass
class Method:
    name: str
    index_rows: int = 0
    hits: dict[str, list[Hit]] = field(default_factory=dict)


def run_minhash(repository: list[Doc], suspects: list[Doc], threshold: float) -> Method:
    method = Method(f"A: MinHash LSH, Jaccard >= {threshold}")
    lsh = MinHashLSH(threshold=threshold, num_perm=PERMUTATIONS)
    sets: dict[str, tuple[set[str], str, Span]] = {}
    for doc in repository:
        for i, (span, text) in enumerate(doc.chunks):
            key = f"{doc.name}#{i}"
            shingle_set = set(shingles(words(text, span.start)))
            minhash = MinHash(num_perm=PERMUTATIONS)
            for s in shingle_set:
                minhash.update(s.encode())
            lsh.insert(key, minhash)
            sets[key] = (shingle_set, doc.name, span)
    method.index_rows = len(sets) * lsh.b
    for doc in suspects:
        hits = []
        for span, text in doc.chunks:
            shingle_set = set(shingles(words(text, span.start)))
            minhash = MinHash(num_perm=PERMUTATIONS)
            for s in shingle_set:
                minhash.update(s.encode())
            for key in lsh.query(minhash):
                other, source_doc, source_span = sets[key]
                jaccard = len(shingle_set & other) / len(shingle_set | other)
                if jaccard >= threshold:
                    hits.append(Hit(span, source_doc, source_span))
        method.hits[doc.name] = hits
    return method


def run_winnowing(repository: list[Doc], suspects: list[Doc]) -> Method:
    window = MIN_WORDS - SHINGLE + 1  # guarantees any shared run of MIN_WORDS words is seen
    method = Method(f"B: winnowing (w={window}), run >= {MIN_WORDS} words")
    index: dict[int, set[str]] = defaultdict(set)
    chunk_shingles: dict[str, tuple[set[str], str, Span]] = {}
    for doc in repository:
        for i, (span, text) in enumerate(doc.chunks):
            key = f"{doc.name}#{i}"
            chunk_list = shingles(words(text, span.start))
            fingerprints = winnow([stable_hash(s) for s in chunk_list], window)
            method.index_rows += len(fingerprints)
            for fingerprint in fingerprints:
                index[fingerprint].add(key)
            chunk_shingles[key] = (set(chunk_list), doc.name, span)
    for doc in suspects:
        hits = []
        for span, text in doc.chunks:
            tokens = words(text, span.start)
            chunk_list = shingles(tokens)
            candidates = set().union(
                *(index.get(f, set()) for f in winnow([stable_hash(s) for s in chunk_list], window))
            )
            for key in candidates:
                other, source_doc, source_span = chunk_shingles[key]
                for run in shared_runs(chunk_list, other):
                    first, last = run
                    if last - first + SHINGLE >= MIN_WORDS and len(tokens) >= SHINGLE:
                        covered = Span(tokens[first][1].start, tokens[last + SHINGLE - 1][1].end)
                        hits.append(Hit(covered, source_doc, source_span))
        method.hits[doc.name] = hits
    return method


def shared_runs(chunk_list: list[str], other: set[str]) -> list[tuple[int, int]]:
    """Maximal runs of consecutive shingle positions whose shingle is also in `other`."""
    runs, start = [], None
    for i, shingle in enumerate([*chunk_list, None]):
        if shingle is not None and shingle in other:
            start = i if start is None else start
        elif start is not None:
            runs.append((start, i - 1))
            start = None
    return runs


# --- Scoring ---------------------------------------------------------------------------------


def covered_chars(spans: list[Span], within: Span | None, inside: bool) -> int:
    """Characters covered by `spans`, counted inside or outside `within`."""
    marks: set[int] = set()
    for span in spans:
        marks.update(range(span.start, span.end))
    if within is None:
        return 0 if inside else len(marks)
    region = set(range(within.start, within.end))
    return len(marks & region) if inside else len(marks - region)


def score(method: Method, suspects: list[Doc], clean: list[Doc]) -> list[str]:
    rows = []
    for length in COPY_LENGTHS:
        for edit in EDITS:
            group = [d for d in suspects if d.name.startswith(f"suspect-{length}-{edit}-")]
            found = covered = planted = 0
            for doc in group:
                assert doc.planted
                assert doc.source_span
                good = [
                    h
                    for h in method.hits[doc.name]
                    if h.source_doc == doc.source
                    and h.source_span.overlaps(doc.source_span)
                    and h.suspect_span.overlaps(doc.planted)
                ]
                found += bool(good)
                covered += covered_chars([h.suspect_span for h in good], doc.planted, inside=True)
                planted += doc.planted.end - doc.planted.start
            rows.append(
                f"| {method.name} | {length} | {edit} | {found}/{len(group)} "
                f"| {100 * covered / planted:.0f}% |"
            )
    return rows


def false_positives(method: Method, suspects: list[Doc], clean: list[Doc]) -> str:
    wrong_chars = sum(
        covered_chars([h.suspect_span for h in method.hits[d.name]], d.planted, inside=False)
        for d in suspects
    )
    own_chars = sum(len(d.text) - (d.planted.end - d.planted.start) for d in suspects if d.planted)
    clean_flagged = sum(bool(method.hits[d.name]) for d in clean)
    return (
        f"| {method.name} | {clean_flagged}/{len(clean)} | {100 * wrong_chars / own_chars:.1f}% "
        f"| {method.index_rows} |"
    )


def main() -> None:
    rng = random.Random(SEED)
    repository, suspects, clean = build(rng)
    everything = suspects + clean
    lines = [
        "# Exact-match methods: MinHash LSH vs winnowing",
        "",
        f"Generated by `eval/experiments/fingerprint_methods.py` (seed {SEED}).",
        f"Repository: {len(repository)} documents, "
        f"{sum(len(d.chunks) for d in repository)} chunks. "
        f"Suspects: {len(suspects)} documents with one planted copy each "
        f"({OWN_SENTENCES} own sentences + the copy). Clean: {len(clean)} documents.",
        f"Shingles of {SHINGLE} words, {PERMUTATIONS} permutations, MIN_MATCH_WORDS={MIN_WORDS}, "
        f"chunks of {CHUNKING.window_sentences} sentences, stride {CHUNKING.stride_sentences}.",
        "",
        "## Recall by copy length",
        "",
        "Found: planted copies with at least one match to the right source passage. "
        "Coverage: share of the copied characters marked as matched.",
        "",
        "| Method | Copied sentences | Edit | Found | Coverage |",
        "|---|---|---|---|---|",
    ]
    false_rows = []
    timings = []
    for build_method in (
        lambda: run_minhash(repository, everything, 0.5),
        lambda: run_minhash(repository, everything, 0.3),
        lambda: run_winnowing(repository, everything),
    ):
        started = time.perf_counter()
        method = build_method()
        timings.append(f"| {method.name} | {time.perf_counter() - started:.1f} s |")
        lines.extend(score(method, suspects, clean))
        false_rows.append(false_positives(method, suspects, clean))
    lines += [
        "",
        "## False positives and index size",
        "",
        "Clean flagged: clean documents with any match. Wrongly matched: share of the suspects' "
        "own (not copied) text marked as matched. Index rows: rows the database would store.",
        "",
        "| Method | Clean flagged | Wrongly matched | Index rows |",
        "|---|---|---|---|",
        *false_rows,
        "",
        "## Time (index + all queries, one CPU)",
        "",
        "| Method | Time |",
        "|---|---|",
        *timings,
        "",
    ]
    RESULTS.write_text("\n".join(lines), encoding="utf-8")
    sys.stdout.write("\n".join(lines))


if __name__ == "__main__":
    main()
