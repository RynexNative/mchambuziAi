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

Upload only synthetic or permission-cleared documents while testing.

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
    api/        HTTP routers, one file per feature (auth, documents, health)
    ingestion/  extract (PDF/DOCX), OCR, language, structure, chunking: pure functions
    storage/    file storage interface (local folder now)
    workers/    RQ queues, worker entrypoint, ingestion job
  alembic/      database migrations
  tests/        unit/ (no services needed), integration/ (PostgreSQL)
frontend/
  src/App.tsx     root component (React + Vite SPA)
  src/components/ UI components
  src/lib/        config and helpers
  src/types/      TypeScript mirror of the data contracts
docs/decisions/   ADRs
```
