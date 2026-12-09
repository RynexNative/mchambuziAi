# CLAUDE.md — Project Mchambuzi AI

> This file gives Claude Code the full context of the project. Read it fully before doing any work.
> The product is called **Mchambuzi AI** (Swahili "mchambuzi" = analyst). Its earlier working name was "Chanzo".

---

## 1. What we are building

**Mchambuzi AI** is an AI-assisted plagiarism detection tool for academics in Tanzania (and East Africa more broadly).
Lecturers, supervisors and examiners upload a research paper, thesis or dissertation (PDF or DOCX). The system
finds passages that match other works and returns a **report** that shows:

- an overall similarity percentage
- each matched passage, highlighted in the submitted document
- the source of each match (with a link where possible)
- the type of match: exact copy, paraphrase, or translation
- a short explanation of why each passage was flagged

The project starts as a **prototype built by a team of interns**. It must work end to end, be demo-ready and
be honest about its limits.

### Why this tool and not Turnitin

We cannot compete with large commercial tools on journal coverage, since they have publisher agreements we do not
have. Our advantages are:

1. **Kiswahili support.** Detection works for Kiswahili text, not only English.
2. **Cross-lingual detection.** We catch English text translated into Kiswahili (and the reverse) and submitted as
   original work. Most tools handle this poorly.
3. **Local repository.** We compare submissions with past theses from local universities. (The UI calls it
   the **Thesis library** / *Maktaba ya tasnifu*; code, API and data keep the name `repository`.) A lot of plagiarism here
   comes from copying earlier students' work, and that work is usually not indexed online.
4. **Meaning-level detection.** We use AI to catch paraphrasing, not just copy-paste.
5. **Affordable and self-hostable.** It runs on one VPS and has an option for fully local/offline AI models.

---

## 2. Users and roles

| Role | What they do |
|---|---|
| **Lecturer / Supervisor** | Uploads documents, runs analyses, reads reports, excludes sources, exports PDF reports |
| **Admin (institution)** | Everything a lecturer can, for the whole institution; manages the local repository (adds past theses), the institution's users (create, deactivate, reset password, change role), and reads its activity log and usage statistics |
| **Platform admin** | Runs the service: creates, renames and suspends institutions (each with its first admin), manages users of any institution, reads account events. **Never sees documents.** Created with the CLI only (ADR 0008) |
| *(later)* Student | Pre-checks own work before submission. **Out of scope for MVP** |

---

## 3. Core principles (do not violate these)

1. **The tool assists. It does not judge.** Reports must say clearly that a human decides whether plagiarism took
   place. Do not use words like "guilty" or "cheated" in the UI or in reports.
   The web report shows the disclaimer. The exported PDF leaves it out (decided by the project owner on
   2026-12-09); the PDF's AI overview still says that it does not decide anything.
2. **No definitive AI-generated-text claims.** AI-text detectors are unreliable and are especially unfair to people
   who write in a second language. AI-text detection is **out of scope for MVP**. If it is added later, it must be
   shown only as a weak indicator that needs human review.
3. **Privacy first.** A submitted document is **never** added to the comparison repository unless an admin does it
   explicitly (`add_to_repository = true`). Never send whole documents to an external LLM. Send only the specific
   candidate passages that need verification.
4. **Correctly cited text is not plagiarism.** Text in quotation marks with a citation, and the references or
   bibliography section, must be excluded from the score.
5. **Reproducibility.** Every analysis stores the model names, model versions and thresholds it used.
6. **Swappable AI providers.** Embedding models and LLMs sit behind interfaces so they can be swapped
   (cloud API ↔ local model) through configuration alone.

---

## 4. How the system works (pipeline)

