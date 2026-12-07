# ADR 0004: Exact match with winnowed shingles, and the comparison repository

- **Status:** accepted
- **Date:** 2026-12-07
- **Evidence:** [`eval/experiments/fingerprint_methods.md`](../../eval/experiments/fingerprint_methods.md)
- **Code:** `backend/app/detection/`, `backend/app/workers/fingerprints.py`,
  `backend/app/workers/analysis.py`, `backend/app/api/repository.py`, `backend/app/api/analyses.py`

## Context

Phase 2 must find text copied from documents in the local repository. CLAUDE.md named two
techniques for this layer: MinHash/LSH and winnowing. They behave differently, so we measured
both before building.

MinHash estimates the Jaccard similarity of two whole chunks. A chunk is about three sentences.
When a student copies one sentence into their own paragraph, the chunk pair shares about a fifth
of its shingles, which is far below any useful Jaccard threshold. Winnowing indexes small pieces
of text, so it can find a copy of any length.

## Measurement

`eval/experiments/fingerprint_methods.py` builds documents from the 600 reviewed sentence pairs
and chunks them with the real Phase 1 chunker:

- 40 repository documents.
- 320 suspect documents, each with one planted copy of 1, 2, 3 or 5 sentences. Half of the
  copies are exact. The other half are lightly edited: one word in eight replaced.
- 40 clean documents.

Sentences from one benchmark group are near-duplicates, so a group stays entirely on one side.

| Copied sentences | MinHash, J ≥ 0.5 (exact / edited) | MinHash, J ≥ 0.3 | Winnowing, run ≥ 8 words |
|---|---|---|---|
| 1 | 0/40 / 0/40 | 0/40 / 0/40 | **40/40 / 29/40** |
| 2 | 13/40 / 0/40 | 39/40 / 5/40 | **40/40 / 40/40** |
| 3 | 22/40 / 0/40 | 40/40 / 13/40 | **40/40 / 40/40** |
| 5 | 36/40 / 2/40 | 40/40 / 20/40 | **40/40 / 40/40** |

| | MinHash, J ≥ 0.5 | MinHash, J ≥ 0.3 | Winnowing |
|---|---|---|---|
| Clean documents flagged | 0/40 | 0/40 | 0/40 |
| Own text marked as copied | 0.7% | 3.6% | 0.0% |
| Index rows | 10,000 | 14,800 | 5,677 |
| Time (index and all queries) | 4.3 s | 3.8 s | 0.6 s |

A first run did not keep benchmark groups together. In that run winnowing flagged every clean
document, because the grouped sentences share long phrases ("the character of the old fisherman
to criticise corruption"). That result is correct for the method: those really are shared runs of
8 or more words. It also warns that real theses will share stock academic phrases. See the
open questions below.

## Decisions

### 1. Winnowing instead of MinHash

- Text is split into words with `\w+` and case-folded. Punctuation and case never hide a copy.
- **Shingles** are runs of `SHINGLE_SIZE=5` words, each hashed to a signed 64-bit integer
  (BLAKE2b).
- **Winnowing** keeps the smallest hash in each window of `MIN_MATCH_WORDS - SHINGLE_SIZE + 1 = 4`
  shingles. This guarantees that any shared run of `MIN_MATCH_WORDS=8` or more words leaves at
  least one shared fingerprint. A unit test checks this on 300 random cases.
- **A match** is a pair of chunks sharing a run of at least `MIN_MATCH_WORDS` consecutive words.
  Shorter overlaps are ignored.
- **`similarity`** for an exact match is the share of the suspect chunk's words inside such runs.
  It is not a Jaccard value. CLAUDE.md section 9 has been updated to say so.
- `MINHASH_PERMUTATIONS` and `EXACT_JACCARD_THRESHOLD` are removed. `datasketch` is not added. The
  experiment loads it only for the comparison run (`uv run --with datasketch`).

### 2. The index lives in PostgreSQL

The `chunk_fingerprints` table has the columns `chunk_id`, `fingerprint`, `document_id` and
`scheme`, with an index on `fingerprint`. No new service is needed.

- **What is indexed:** only chunks that count. References, title pages and cited quotations are
  never indexed. Otherwise shared reference lists would match everywhere.
- **`scheme`** records the shingle size, the minimum match length and the normalisation version,
  for example `k5-m8-v1`. Fingerprints are only compared within one scheme. After changing
  `SHINGLE_SIZE` or `MIN_MATCH_WORDS`, run `python -m app.cli reindex-repository`.
- **Storage:** about one fingerprint per 2.5 words. A 30,000-word thesis therefore costs about
  12,000 rows, and 1,000 theses cost about 12 million rows.

### 3. The comparison repository

Admins manage the repository with these endpoints:

| Endpoint | What it does |
|---|---|
| `POST /repository/documents` | Uploads a past thesis straight into the repository |
| `POST /repository/documents/{id}` | Adds an already uploaded document, for example an approved thesis |
| `GET /repository/documents` | Lists the repository |
| `DELETE /repository/documents/{id}` | Removes a document from the repository and the index. The document itself stays |

`POST /documents` always sets `in_repository=false`, also for admins.

- **Indexing:** a document that is already extracted is indexed inside the request, which takes
  milliseconds. A document still being ingested is indexed by the ingestion job in the same
  transaction that saves its chunks.
- **Row lock:** both endpoints lock the document row, and ingestion updates that row before it
  reads `in_repository`. So a document added while ingestion runs is never left without an index.

### 4. Repository scope is a setting

The user chose to make scope configurable. `REPOSITORY_SCOPE` takes one of two values:

- **`institution`** (default): a document is compared only with its own institution's
  repository. Documents without an institution are compared with repository documents without
  one.
- **`all`**: a document is compared with every institution's repository. This needs data-sharing
  agreements between institutions.

A document is never compared with itself.

### 5. Analyses

- **Endpoints:** `POST /documents/{id}/analyses` queues a job on the `analyses` queue with a
  timeout of `ANALYSIS_TIMEOUT_SECONDS`. `GET /analyses/{id}` returns progress.
  `GET /analyses/{id}/matches` lists the matches in document order. This last endpoint is new;
  the scored report arrives in Phase 5.
- **Config snapshot:** settings are frozen in `config_snapshot` when the analysis starts, and the
  job reads them from there, so the snapshot is exactly what was used. On completion the job adds
  `repository_documents`, the number of repository documents compared.
- **One match per source document:** repository chunks overlap, so a copied sentence usually sits
  in two source chunks. For each suspect chunk and source document, only the best source chunk is
  kept.
- **Verdict:** exact matches keep the verdict `unverified`. LLM verification covers semantic
  candidates only (CLAUDE.md section 4), so a human decides.

## Open questions

- **Common academic phrases:** stock phrases such as "the purpose of this study was to" can
  produce 8-word matches. We have no real theses yet to measure how often this happens. Options
  for Phase 6: drop fingerprints that occur in many repository documents, or raise
  `MIN_MATCH_WORDS`. The Phase 4 LLM verdict `common_academic_phrase` may also cover them.
- **Light edits:** these are found but only partly covered. With one word in eight replaced, about
  60% of the copied characters are marked. Heavier rewording is the job of semantic matching in
  Phase 3.
- **Overlapping matches:** neighbouring suspect chunks can match the same copied passage. Merging
  them into passages is Phase 3, and word counts for the score are Phase 5. The matched character
  span is computed (`Comparison.start/end`) but not stored yet.
- **Data:** the measurement used synthetic documents built from benchmark sentences. Phase 6 must
  repeat it on the planted-plagiarism eval set.
