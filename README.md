# Chanzo

AI-assisted similarity checking for academic work in English and Kiswahili.
Chanzo assists human reviewers. It never decides whether plagiarism took place.

See [CLAUDE.md](CLAUDE.md) for the full project brief, and [docs/decisions/](docs/decisions/)
for architecture decisions.

## Quick start (Docker)

```bash
cp .env.example .env        # if a port is already taken, change the *_HOST_PORT values
docker compose up --build
```

| Service  | URL                                                       |
| -------- | --------------------------------------------------------- |
| Frontend | http://localhost:3000                                     |
| API docs | http://localhost:8000/docs                                |
| Health   | http://localhost:8000/health/live, `/health/ready`        |

(Ports come from `*_HOST_PORT` in `.env`.)

### First admin and a test upload

Set `JWT_SECRET` in `.env` to a random value of 32+ characters first.

```bash
docker compose exec api python -m app.cli create-admin --email admin@example.ac.tz --institution "Chuo Mfano"
TOKEN=$(curl -s localhost:8000/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.ac.tz","password":"..."}' | jq -r .access_token)
curl -s localhost:8000/documents -H "Authorization: Bearer $TOKEN" -F file=@paper.pdf
curl -s localhost:8000/documents/<id>/chunks -H "Authorization: Bearer $TOKEN"
```

### Comparison repository and an analysis

Admins add past theses to the comparison repository. Ordinary uploads never enter it.

```bash
# admin: a past thesis straight into the repository (or POST /repository/documents/<id>)
curl -s localhost:8000/repository/documents -H "Authorization: Bearer $TOKEN" -F file=@old-thesis.pdf
# anyone: analyse an extracted document, then read its matches
curl -s -X POST localhost:8000/documents/<id>/analyses -H "Authorization: Bearer $TOKEN"
curl -s localhost:8000/analyses/<analysis-id> -H "Authorization: Bearer $TOKEN"
curl -s localhost:8000/analyses/<analysis-id>/matches -H "Authorization: Bearer $TOKEN"
```

An analysis finds exact copies (shared runs of 8+ words) and paraphrases or EN↔SW translations
(LaBSE sentence embeddings, ADR 0005). The embedding model (about 1.9 GB) is downloaded into the
`models` volume on first use; download it ahead of time with
`docker compose exec api python -m app.cli prepare-models`.

After changing `SHINGLE_SIZE`, `MIN_MATCH_WORDS` or `EMBEDDING_MODEL`, rebuild both indexes:
`docker compose exec api python -m app.cli reindex-repository`.

Upload only synthetic or permission-cleared documents while testing.

### LLM and external sources (Phase 4)

The LLM writes search queries for OpenAlex, Crossref and CORE and gives each paraphrase or
translation match a verdict and a short explanation (ADR 0006). Choose the provider in `.env`:

- `LLM_PROVIDER=anthropic` with `ANTHROPIC_API_KEY` (Claude).
- `LLM_PROVIDER=ollama` with a local model; nothing leaves the server. Either
  `docker compose --profile ollama up -d` (the image is several GB because of GPU libraries), or
  Ollama installed on the host and `OLLAMA_BASE_URL=http://host.docker.internal:11434`.
  Then `ollama pull <LLM_MODEL>`.

If the LLM or a source is unavailable, analyses still complete: matches stay `unverified`, and
`config_snapshot.external_result` / `verification_result` say what happened. OpenAlex needs a
free `OPENALEX_API_KEY` for regular use; CORE gives full text only with `CORE_API_KEY`.

## Local development

Requirements: [uv](https://docs.astral.sh/uv/), Node.js 22+, Docker.

```bash
make setup              # install backend + frontend dependencies
make check              # lint, type checks, unit tests (same as CI)
docker compose up -d db redis
make test-integration   # tests against real PostgreSQL + pgvector
make help               # every command
```

## Layout

```
backend/
  app/
    core/       config, database, logging, dependency probes
    domain/     shared vocabulary (enums) used by models and schemas
    models/     SQLAlchemy models, one file per table
    schemas/    Pydantic data contracts, one file per contract
    api/        HTTP routers, one file per feature (auth, documents, repository, analyses, health)
    ingestion/  extract (PDF/DOCX), OCR, language, structure, chunking: pure functions
    detection/  fingerprints, exact and semantic matching, merging into passages: pure functions
    embeddings/ embedding model interface and the local sentence-transformers model
    llm/        LLM interface (Anthropic, Ollama), verification and query prompts (versioned)
    sources/    OpenAlex, Crossref and CORE connectors, cached search
    storage/    file storage interface (local folder now)
    workers/    RQ queues, worker entrypoint, ingestion, embedding and analysis jobs (external sources, verification)
  alembic/      database migrations
  tests/        unit/ (no services needed), integration/ (PostgreSQL)
frontend/
  src/App.tsx     root component (React + Vite SPA)
  src/components/ UI components
  src/lib/        config and helpers
  src/types/      TypeScript mirror of the data contracts
eval/             embedding benchmark, experiments, (later) the detection eval set
docs/decisions/   ADRs
```