```
Upload (PDF / DOCX)
   │
   ▼
[1] Ingestion
    - Text extraction (PyMuPDF / python-docx)
    - OCR fallback for scanned PDFs (Tesseract, languages: eng + swa)
    - Language detection per paragraph (en / sw / mixed)
   │
   ▼
[2] Structure analysis
    - Detect sections: title page, abstract, chapters, references/bibliography, appendices
    - Detect quoted + cited passages
    - Mark excluded regions (references, properly quoted text, title page, TOC)
   │
   ▼
[3] Chunking
    - Split body text into sentences, then sliding windows of ~3 sentences
    - Keep character offsets so matches can be highlighted in the original text
   │
   ▼
[4] Detection (three layers, run in parallel)
    ├─ 4a Exact / near-exact match: word 5-gram shingles + winnowing index (ADR 0004)
    ├─ 4b Semantic + cross-lingual match: multilingual embeddings + pgvector similarity search
    └─ 4c External sources: LLM-generated search queries → OpenAlex / Crossref / CORE / web search
   │
   ▼
[5] Candidate matches (merged, deduplicated, adjacent matches joined into passages)
   │
   ▼
[6] LLM verification (only for semantic/cross-lingual candidates above threshold)
    - Verdict: plagiarism | common_academic_phrase | properly_cited | false_match
    - Confidence + short explanation
   │
   ▼
[7] Scoring + Report
    - Similarity % = verified matched words / total words in non-excluded body text
    - Breakdown by source and by match type
    - Web report viewer + PDF export
```

### Where AI is used (and where it is not)

| Step | Technique | AI? |
|---|---|---|
| Text extraction | Parsing | No |
| OCR for scanned theses | Tesseract | Yes (classic ML) |
| Section / citation detection | Rules first, LLM fallback for unclear cases | Partly |
| Exact match | Shingling + winnowing | No |
| Paraphrase detection | Multilingual embeddings | **Yes** |
| Cross-lingual (EN ↔ SW) | Multilingual embeddings | **Yes** |
| Building search queries for external sources | LLM | **Yes** |
| Verifying matches + explanations | LLM | **Yes** |
| Overview of the whole report (from its figures and flagged passages only; stored in `config_snapshot.summary`) | LLM | **Yes** |
| Scoring and report | Arithmetic and templates | No |

---

## 5. Tech stack

| Layer | Choice |
|---|---|
| Language (backend) | Python 3.12 |
| API | FastAPI + Pydantic v2 |
| ORM / migrations | SQLAlchemy 2.x + Alembic |
| Database | PostgreSQL 16 + **pgvector** (HNSW index, cosine distance) |
| Background jobs | RQ (or Celery) + Redis. Analyses take minutes, so never run them inside a request |
| File storage | Local volume for MVP, S3-compatible (MinIO) later, behind a storage interface |
| PDF / DOCX extraction | PyMuPDF, python-docx |
| OCR | Tesseract (`eng`, `swa` traineddata) via pytesseract |
| Fingerprinting | Own winnowing code + PostgreSQL index (ADR 0004; MinHash measured and rejected) |
| Embeddings runtime | `sentence-transformers` (or FlagEmbedding for BGE-M3) |
| LLM clients | Anthropic SDK; Ollama HTTP API for local models |
| Frontend | React + Vite (SPA, served by Nginx) + TypeScript + Tailwind CSS + shadcn/ui |
| PDF report export | WeasyPrint (or Playwright print-to-PDF) |
| Auth (MVP) | Email + password, JWT, roles `lecturer` / `admin` |
| Deployment | Docker Compose on one VPS |
| Quality | ruff, mypy, pytest (backend); oxlint, prettier, TypeScript strict (frontend) |

---

## 6. AI models

All model names live in configuration (`.env`), never hard-coded.

### Embeddings (paraphrase + cross-lingual)
| Option | HF id | Dim | Notes |
|---|---|---|---|
| **Chosen (ADR 0002)** | `sentence-transformers/LaBSE` | 768 | Built for matching translations; includes Swahili. Max 256 tokens per input |
| Fallback | `BAAI/bge-m3` | 1024 | Strong multilingual retrieval; 5 points lower on our benchmark, 4× slower on CPU |
| Backup | `intfloat/multilingual-e5-large` | 1024 | Needs `query:` / `passage:` prefixes |

**Chosen by benchmark** (Phase 0, `docs/decisions/0002-embedding-model.md`): LaBSE was more accurate and faster on 600 EN↔SW pairs. The vector column dimension depends
on the chosen model. Store `embedding_model` with every embedding row and never compare vectors made by
different models.

