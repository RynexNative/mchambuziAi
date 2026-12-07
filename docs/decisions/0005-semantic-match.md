# ADR 0005: Semantic and cross-lingual match with sentence embeddings

- **Status:** accepted
- **Date:** 2026-12-07
- **Evidence:** [`eval/experiments/semantic_granularity.md`](../../eval/experiments/semantic_granularity.md)
- **Code:** `backend/app/embeddings/`, `backend/app/detection/semantic.py`,
  `backend/app/detection/merge.py`, `backend/app/workers/embeddings.py`,
  `backend/app/workers/analysis.py`, migration `0004_semantic_index_and_match_spans`

## Context

Phase 3 must find passages that were paraphrased, or translated between English and Kiswahili,
from a repository document. Exact matching (ADR 0004) cannot find these, because no 8-word run
survives a rewrite or a translation. ADR 0002 chose LaBSE (768 dimensions, at most 256 tokens).

Two things had to be settled before building:

- **What one vector covers.** It could be a sentence or a Phase 1 chunk (about 3 sentences).
- **The candidate threshold.** CLAUDE.md suggested `SEMANTIC_CANDIDATE_THRESHOLD=0.70`, which had
  not been measured.

## Measurement

`eval/experiments/semantic_granularity.py` builds documents from the reviewed benchmark sentences
and `eval/benchmark/paraphrases.csv`:

- 20 repository documents of 20 sentences each.
- 210 suspect documents, each with one planted passage among 12 sentences of the student's own
  text.
  - Paraphrases are single sentences.
  - Translations are 1, 2 or 3 sentences, in both directions.
- 40 clean documents.

Results at threshold 0.70, top 5 neighbours:

| Unit compared | Translations found | Paraphrases found (EN / SW) | Clean documents flagged | Own text marked |
|---|---|---|---|---|
| Chunk → chunk | 1/30 (1 sentence) to 24/30 (3 sentences) | 0/15 / 0/15 | 0/40 | 0.0% |
| **Sentence → sentence** | **30/30 in every group** | **11/15 / 14/15** | **2/40** | **0.3%** |
| Sentence → chunk | 1/30 to 14/30 | 0/15 / 0/15 | 0/40 | 0.0% |

The threshold changes the balance for sentence-to-sentence comparison:

| Threshold | Paraphrases found (EN / SW) | Translations found | Clean documents flagged |
|---|---|---|---|
| 0.65 | 15/15 / 14/15 | all | 12/40 |
| **0.70** | **11/15 / 14/15** | **all** | **2/40** |
| 0.75 | 9/15 / 9/15 | all | 0/40 |

A chunk vector averages its sentences. When one copied sentence sits among two of the student's
own sentences, the chunk vector stops looking like the source. That is the same reason MinHash
failed in ADR 0004.

## Decisions

### 1. One vector per sentence

- Sentences come from the Phase 1 sentence splitter, applied to non-excluded chunks.
  - Each sentence is embedded once, even when overlapping chunks both contain it.
  - It keeps the id of the first chunk that contains it.
- Sentences longer than `CHUNK_MAX_WORDS` are split with the chunker's `split_long`, so they fit
  the model's 256-token limit.
- Sentences shorter than `SEMANTIC_MIN_WORDS=5` are skipped. These are headings, table labels and
  "Jedwali 4.2.". They carry little meaning and match many things.
- The language of each sentence is detected again, because a mixed chunk can hold one English
  and one Kiswahili sentence.
- The cost is about twice as many vectors as chunk-level embedding.

### 2. Threshold 0.70, top 5 neighbours

- At 0.70 every translation is found, and most paraphrases. The 2 clean documents flagged had
  0.3% of their text marked.
- Phase 4 adds LLM verification. It can reject false candidates, but it cannot recover
  candidates that were never found, so a lower threshold is safer than a higher one.
- **Retune in Phase 6** on the real eval set. The value lives in `.env` and in each analysis's
  `config_snapshot`.

### 3. Match type

- A suspect sentence and a source sentence in two different clear languages (`en` and `sw`) give
  a **translation**.
- Anything else gives a **paraphrase**. That includes cases where either side is `mixed`.
- A semantic match is dropped when it overlaps an exact match from the same source document.
  The exact match already covers it and is the stronger evidence.
- For each suspect sentence and source document, only the best neighbour is kept.

### 4. The vector index lives in PostgreSQL (pgvector)

The `sentence_embeddings` table holds:

- `document_id`, `chunk_id`;
- the sentence's `start_char` and `end_char`, and its `language`;
- `embedding_model`;
- `embedding halfvec(768)`.

Design points:

- **halfvec** (16-bit floats) halves the storage, and for cosine ranking the precision loss is
  negligible. A 30,000-word thesis has about 1,500 sentences, which comes to about 2.3 MB.
