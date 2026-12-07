# ADR 0002: Embedding model for paraphrase and cross-lingual detection

- **Status:** accepted
- **Date:** 2026-12-06
- **Evidence:** [`eval/benchmark/results/20261206T161311Z.md`](../../eval/benchmark/results/20261206T161311Z.md)
  (full numbers in the matching `.json`)

## Context

CLAUDE.md requires the embedding model to be chosen by benchmark, not by assumption. The model
drives Phase 3 (paraphrase and EN↔SW translation detection). It also fixes the pgvector column
dimension, so the choice is needed before that phase starts.

Candidates: `BAAI/bge-m3` (1024 dimensions) and `sentence-transformers/LaBSE` (768 dimensions).

## Method

- **Data:** `eval/benchmark/jozi_za_sentensi.csv`, 600 EN↔SW academic sentence pairs in 10 fields.
  - 100 easy pairs, each on a different topic.
  - 500 hard pairs in 100 groups of 5. Sentences in a group differ in one element only, such as
    negation, direction, a number, who did what, scope, time, cause or place.
  - All sentences are synthetic (no student work). Drafts were written by Claude Opus 5.5 and
    marked reviewed by the project owner on 2026-12-06 with no corrections.
- **Task:** each model embeds every sentence. For each English sentence, we check whether its
  translation is the closest of all 600 Kiswahili sentences (Recall@1), and the same in reverse.
- **Setup:** cosine similarity, normalised embeddings, CPU (4 cores), sentence-transformers.
- **Reproducibility:** the report records the exact model revisions and the CSV sha256.

## Results

| | BGE-M3 | **LaBSE** |
|---|---|---|
| Recall@1 EN→SW / SW→EN | 90% / 90% | **95% / 95%** |
| Recall@5 | 100% | 100% |
| MRR | 0.944 | **0.973** |
| Mean cosine: translations | 0.832 | 0.876 |
| Translations kept at cosine 0.80 | 72% | **94%** |
| Translations kept at cosine 0.70 (false-positive rate) | 97% (0.38%) | **100% (0.45%)** |
| Encoding time, 1,200 sentences on CPU | 222 s | **55 s** |
| Vector dimension | 1024 | **768** |
| Max input length | 8,192 tokens | 256 tokens |

- Every miss for both models confused a sentence with a near-identical one from its own group.
  Neither model ever confused different topics.
- The hardest change for both models was swapping who did what to whom (BGE-M3 84%, LaBSE 86%).
- Negation and number changes scored 100% for both.

## Decision

1. **Use `sentence-transformers/LaBSE`** as the default `EMBEDDING_MODEL`. It is more accurate
   (+5 points Recall@1), about 4× faster on CPU, and uses a smaller vector (768). The speed and
   size matter for a single VPS and offline installs.
2. **Set `SEMANTIC_CANDIDATE_THRESHOLD=0.70`** (was a guessed 0.80). At 0.70, LaBSE keeps 100% of
   translations, and 0.45% of non-translation pairs pass. Most of those are near-identical
   sentences, which we want as candidates anyway: the LLM verification step (Phase 4) decides
   whether the meaning really matches. At 0.80, 6% of translations would be missed.
3. **Keep BGE-M3 as the fallback.** It can be enabled through configuration alone. Because
   `embedding_model` is stored on every embedding row, the two never mix.

## Consequences and limits

- **Phase 3 must keep chunks under 256 LaBSE tokens.** Longer text is cut off silently.
  The chunker needs a test that measures token length, not just sentence count.
- This benchmark measures **cross-lingual** matching of **single sentences**. It does not yet
  measure same-language paraphrase or ~3-sentence chunks. Both are checked in the Phase 6 eval
  set, where the threshold will be tuned again.
- The data was written by one LLM and accepted without corrections. Text written by real
  students may be harder. Re-run `make benchmark` if the reviewer later corrects pairs, or if
  new candidate models appear (for example `intfloat/multilingual-e5-large`, which needs input
  prefix support first).
