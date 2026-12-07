"""LLM verification: can a model tell real matches from false candidates, and how fast?

Each case is a (submitted passage, source passage) pair sent to the real verification prompt
(`backend/app/llm/verify.py`). Expected verdicts:

- translation EN->SW / SW->EN, paraphrase EN / SW: "plagiarism" (built from the reviewed
  benchmark; the Kiswahili paraphrases are still waiting for expert review);
- cited: the same content with a citation or quotation marks: "properly_cited";
- hard negative: a different sentence that LaBSE finds very similar (the false candidates the
  semantic layer produces): not "plagiarism";
- common phrase: generic academic wording (hand-written, below): not "plagiarism".

Run from `backend/` against a running LLM (any provider in .env; Ollama by default here):

    PYTHONPATH=$PWD uv run python ../eval/experiments/llm_verification.py qwen2.5:3b [...]

Writes `eval/experiments/llm_verification.md` and raw answers to `llm_verification.jsonl`.
"""

from __future__ import annotations

import csv
import json
import random
import statistics
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings
from app.domain.enums import Language, MatchType
from app.llm import LLMError, get_llm
from app.llm.verify import PROMPT_VERSION, verify_match

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "benchmark" / "jozi_za_sentensi.csv"
PARAPHRASES = ROOT / "benchmark" / "paraphrases.csv"
RESULTS = ROOT / "experiments" / "llm_verification.md"
RAW = ROOT / "experiments" / "llm_verification.jsonl"

SEED = 20261207
PER_CATEGORY = 12
HARD_NEGATIVES = 24
EMBEDDING_MODEL = "sentence-transformers/LaBSE"

# Generic academic wording: sharing it is not plagiarism.
COMMON_PHRASES = [
    (
        "Data were collected using structured questionnaires and interviews.",
        "Data were collected through questionnaires and semi-structured interviews.",
        "en",
    ),
    (
        "The study adopted a mixed methods research design.",
        "This study used a mixed methods design.",
        "en",
    ),
    (
        "The findings of this study have implications for policy makers.",
        "These findings have important implications for policy makers.",
        "en",
    ),
    (
        "Purposive sampling was used to select the respondents.",
        "Respondents were selected using purposive sampling.",
        "en",
    ),
    (
        "Data were analysed using SPSS version 25.",
        "Data were analysed using the SPSS software.",
        "en",
    ),
    (
        "Data zilikusanywa kwa kutumia hojaji na mahojiano.",
        "Data were collected using questionnaires and interviews.",
        "sw",
    ),
    (
        "Utafiti huu ulitumia mbinu ya sampuli lengwa.",
        "This study used purposive sampling.",
        "sw",
    ),
    (
        "Sura hii inawasilisha matokeo ya utafiti.",
        "This chapter presents the findings of the study.",
        "sw",
    ),
    (
        "Tanzania ni nchi iliyopo Afrika Mashariki.",
        "Tanzania is a country in East Africa.",
        "sw",
    ),
    (
        "Mtafiti alizingatia maadili ya utafiti katika hatua zote.",
        "The researcher observed research ethics at all stages.",
        "sw",
    ),
]


@dataclass(frozen=True)
class Case:
    category: str
    suspect: str
    source: str
    suspect_language: Language
    source_language: Language
    match_type: MatchType
    similarity: float
    plagiarism_expected: bool


def load() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    with PAIRS.open(encoding="utf-8-sig") as f:
        pairs = [r for r in csv.DictReader(f) if r["hali"] == "sawa"]
    with PARAPHRASES.open(encoding="utf-8") as f:
        paraphrases = list(csv.DictReader(f))
    return pairs, paraphrases


def sw(row: dict[str, str]) -> str:
    return row["kiswahili_iliyokaguliwa"] or row["kiswahili_rasimu"]


def build_cases(rng: random.Random) -> list[Case]:
    pairs, paraphrases = load()
    by_id = {r["id"]: r for r in pairs}
    cases: list[Case] = []
    en, swl = Language.EN, Language.SW
    tr, pa = MatchType.TRANSLATION, MatchType.PARAPHRASE
    for row in rng.sample(pairs, PER_CATEGORY):
        cases.append(Case("translation EN->SW", sw(row), row["english"], swl, en, tr, 0.85, True))
    for row in rng.sample(pairs, PER_CATEGORY):
        cases.append(Case("translation SW->EN", row["english"], sw(row), en, swl, tr, 0.85, True))
    for lang, name in (("en", "paraphrase EN"), ("sw", "paraphrase SW (unreviewed)")):
        rows = [r for r in paraphrases if r["lugha"] == lang]
        for row in rng.sample(rows, min(PER_CATEGORY, len(rows))):
            text = row["paraphrase_iliyokaguliwa"] or row["paraphrase_rasimu"]
            language = Language(lang)
            cases.append(Case(name, text, row["asili"], language, language, pa, 0.78, True))
    for i, row in enumerate(rng.sample(pairs, PER_CATEGORY)):
        if i % 2 == 0:  # translated, with a citation
            text = f"Kwa mujibu wa Mushi (2019), {sw(row)[0].lower()}{sw(row)[1:]}"
            cases.append(Case("cited", text, row["english"], swl, en, tr, 0.84, False))
        else:  # quoted word for word, with a citation
            text = f'As Mushi (2019) observes, "{row["english"]}"'
            cases.append(Case("cited", text, row["english"], en, en, pa, 0.92, False))
    cases.extend(hard_negatives(pairs, rng))
    for suspect, source, lang in COMMON_PHRASES:
        language = Language(lang)
        mt = tr if lang == "sw" else pa
        cases.append(Case("common phrase", suspect, source, language, en, mt, 0.80, False))
    assert by_id  # every case comes from reviewed rows
    return cases