### LLM (verification, query generation, explanations)
| Option | Model id | Use |
|---|---|---|
| **Default (cloud)** | `claude-haiku-5-5` | Fast and cheap; verifies candidate matches |
| Escalation (cloud) | `claude-sonnet-5-5` | Hard or ambiguous cases only |
| **Local / offline (configured default)** | `gemma3:27b` through Ollama on a GPU (ADR 0006; not yet measured, compare with `qwen3:32b`, `aya-expanse:32b`). `qwen2.5:3b` measured unusable | Privacy-sensitive deployments; real tests |

LLM rules:
- Send **only** the suspect passage and the candidate source passage. Never send the full document.
- Always require **structured JSON output** and validate it with Pydantic. Retry once on invalid output, then
  mark the match `unverified`.
- Keep prompts in versioned files under `backend/app/llm/prompts/`.
- Explanations are generated in English by default. Language is configurable (`en` / `sw`).

### OCR
Tesseract with `eng+swa`. Use OCR only when a page has little or no extractable text.

---

## 7. External sources

| Source | What we get | Key needed |
|---|---|---|
| OpenAlex | Metadata + abstracts (often as an inverted index, which must be rebuilt) | Free API key (`OPENALEX_API_KEY`). Without it only a tiny shared daily budget (measured 2026-12-07) |
| Crossref | Metadata, DOIs, some abstracts | No |
| CORE | **Open-access full text** | Free API key for full text; without it abstracts only |
| Semantic Scholar | Metadata, abstracts | Optional |
| Web search | Pages from the general web | Yes, provider behind an interface (configurable) |

Be honest in the UI: we do **not** cover paywalled journal full text.
Cache all external responses (Postgres table or Redis) so we do not hit rate limits or pay for repeated queries.

---

## 8. Repository structure

```
mchambuziAi/
├── CLAUDE.md
├── README.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── pyproject.toml
│   ├── alembic/                  # migrations
│   ├── app/
│   │   ├── main.py               # FastAPI app factory
│   │   ├── core/                 # config, db session, logging, security, probes
│   │   ├── domain/               # shared vocabulary (enums) used by models + schemas
│   │   ├── models/               # SQLAlchemy models
│   │   ├── schemas/              # Pydantic contracts (see section 9)
│   │   ├── api/                  # routers: auth, documents, analyses, reports, repository
│   │   ├── workers/              # job definitions, pipeline orchestration
│   │   ├── ingestion/            # extract.py, ocr.py, language.py, structure.py, chunking.py
│   │   ├── detection/            # fingerprint.py, exact.py, semantic.py, external.py, merge.py, scoring.py
│   │   ├── sources/              # base.py, openalex.py, crossref.py, core.py, search.py (cache), websearch.py
│   │   ├── embeddings/           # base.py (interface), local.py (sentence-transformers: LaBSE, BGE-M3)
│   │   ├── llm/                  # base.py (interface), anthropic.py, ollama.py, verify.py, queries.py, prompts/
│   │   ├── storage/              # base.py, local.py, s3.py
│   │   └── reports/              # builder.py (score -> Report), pdf_context.py, pdf.py, export.py, templates/
│   └── tests/
│       ├── fixtures/             # small synthetic docs ONLY (no real student theses)
│       └── ...
├── frontend/                     # React + Vite app
├── eval/                         # test corpus generation + metrics scripts
└── docs/                         # architecture notes, decisions (ADRs)
```

---

## 9. Data contracts (shared between all parts)

These are the contracts every team member builds against. Change them only on purpose, and update this section
when you do.

Code: enums in `backend/app/domain/enums.py`, schemas in `backend/app/schemas/`, tables in
`backend/app/models/`, TypeScript mirror in `frontend/src/types/contracts.ts`.
`backend/tests/unit/test_contracts.py` fails if these drift apart.