- **HNSW index** with `halfvec_cosine_ops`.
  - Queries filter by repository scope and by `embedding_model`, so they set
    `hnsw.iterative_scan = relaxed_order` (pgvector 0.8). Without it, a filtered query could
    return fewer than K rows.
- **Model check:** vectors from different models are never compared. The query filters on
  `embedding_model`, and the job checks that the loaded model has the dimension the column
  expects.
- **SQLite fallback:** unit tests run on SQLite with a brute-force fallback. The integration
  test exercises the real pgvector path.

### 5. Which documents get vectors (privacy)

Vectors are stored only for repository documents, the same as fingerprints:

- When an admin adds an **extracted** document, an `embed_repository_document` job is queued on
  the ingestion queue.
- When a **repository upload** finishes ingestion, the ingestion job queues the same job.
- The job:
  - locks the document row;
  - re-checks `in_repository` before inserting, so a document removed in the meantime is never
    indexed;
  - replaces any old vectors.
- `DELETE /repository/documents/{id}` deletes the vectors with the fingerprints.
- After changing `EMBEDDING_MODEL`, run `python -m app.cli reindex-repository`. This rebuilds both
  indexes.

A submitted document's sentences are embedded inside its analysis job and are never stored.
Embedding runs locally, so no text leaves the server.

### 6. Model loading

- `LocalEmbedder` downloads the model with `huggingface_hub.snapshot_download`. Docker keeps the
  Hugging Face cache in the `models` volume (`HF_HOME=/data/models`).
- `python -m app.cli prepare-models` downloads the model ahead of the first analysis.
- `EMBEDDING_REVISION` can pin a commit hash. Whether it is pinned or not, the commit actually
  loaded is written to `config_snapshot.semantic.embedding_revision`.
- The model is loaded once per worker process (`lru_cache`).
- `torch` comes from the PyTorch CPU wheel index. The CUDA build would add several GB to the
  image.

### 7. Matches become passages (Match contract change)

- `Match` gains `start_char` and `end_char`: the matched passage in the submitted document's
  extracted text.
- `chunk_id` stays, as the chunk where the passage starts.
- `source_text` is now the matched part of the source, not the whole source chunk.

After exact and semantic matching, candidates are merged:

- Candidates are merged when they have the same source document and the same match type, and
  touch on both sides. "Touch" means they overlap, or only whitespace lies between them.
- The merged passage keeps the highest similarity.

Example: two consecutive translated sentences from two consecutive source sentences become one
translation passage.

CLAUDE.md section 9, `schemas/match.py` and `frontend/src/types/contracts.ts` are updated.

- **Migration 0004:** existing matches got the start and end of their chunk as their span.
- `DETECTION_VERSION` is now 2.

## Open questions

- **Swahili paraphrases are not reviewed yet.** The 30 Kiswahili rows in
  `eval/benchmark/paraphrases.csv` have `hali=inasubiri` and are waiting for the Swahili expert.
  The SW paraphrase numbers above may change after review.
- **CPU speed:** the experiment measured about 8 sentences per second on this laptop's CPU
  while other work was running. A 1,500-sentence thesis would then take about 3 minutes to
  embed inside its analysis job. That fits within `ANALYSIS_TIMEOUT_SECONDS`, but it must be
  measured on the target VPS.
  - In Docker, a short document took 0.5–0.7 s per analysis, and the 10-sentence repository
    document took 1.2 s to embed.
- **Worker model:** the worker now uses RQ `SimpleWorker` and loads the model once at start.
  - With RQ's default forking worker, each job reloaded the model (about 15 s).
  - Preloading the model before the fork made torch deadlock in the child process.
  - Trade-off: a job that crashes the process stops the worker, and Docker restarts it
    (`restart: unless-stopped`). Run more worker containers for parallel jobs.
- **Model download:** only the configs, the tokenizer and the safetensors weights are
  downloaded, about 1.8 GB. The full LaBSE repository, with its TensorFlow and ONNX copies,
  is over 5 GB.
- **Short DOCX files without chapter headings (Phase 1):** when a document's only heading is
  "References", a body of 150 words or fewer is marked as `title_page` and excluded. Real
  theses have chapter headings, so this was seen only in a synthetic test. Revisit in Phase 6.
- **Paraphrase recall:** 11/15 EN paraphrases at 0.70. Heavier rewrites will be missed. Phase 4
  external sources and Phase 6 tuning may help. BGE-M3 was 5 points lower on translations, but
  it was not measured on paraphrases.
- **Data:** synthetic documents built from benchmark sentences. Phase 6 must repeat the
  measurement on the planted-plagiarism eval set.