def hard_negatives(pairs: list[dict[str, str]], rng: random.Random) -> list[Case]:
    """For sampled sentences, the most similar sentence that is not their match (LaBSE)."""
    model = SentenceTransformer(EMBEDDING_MODEL)
    english = [r["english"] for r in pairs]
    swahili = [sw(r) for r in pairs]
    groups = [r["kundi"] or r["id"] for r in pairs]
    vectors_en = model.encode(english, normalize_embeddings=True)
    vectors_sw = model.encode(swahili, normalize_embeddings=True)
    cases = []
    for i in rng.sample(range(len(pairs)), HARD_NEGATIVES):
        cross = i % 2 == 1  # half are cross-lingual candidates
        target = vectors_sw if cross else vectors_en
        scores = target @ vectors_en[i]
        for j in np.argsort(-scores):
            if groups[int(j)] != groups[i]:
                break
        j = int(j)
        source, source_language = english[i], Language.EN
        suspect = swahili[j] if cross else english[j]
        cases.append(
            Case(
                "hard negative",
                suspect,
                source,
                Language.SW if cross else Language.EN,
                source_language,
                MatchType.TRANSLATION if cross else MatchType.PARAPHRASE,
                round(float(scores[j]), 2),
                False,
            )
        )
    return cases


def run(model_name: str, cases: list[Case]) -> list[dict[str, object]]:
    llm = get_llm(get_settings(), model=model_name)
    rows = []
    for n, case in enumerate(cases, 1):
        start = time.perf_counter()
        try:
            result = verify_match(
                llm,
                case.suspect,
                case.source,
                match_type=case.match_type,
                similarity=case.similarity,
                suspect_language=case.suspect_language,
                source_language=case.source_language,
            )
            error = None
        except LLMError as exc:
            result, error = None, str(exc)
        seconds = time.perf_counter() - start
        verdict = result.verdict if result else "invalid"
        rows.append(
            {
                "model": model_name,
                "category": case.category,
                "expected_plagiarism": case.plagiarism_expected,
                "verdict": verdict,
                "confidence": result.confidence if result else None,
                "explanation": result.explanation if result else error,
                "seconds": round(seconds, 2),
                "suspect": case.suspect,
                "source": case.source,
            }
        )
        print(f"[{model_name}] {n}/{len(cases)} {case.category}: {verdict} ({seconds:.1f}s)")
    return rows


def report(all_rows: list[dict[str, object]], provider: str) -> str:
    categories = list(dict.fromkeys(str(r["category"]) for r in all_rows))
    lines = [
        "# LLM verification: verdict quality and speed",
        "",
        f"Generated by `eval/experiments/llm_verification.py` (seed {SEED}, prompt "
        f"`{PROMPT_VERSION}`, provider `{provider}`). Each cell: share of cases with the "
        "expected outcome. Plagiarism categories expect `plagiarism`; `cited` expects "
        "`properly_cited`; the others expect anything except `plagiarism`. `invalid`: no valid "
        "JSON after one retry (the match would stay `unverified`).",
        "",
    ]
    models = list(dict.fromkeys(str(r["model"]) for r in all_rows))
    header = ["Category", *models]
    lines += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    by: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for r in all_rows:
        by[(str(r["model"]), str(r["category"]))].append(r)
    for category in categories:
        cells = []
        for model in models:
            rows = by[(model, category)]
            if category == "cited":
                ok = sum(r["verdict"] == "properly_cited" for r in rows)
            elif rows and rows[0]["expected_plagiarism"]:
                ok = sum(r["verdict"] == "plagiarism" for r in rows)
            else:
                ok = sum(r["verdict"] not in ("plagiarism", "invalid") for r in rows)
            cells.append(f"{ok}/{len(rows)}")
        lines.append(f"| {category} | " + " | ".join(cells) + " |")
    for label, predicate in (
        ("invalid output", lambda r: r["verdict"] == "invalid"),
        (
            "cited marked plagiarism",
            lambda r: r["category"] == "cited" and r["verdict"] == "plagiarism",
        ),
    ):
        cells = []
        for model in models:
            rows = [r for r in all_rows if r["model"] == model]
            cells.append(str(sum(bool(predicate(r)) for r in rows)))
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    cells = []
    for model in models:
        secs = [float(str(r["seconds"])) for r in all_rows if r["model"] == model]
        cells.append(f"{statistics.median(secs):.1f} s (max {max(secs):.0f} s)")
    lines.append("| seconds per case (median) | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    models = sys.argv[1:] or [get_settings().llm_model]
    cases = build_cases(random.Random(SEED))
    all_rows: list[dict[str, object]] = []
    for model in models:
        all_rows.extend(run(model, cases))
        RAW.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in all_rows) + "\n")
        RESULTS.write_text(report(all_rows, get_settings().llm_provider), encoding="utf-8")
    print(RESULTS.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