```python
class Document:
    id: UUID
    title: str
    filename: str
    mime_type: Literal["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
    uploaded_by: UUID
    institution_id: UUID | None
    language: Literal["en", "sw", "mixed"] | None
    purpose: Literal["check", "library"]  # fixed at upload: a check (Documents, dashboards, stats) or
                                   # a past thesis uploaded straight into the thesis library
    in_repository: bool            # True only if an admin added it to the comparison corpus
                                   # (removing a "library" document from it deletes the document)
    category_id: UUID | None       # library category; set exactly while in_repository (ADR 0009)
    status: Literal["uploaded", "extracted", "failed"]
    created_at: datetime
    page_count: int | None         # None for DOCX (no page layout)
    ocr_page_count: int            # pages whose text came from OCR
    error: str | None              # why ingestion failed; safe to show

class Section:
    document_id: UUID
    kind: Literal["title_page", "toc", "abstract", "body", "references", "appendix", "other"]
    start_char: int
    end_char: int
    excluded: bool

class Chunk:
    id: UUID
    document_id: UUID
    index: int
    text: str
    start_char: int                # offsets in the document's full extracted text
    end_char: int
    language: Literal["en", "sw", "mixed"]
    excluded: bool                 # inside references / proper quotation / etc.
    exclusion_reason: str | None

class Match:
    id: UUID
    analysis_id: UUID
    chunk_id: UUID                 # suspect chunk in the submitted doc (where the passage starts)
    start_char: int                # matched passage in the submitted doc's extracted text;
    end_char: int                  # adjacent matches from one source are merged into one passage
    source_type: Literal["repository", "openalex", "crossref", "core", "semantic_scholar", "web"]
    source_ref: str                # repository doc id, DOI, or URL
    source_title: str | None
    source_text: str               # the matching source passage
    match_type: Literal["exact", "paraphrase", "translation"]
    similarity: float              # 0..1 (exact: share of the chunk's words in copied runs; semantic: cosine)
    verdict: Literal["plagiarism", "common_academic_phrase", "properly_cited", "false_match", "unverified"]
    confidence: float | None
    explanation: str | None
    excluded_by_user: bool

class Analysis:
    id: UUID
    document_id: UUID
    status: Literal["queued", "running", "completed", "failed"]
    progress: int                  # 0..100
    stage: str | None              # e.g. "ingestion", "detection", "verification"
    config_snapshot: dict          # models, versions, thresholds used
    error: str | None
    created_at: datetime
    completed_at: datetime | None

class SourceSummary:
    source_type: Literal["repository", "openalex", "crossref", "core", "semantic_scholar", "web"]
    source_ref: str
    source_title: str | None
    matched_words: int
    percent: float                 # 0..100

class Report:
    analysis_id: UUID
    similarity_percent: float
    total_words: int               # non-excluded body words
    matched_words: int
    by_source: list[SourceSummary]       # source -> % contribution
    by_type: dict[str, float]            # exact / paraphrase / translation -> %
    matches: list[Match]                 # only verdict == plagiarism or unverified, not excluded_by_user
    disclaimer: str                      # "This report assists; final judgement belongs to a human reviewer."
```

Supporting tables (not part of the API contracts yet; ADR 0008): `institutions` (id, name, is_active),
`users` (id, email, full_name, password_hash, role `lecturer`/`admin`/`platform_admin`, institution_id —
null only for platform admins, is_active, last_login_at, password_changed_at, token_version) and
`activity_events` (id, actor_id, institution_id, action, target_type, target_id, details, created_at).
`library_categories` (id, institution_id, name, description, created_at; ADR 0009) groups the thesis library;
names are unique per institution, and detection still compares against the whole library.
`sections` also has a surrogate `id` in the database. Their schemas are in `backend/app/schemas/auth.py`,
`institution.py`, `activity.py`, `dashboard.py` and `library.py`; the TypeScript mirrors are
`frontend/src/types/accounts.ts` and `frontend/src/types/library.ts`.

---

## 10. API (MVP)

