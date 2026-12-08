# Common developer commands. Run `make help` for the list.
.DEFAULT_GOAL := help
BACKEND := cd backend &&
FRONTEND := cd frontend &&
EVAL := cd eval &&
# Candidates from CLAUDE.md section 6. Override: make benchmark BENCHMARK_MODELS="a b"
BENCHMARK_MODELS ?= BAAI/bge-m3 sentence-transformers/LaBSE
LOCAL_DB_URL := postgresql+psycopg://mchambuzi:mchambuzi@localhost:5432/mchambuzi
LOCAL_REDIS_URL := redis://localhost:6379/0

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-16s %s\n", $$1, $$2}'

.PHONY: setup
setup: ## Install backend and frontend dependencies
	$(BACKEND) uv sync
	$(FRONTEND) npm ci
	$(EVAL) uv sync

.PHONY: up
up: ## Build and start the whole stack
	docker compose up --build

.PHONY: down
down: ## Stop the stack (keeps data volumes)
	docker compose down

.PHONY: lint
lint: ## Lint and format-check everything
	$(BACKEND) uv run ruff check . && uv run ruff format --check .
	$(EVAL) uv run ruff check . && uv run ruff format --check .
	$(FRONTEND) npm run lint && npm run format:check

.PHONY: format
format: ## Auto-format everything
	$(BACKEND) uv run ruff check --fix . && uv run ruff format .
	$(EVAL) uv run ruff check --fix . && uv run ruff format .
	$(FRONTEND) npm run format

.PHONY: typecheck
typecheck: ## Static type checks (mypy, tsc)
	$(BACKEND) uv run mypy app
	$(EVAL) uv run mypy embedding_benchmark
	$(FRONTEND) npm run typecheck

.PHONY: test
test: ## Backend and eval unit tests
	$(BACKEND) uv run pytest
	$(EVAL) uv run pytest

.PHONY: test-integration
test-integration: ## Backend tests against PostgreSQL (needs `docker compose up db`)
	$(BACKEND) DATABASE_URL=$(LOCAL_DB_URL) REDIS_URL=$(LOCAL_REDIS_URL) uv run pytest -m integration

.PHONY: check
check: lint typecheck test ## Everything CI runs, except integration tests

.PHONY: migration
migration: ## New Alembic migration: make migration m="describe change"
	$(BACKEND) uv run alembic revision --autogenerate -m "$(m)"

.PHONY: benchmark
benchmark: ## Embedding benchmark on the reviewed EN<->SW pairs (downloads models, several GB)
	$(EVAL) uv sync --group models && uv run python -m embedding_benchmark $(foreach m,$(BENCHMARK_MODELS),--model $(m)) $(ARGS)

.PHONY: benchmark-provisional
benchmark-provisional: ## Same, but allowed on unreviewed drafts (result marked PROVISIONAL)
	$(MAKE) benchmark ARGS=--allow-unreviewed
