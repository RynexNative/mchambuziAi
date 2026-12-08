# ADR 0001: Project skeleton (Phase 0)

- **Status:** accepted
- **Date:** 2026-12-05

## Context

Phase 0 needs a repository layout, a runnable Docker Compose stack, CI, and the data contracts
from CLAUDE.md section 9 in code. Several small choices had to be made that CLAUDE.md leaves open.

## Decisions

1. **`uv` manages the Python environment** (`backend/pyproject.toml` + `uv.lock`). It gives fast,
   reproducible installs and pins Python 3.12 even when the host has a different version.
2. **RQ, not Celery**, for background jobs. It is simpler, has fewer moving parts, and is enough
   for one VPS. The queue is behind `app/workers/queue.py`, so it can be swapped later.
3. **Synchronous SQLAlchemy.** The API does little I/O per request and the heavy work runs in
   RQ workers, which are synchronous. Async can be added later if profiling shows a need.
4. **`app/domain/enums.py` holds the contract vocabulary** (`Language`, `Verdict`, ...). Both
   the ORM models and the Pydantic schemas import from it, so the database and the API cannot
   disagree. `tests/unit/test_contracts.py` checks the values against CLAUDE.md section 9 and checks
   that every schema field exists as a model column.
5. **Enums are stored as `VARCHAR` + `CHECK` constraints**, not native PostgreSQL enums. Adding a
   value later is a simple constraint change instead of an `ALTER TYPE` migration.
6. **Small additions to the contracts** (recorded in CLAUDE.md section 9):
   - `users` and `institutions` tables, because `Document.uploaded_by` and
     `Document.institution_id` need something to reference.
   - `Section` gets a surrogate `id` in the database. The API contract is unchanged.
   - `SourceSummary` is defined: `source_type`, `source_ref`, `source_title`, `matched_words`,
     `percent`.
7. **pgvector is enabled in the first migration, but there is no vector column yet.** The column
   dimension depends on the embedding model, which the Phase 0 benchmark will choose. The column
   arrives in Phase 3.
8. **One backend image, three roles.** `migrate` (one-shot `alembic upgrade head`), `api` and
   `worker` all run `mchambuzi-backend:dev` with different commands. The API starts only after
   migrations succeed.
9. **Model names and thresholds have no defaults in code.** `Settings` refuses to start without
   them. Secrets default to empty and will be validated by the feature that uses them.
10. **The frontend is a React + Vite single-page app**, not Next.js (team decision, 2026-12-05).
    The API is a separate FastAPI service, so server-side rendering adds little. A plain SPA is
    simpler for the team to learn and is served as static files by unprivileged Nginx. React
    Router will be added when a second page exists. Linting uses `oxlint` (the Vite template
    default), with Prettier for formatting and strict TypeScript.
11. **The frontend uses system fonts**, so builds do not need internet access (this matters for
    self-hosted and offline installs).

## Consequences

- `docker compose up --build` brings up db, redis, migrate, api, worker and frontend.
- CI runs ruff, mypy and pytest (unit and integration against pgvector), then oxlint, prettier,
  tsc and `vite build`.
- Contract drift between the models, the schemas and CLAUDE.md fails the unit tests.