```
POST   /auth/login                        401 wrong email/password; 403 account or institution not active
GET    /auth/me                           my account + institution name
POST   /auth/password                     change my password -> new token (other sessions end)
POST   /auth/register                     (admin / platform admin) create a user

GET    /users                             (admin: own institution; platform admin: all) ?institution_id=&role=&is_active=&q=
GET    /users/{id}
PATCH  /users/{id}                        full_name / role / is_active
POST   /users/{id}/password               (admin) reset a password; the user's sessions end
GET    /activity                          audit log ?user_id=&action=&since=&until= (platform admin: account events only)
GET    /stats                             (admin) usage totals, per person, per month (?months=)
GET    /dashboard                         (lecturer, admin) my own work: totals, running analyses, recent
                                          reports with similarity, documents not analysed, per month (?months=)

GET    /platform/institutions             (platform admin) institutions with counts
POST   /platform/institutions             (platform admin) institution + its first admin
PATCH  /platform/institutions/{id}        (platform admin) rename / suspend / restore

POST   /documents                         upload file -> Document
GET    /documents                         list my documents (admins: the institution's; ?uploaded_by=)
GET    /documents/{id}
GET    /documents/{id}/text               extracted text (chunk offsets index this)
GET    /documents/{id}/sections
GET    /documents/{id}/chunks             paginated (?offset=&limit=)

POST   /documents/{id}/analyses           start analysis -> Analysis (queued); optional {category_ids}
                                          narrows the thesis library to those categories (ADR 0010)
GET    /documents/{id}/analyses           every analysis of the document, newest first
GET    /analyses/{id}                     status + progress
GET    /analyses/{id}/matches             paginated matches in document order (?offset=&limit=)
GET    /analyses/{id}/report              Report JSON
GET    /analyses/{id}/report.pdf          PDF export
PATCH  /analyses/{id}/matches/{match_id}  exclude / include a match
POST   /analyses/{id}/exclude-source      exclude every match from one source, then recompute score

GET    /repository/categories             (lecturer, admin) library categories with document counts
POST   /repository/categories             (admin) create; 409 if the name is taken
PATCH  /repository/categories/{id}        (admin) rename / change description
DELETE /repository/categories/{id}        (admin) 409 while it still has documents
POST   /repository/documents              (admin) upload straight into the library (form field category_id;
                                          409 "Create a library category first." when there are none)
POST   /repository/documents/{id}         (admin) add an uploaded check to the library {category_id}
PATCH  /repository/documents/{id}         (admin) move to another category {category_id}
GET    /repository/documents              (admin) ?category_id=
DELETE /repository/documents/{id}         (admin) remove from the library: a check stays, a library upload is deleted
```

---

## 11. Configuration (.env)

```
POSTGRES_USER=mchambuzi / POSTGRES_PASSWORD=mchambuzi / POSTGRES_DB=mchambuzi
DATABASE_URL=postgresql+psycopg://mchambuzi:mchambuzi@db:5432/mchambuzi
REDIS_URL=redis://redis:6379/0
STORAGE_BACKEND=local
STORAGE_PATH=/data/uploads

DB_HOST_PORT / REDIS_HOST_PORT / API_HOST_PORT / FRONTEND_HOST_PORT   # change if a port is taken
LOG_LEVEL=INFO
CORS_ORIGINS=["http://localhost:3000"]
VITE_API_URL=http://localhost:8000
VITE_CONTACT_EMAIL=                 # landing page "Request a demo"; the form is hidden when empty

EMBEDDING_MODEL=sentence-transformers/LaBSE
EMBEDDING_DEVICE=cpu
EMBEDDING_REVISION=                 # optional Hugging Face commit to pin; the loaded one is recorded per analysis

LLM_PROVIDER=ollama                 # ollama | anthropic
LLM_MODEL=gemma3:27b                # Anthropic: claude-haiku-5-5
LLM_ESCALATION_MODEL=claude-sonnet-5-5   # not used yet
ANTHROPIC_API_KEY=
# Ollama in Docker (`--profile ollama`): http://ollama:11434. Ollama on the host:
# http://host.docker.internal:11434
OLLAMA_BASE_URL=http://ollama:11434
LLM_EFFORT=low                      # Claude thinking effort (ignored by Ollama)
EXPLANATION_LANGUAGE=en             # en | sw: language of LLM explanations

OCR_LANGUAGES=eng+swa

EXTERNAL_SOURCES_ENABLED=true       # OpenAlex + Crossref + CORE; a failing source is skipped
OPENALEX_MAILTO=                    # optional contact email (Crossref/OpenAlex polite pool)
OPENALEX_API_KEY=                   # free at openalex.org; without it OpenAlex allows very little
CORE_API_KEY=                       # free at core.ac.uk; without it CORE gives abstracts only
SEMANTIC_SCHOLAR_API_KEY=
WEB_SEARCH_PROVIDER=none
WEB_SEARCH_API_KEY=
EXTERNAL_QUERY_PASSAGES=6           # passages the LLM turns into search queries
EXTERNAL_RESULTS_PER_QUERY=5
EXTERNAL_MAX_RECORDS=40             # external works compared per analysis
EXTERNAL_CACHE_DAYS=30
EXTERNAL_TIMEOUT_SECONDS=20

REPOSITORY_SCOPE=institution       # institution | all (all needs data-sharing agreements)
ANALYSIS_TIMEOUT_SECONDS=3600

# Detection thresholds (tune with the eval set)
SHINGLE_SIZE=5                      # exact match: copies of MIN_MATCH_WORDS+ words are always found
SEMANTIC_CANDIDATE_THRESHOLD=0.70
SEMANTIC_TOP_K=5
SEMANTIC_MIN_WORDS=5                 # sentences shorter than this are not embedded
MIN_MATCH_WORDS=8

JWT_SECRET=
```

Never commit real secrets. Keep `.env.example` up to date.

---

## 12. Roadmap

| Phase | Goal | Done when |
|---|---|---|
| **0. Setup** | Repo, Docker Compose (api, worker, db+pgvector, redis, frontend), CI lint/test, contracts in code, **embedding benchmark** (BGE-M3 vs LaBSE on ~100 EN↔SW academic sentence pairs) | `docker compose up` works; benchmark result written to `docs/decisions/` |
| **1. Ingestion** | Upload → extract → OCR fallback → sections → chunks in DB | Upload a PDF/DOCX and see chunks with offsets and exclusions |
| **2. Exact match** | Shingling + winnowing against the local repository; repository admin endpoints | Copy-pasted passages from a repository doc are detected |
| **3. Semantic + cross-lingual** | Embeddings, pgvector HNSW search, merging matches into passages | Paraphrased and translated passages are detected |
| **4. External + LLM** | Source connectors with caching, LLM query generation, LLM verification with JSON validation | Matches carry verdicts, explanations and source links |
| **5. Report** | Scoring, report viewer with highlights, source exclusion, PDF export | A lecturer can read, adjust and export a report |
| **6. Evaluation + demo** | Run the eval set, tune thresholds, fix bugs, prepare the demo script | Metrics table in `eval/results.md`; clean demo |

**Current phase: Phase 5 (Report): backend done 2026-12-07 (ADR 0007, accounts ADR 0008); frontend app in progress.** Phase 0 done 2026-12-06. Phase 1 done 2026-12-07. Phase 2 done 2026-12-07. Phase 3 done 2026-12-07 (ADR 0005). Phase 4 done 2026-12-07 (ADR 0006). Update this line as the project moves forward.

---

## 13. Evaluation

Build a test corpus under `eval/` (synthetic or permission-cleared documents only):

- 20–30 documents with **planted** plagiarism:
  - exact copy-paste from repository docs
  - paraphrased passages (rewritten by an LLM and by hand)
  - English passages translated into Kiswahili, and the reverse
  - properly quoted and cited passages (these must **not** be flagged)
- 5–10 completely clean documents (to measure false positives)

Track for each match type: **detection rate (recall)**, **precision**, and the **false positive rate on clean
documents**. These numbers go in the final submission.

---

## 14. Working conventions for Claude Code

- Read this file before starting any task. If a task conflicts with it, stop and ask.
- Work **one phase or task at a time**. Do not build ahead of the current phase unless asked.
- Make small, focused changes. Each pipeline stage is a pure, testable function where possible
  (input → output, no hidden I/O). Orchestration lives in `workers/`.
- Python: type hints everywhere, ruff + mypy clean, pytest for every module. Frontend: strict TypeScript.
- All text handling is UTF-8. Test with Kiswahili text, not only English.
- Never hard-code model names, thresholds or API keys. Use config.
- Never put real student theses in the repo or in test fixtures.
- Add a dependency only when it is needed, and say why in the commit or PR description.
- Record significant technical decisions as short ADRs in `docs/decisions/`.
- When something is uncertain (model quality, thresholds, API limits), measure it or flag it. Do not guess.
- At the end of each task, summarise what was done, what was tested and what is still open.
